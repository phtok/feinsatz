#!/usr/bin/env node
// Prüfen im Browser:  node tests/test_browser.mjs
//
// Lädt seite/ in Chromium, mit Pyodide aus node_modules an dem Weg, den
// vercel.json auf das CDN umschreibt, und mit den Kopfzeilen von dort. Belegt:
// Der Browser setzt denselben Text wie `feinsatz fix`; keine Anfrage verlässt
// die eigene Adresse (ausser der Schrift, hier gesperrt), keine nach dem Laden;
// Übernehmen, Lassen und Kopieren tun, was sie sagen; ‹Hausstil› schreibt dieselbe
// Datei wie `feinsatz profil`; umbruch.js räumt die Mängel des Vergleichs weg.
//
//   npm install --no-save playwright-core@1.63.0 pyodide@<Version aus vercel.json>

import { readFileSync, existsSync, statSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { createServer } from 'node:http'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { join, extname } from 'node:path'
import { chromium } from 'playwright-core'

const WURZEL = fileURLToPath(new URL('..', import.meta.url))
const VERCEL = JSON.parse(readFileSync(join(WURZEL, 'seite/vercel.json'), 'utf8'))
const [, FASSUNG] = VERCEL.rewrites[0].source.match(/^\/pyodide\/([\d.]+)\/:datei$/)
const KOPF = Object.fromEntries(VERCEL.headers[0].headers.map((h) => [h.key, h.value]))
const TYPEN = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json',
  '.wasm': 'application/wasm', '.png': 'image/png' }
const NB = '\u00a0'; const NN = '\u202f'

const fehler = []
const soll = (name, gut, info = '') => { if (!gut) fehler.push(`${name}: ${typeof info === 'string' ? info : JSON.stringify(info)}`) }

const paket = JSON.parse(readFileSync(join(WURZEL, 'node_modules/pyodide/package.json'), 'utf8'))
soll('Pyodide wie vercel.json', paket.version === FASSUNG, `${paket.version} statt ${FASSUNG}`)
soll('Pyodide wie pruefer.js', readFileSync(join(WURZEL, 'seite/pruefer.js'), 'utf8').includes(`PYODIDE = '${FASSUNG}'`))
soll('Weiterleitung', VERCEL.rewrites[0].destination === `https://cdn.jsdelivr.net/npm/pyodide@${FASSUNG}/:datei`)

const server = createServer((req, res) => {
  const weg = decodeURIComponent(req.url.split('?')[0])
  const pyodide = weg.startsWith(`/pyodide/${FASSUNG}/`)
  const datei = pyodide ? join(WURZEL, 'node_modules/pyodide', weg.split('/').pop())
    : join(WURZEL, 'seite', weg === '/' ? 'index.html' : weg)
  if (!existsSync(datei) || statSync(datei).isDirectory()) return res.writeHead(404).end()
  res.writeHead(200, { ...KOPF, 'content-type': TYPEN[extname(datei)] || 'application/octet-stream' })
  res.end(readFileSync(datei))
})
await new Promise((r) => server.listen(0, '127.0.0.1', r))
const hier = `http://127.0.0.1:${server.address().port}/`

const pfad = process.env.CHROMIUM_PATH
const browser = await chromium.launch(pfad && existsSync(pfad) ? { executablePath: pfad } : {})
const umgebung = await browser.newContext({ locale: 'de-CH', viewport: { width: 1000, height: 900 } })
await umgebung.grantPermissions(['clipboard-read', 'clipboard-write'], { origin: hier.slice(0, -1) })
const seite = await umgebung.newPage()
seite.setDefaultTimeout(8000)
const anfragen = []
umgebung.on('request', (r) => anfragen.push(r.url()))
seite.on('pageerror', (e) => fehler.push(`Skriptfehler: ${e.message}`))
await umgebung.route((u) => !u.href.startsWith(hier), (r) => r.abort())
await seite.goto(hier, { waitUntil: 'load' })

const kopiert = async () => {
  await seite.click('#kopieren')
  await seite.waitForFunction(() => document.getElementById('kopiert').textContent)
  return seite.evaluate(() => navigator.clipboard.readText())
}
const fix = (text, sprache) => execFileSync('python3', ['-m', 'feinsatz', 'fix', '-', '--sprache', sprache], { cwd: WURZEL, input: text, encoding: 'utf8' })
const pruefe = async (text, sprache) => {
  await seite.selectOption('#sprache', sprache)
  await seite.fill('#text', text)
  await seite.click('#pruefen-knopf')
  await seite.waitForFunction(() => !document.getElementById('ergebnis').hidden && !document.querySelector('.veraltet') && !document.getElementById('lage').textContent, null, { timeout: 60000 })
}

try {
  // Startbeispiel: sofort da, ohne den Prüfer zu laden; ein Paar ist ein Eingriff
  soll('Sprache nach Browser', await seite.inputValue('#sprache') === 'de-CH')
  await seite.click('#beispiel-knopf')
  const start = await seite.inputValue('#text')
  soll('Startbeispiel', await kopiert() === `Am 7.${NB}Mai um 19.30${NN}Uhr beginnt «Faust»${NB}– Eintritt 25${NN}CHF.`)
  soll('Beispiel ohne Pyodide', !anfragen.some((u) => u.includes('pyodide')))
  await seite.locator('.eingriff', { hasText: 'AZ01' }).getByRole('button', { name: /^Lassen/ }).click()
  const ohnePaar = await kopiert()
  soll('Paar gelassen', ohnePaar.includes('"Faust"') && ohnePaar.includes(`19.30${NN}Uhr`), ohnePaar)
  soll('Original bleibt', await seite.inputValue('#text') === start)

  // Derselbe Kern: Byte für Byte wie die Kommandozeile
  const TEXTE = [
    ['de', 'Er sagte "Ja" - z.B. 10kg, 5% und S. 12...\n\nZweiter "Absatz" 🙂 20° C.\n'],
    ['fr', '"Bonjour" ! Quoi?'], ['en', 'He said "hi" - ok, it\'s 10kg.'],
    ['de-CH', '"Grüezi" - um 14:30 Uhr <b class="x">Fr. 10.-</b> <span lang="fr">Quoi ?</span>']
  ]
  for (const [sprache, text] of TEXTE) {
    await pruefe(text, sprache)
    const da = await kopiert(); const dort = fix(text, sprache)
    soll(`wie fix (${sprache})`, da === dort, `${JSON.stringify(da)} statt ${JSON.stringify(dort)}`)
  }

  // Zweifelsfall: offen, bis jemand entscheidet
  await pruefe('Sprechstunde 10-12 Uhr', 'de')
  soll('Vorschlag offen', /1\u00a0Vorschlag offen/.test(await seite.textContent('#bilanz')), await seite.textContent('#bilanz'))
  soll('offen heisst unverändert', (await kopiert()).includes('10-12'))
  await seite.locator('.eingriff', { hasText: 'ST03' }).getByRole('button', { name: /^Übernehmen/ }).click()
  soll('übernommen', await kopiert() === `Sprechstunde 10–12${NN}Uhr`)
  await pruefe('Das ist gut so.', 'de')
  soll('ohne Fund', await seite.textContent('#bilanz') === 'Nichts zu korrigieren.')

  // Nichts verlässt den Browser: nach dem Laden keine einzige Anfrage mehr
  const vorher = anfragen.length
  await pruefe('Geheim: "Kundentext" - 10kg.', 'de')
  soll('keine Anfrage beim Prüfen', anfragen.length === vorher, anfragen.slice(vorher))
  const fremd = anfragen.filter((u) => !u.startsWith(hier) && !/^(data|blob):/.test(u) && !u.startsWith('https://rsa.saetzerei.com/schrift/'))
  soll('nur eigene Adresse', !fremd.length, fremd)

  // Hausstil: dieselbe Datei wie die Kommandozeile, geladen wie angezeigt
  const cli = (sprache, titel, antworten) => execFileSync('python3', ['-m', 'feinsatz', 'profil', '--ausgabe', '-', '--sprache', sprache,
    ...(titel ? ['--titel', titel] : []), ...Object.entries(antworten).flatMap(([f, w]) => ['--antwort', `${f}=${w}`])], { cwd: WURZEL, encoding: 'utf8' })
  const HAEUSER = [
    ['de', '', { tor: 'sicher' }],
    ['de-CH', "Müller's Söhne", { anfuehrung: 'innen', ss: 'ß', uhrzeit: 'doppelpunkt', satzbild: '65' }],
    ['de', 'Édition Zoé', { anfuehrung: 'aussen', ss: 'ss', gedankenstrich: 'beide', uhrzeit: 'punkt', namen: 'nie', je: 'binden', tor: 'vorschlaege', satzbild: 'aus' }]
  ]
  for (const [sprache, titel, antworten] of HAEUSER) {
    await seite.selectOption('#haus-sprache', sprache)
    await seite.fill('#haus-titel', titel)
    for (const [f, w] of Object.entries(antworten)) await seite.check(`input[name="haus-${f}"][value="${w}"]`)
    const [ladung] = await Promise.all([seite.waitForEvent('download'), seite.click('#haus-laden')])
    const da = readFileSync(await ladung.path(), 'utf8'); const dort = cli(sprache, titel, antworten)
    soll(`Hausstil wie feinsatz profil (${sprache}, ${titel})`, da === dort, `${da} statt ${dort}`)
    soll('Dateiname', ladung.suggestedFilename() === 'typo-profil.json', ladung.suggestedFilename())
    soll('Anzeige gleich Datei', await seite.textContent('#haus-datei') === da)
    const befehl = (await seite.textContent('#haus-befehl')).replace(/^feinsatz profil/, 'python3 -m feinsatz profil --ausgabe -')
    if (titel) soll('Befehl ergibt die Datei', execFileSync('sh', ['-c', befehl], { cwd: tmpdir(), env: { ...process.env, PYTHONPATH: WURZEL }, encoding: 'utf8' }) === da, befehl)
  }
  await seite.check('#mit-hausstil')
  await pruefe('"Faust" beginnt um 19:30 Uhr.', 'de')
  soll('Prüfen mit Hausstil', await kopiert() === `«Faust» beginnt um 19.30${NN}Uhr.`, await kopiert())
  await seite.uncheck('#mit-hausstil')
  await pruefe('"Faust" beginnt um 19:30 Uhr. ', 'de')
  soll('Prüfen ohne Hausstil', (await kopiert()).startsWith(`„Faust“ beginnt um 19:30${NN}Uhr.`), await kopiert())
  soll('Hausstil ohne Anfrage', anfragen.slice(vorher).every((u) => /^(data|blob):/.test(u)), anfragen.slice(vorher))

  // Umbruch im Vergleich: gleicher Text, der Browser mit Mängeln, umbruch.js ohne
  await seite.click('#zeilenfall > summary')
  const maengel = async (wer) => {
    await seite.check(`#zeilenfall input[value="${wer}"]`)
    await seite.waitForFunction((m) => document.querySelector('#zeilenfall').dataset.maengel === '0' === m, wer === 'umbruch', { timeout: 3000 }).catch(() => {})
    return seite.evaluate(() => ({ zahl: +document.querySelector('#zeilenfall').dataset.maengel, text: document.querySelector('#zeilenfall .satz').textContent,
      marken: document.querySelectorAll('#zeilenfall .marken span').length, stand: document.querySelector('#zeilenfall .stand').textContent }))
  }
  // Ohne die Schrift der Seite (hier gesperrt) bricht der Absatz anders: über alle Breiten zählen
  const summe = { browser: 0, umbruch: 0 }
  for (const wer of ['browser', 'umbruch']) {
    await seite.check(`#zeilenfall input[value="${wer}"]`)
    summe[wer] = await seite.evaluate(() => {
      const zug = document.querySelector('#breite-zeilenfall'); let n = 0
      for (let b = 14; b <= 21; b += 0.25) {
        zug.value = b; zug.dispatchEvent(new Event('input'))
        n += +document.querySelector('#zeilenfall').dataset.maengel
      }
      return n
    })
  }
  soll('umbruch.js räumt auf', summe.browser > 20 && summe.umbruch < summe.browser / 2, summe)
  const a = await maengel('browser'); const u = await maengel('umbruch')
  soll('gleicher Text', a.text === u.text)
  soll('Marke je Mangel', (a.zahl > 0) === (a.marken > 0) && (u.zahl === 0) === (u.stand === 'Kein Mangel.'), { a, u })

  // Die Stelle in der Vorschau führt zur Regel, auch per Tastatur
  await seite.locator('#vorschau a', { hasText: '„' }).press('Enter')
  soll('Klick zur Regel', seite.url().endsWith('#AZ01'), seite.url())
} catch (e) {
  fehler.push(String(e.message || e).split('\n').slice(0, 12).join(' | '))
} finally {
  await browser.close()
  server.close()
}
for (const f of fehler) console.log('FEHLER', f)
console.log(fehler.length ? `Browser: ${fehler.length} Fehler` : 'Browser: derselbe Kern, dieselbe Fassung, keine Anfrage nach draussen')
process.exit(fehler.length ? 1 : 0)
