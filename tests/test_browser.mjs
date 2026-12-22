#!/usr/bin/env node
// Prüfen im Browser:  node tests/test_browser.mjs
//
// Lädt seite/ in Chromium, mit Pyodide aus node_modules an dem Weg, den
// vercel.json auf das CDN umschreibt, und mit den Kopfzeilen von dort. Belegt:
// Der Browser setzt denselben Text wie `feinsatz fix`; keine Anfrage verlässt
// die eigene Adresse (ausser der Schrift, hier gesperrt), keine nach dem Laden;
// Übernehmen, Lassen und Kopieren tun, was sie sagen; ‹Hausstil› schreibt dieselbe
// Datei wie `feinsatz profil`; umbruch.js räumt die Mängel des Vergleichs weg;
// die Versuche zeigen, was der Kern urteilt, auch per Tastatur, und der Sichtmodus
// ändert weder Text noch Umbruch. Setzerlehre: alle vier Übungen, auch per
// Tastatur, mit Ziehen und mit Antippen; Falsches kommt wieder; Abzeichen,
// Gautschbrief, Vor- und Nachtest; dasselbe ohne localStorage.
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
  let datei = pyodide ? join(WURZEL, 'node_modules/pyodide', weg.split('/').pop())
    : join(WURZEL, 'seite', weg === '/' ? 'index.html' : weg)
  if (VERCEL.cleanUrls && !extname(weg) && existsSync(`${datei}.html`)) datei += '.html'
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

/* Setzerlehre: spielt sie durch, wie jemand es täte */
async function setzerlehre () {
  const oeffnen = async (vorab) => {
    const u = await browser.newContext({ locale: 'de-CH', viewport: { width: 1000, height: 900 }, reducedMotion: 'reduce' })
    u.on('request', (r) => anfragen.push(r.url()))
    await u.route((x) => !x.href.startsWith(hier), (r) => r.abort())
    if (vorab) await u.addInitScript(vorab)
    const s = await u.newPage()
    s.setDefaultTimeout(8000)
    s.on('pageerror', (e) => fehler.push(`Skriptfehler im Spiel: ${e.message}`))
    await s.goto(`${hier}setzerlehre`, { waitUntil: 'load' })
    return s
  }
  const s = await oeffnen()
  const D = JSON.parse(await s.locator('#lehre-daten').textContent())
  const fach = Object.fromEntries(D.familien.map((f) => [f.id, f]))
  const stufe = (f, n, wo = s) => wo.locator(`[data-familie="${f}"][data-stufe="${n}"]`)
  const stand = () => s.evaluate(() => JSON.parse(localStorage.getItem('feinsatz-setzerlehre')))
  const aendern = async (tun) => { await s.evaluate(`(() => { const Z = JSON.parse(localStorage.getItem('feinsatz-setzerlehre')); (${tun})(Z); localStorage.setItem('feinsatz-setzerlehre', JSON.stringify(Z)) })()`); await s.reload({ waitUntil: 'load' }) }
  const urteil = (ok, wo = s) => wo.locator('.urteil', { hasText: ok ? 'Richtig.' : 'Falsch, kommt wieder.' }).waitFor()
  const weiter = async (wo = s) => {
    soll('Fokus auf Weiter', await wo.evaluate(() => document.activeElement.textContent) === 'Weiter')
    await wo.keyboard.press('Enter')
  }
  const waehlen = async (ok, wo = s) => { await wo.locator(`.fassung[data-ok="${ok}"]`).press('Enter'); await urteil(ok, wo); await weiter(wo) }
  const zahl = async (wo = s) => (await wo.textContent('#spiel-zahl')).split(' von ').map(Number)

  // Vortest: keine Auflösung, unterbrochen und fortgesetzt
  const saetze = async (wann, von, bis) => {
    for (let i = von; i < bis; i++) {
      const t = (await stand()).test[wann]; const { t: stellen } = D.test[t.bogen][t.reihe[i]]
      soll('Test ohne Auflösung', t.antworten.length === i && !await s.locator('.aufloesung, .da, .daneben').count(), t)
      await (stellen.length ? s.locator('.stueck').nth(stellen[0]) : s.getByRole('button', { name: 'Stimmt so' })).press('Enter')
    }
  }
  const n = D.test.A.length
  await s.click('#testkasten-knopf')
  await saetze('vor', 0, 3)
  await s.reload({ waitUntil: 'load' })
  await s.click('text=Weiter im Vortest')
  await saetze('vor', 3, n)
  await s.click('text=Zu den Fächern')
  const vor = (await stand()).test.vor
  soll('Vortest', vor.bis && vor.antworten.length === n && vor.antworten.every((x) => x.richtig), vor)

  // Lehrling: Falsches kommt nach zwei anderen wieder und bleibt vorgemerkt
  await stufe('ST', 0).press('Enter')
  // Beide Fassungen: ST02 und ST11 haben dieselbe richtige
  const satz = async () => {
    const [ri, f] = await Promise.all(['true', 'false'].map((ok) => s.locator(`.fassung[data-ok="${ok}"] [aria-hidden]`).textContent()))
    return D.aufgaben.find((a) => a.ri === ri && a.f === f)?.r
  }
  const [, vorher] = await zahl(); const regel = await satz()
  await waehlen(false)
  soll('eine Aufgabe mehr', (await zahl())[1] === vorher + 1)
  await waehlen(true); await waehlen(true)
  soll('Falsches kommt wieder', await satz() === regel, `${await satz()} statt ${regel}`)
  const vorgemerkt = (await stand()).wieder[`0:${regel}`]
  soll('vorgemerkt auf morgen', Math.abs(vorgemerkt.am - Date.now() - 864e5) < 6e4, vorgemerkt)
  await s.click('#hinaus')
  soll('Fokus zurück im Fach', await s.evaluate(() => document.activeElement.dataset.familie) === 'ST')
  soll('heute nichts zu wiederholen', await s.isHidden('#wiederkasten'))
  await aendern('(Z) => { for (const w of Object.values(Z.wieder)) w.am = 1 }')
  await s.click('#wieder-knopf')
  await waehlen(true)
  const w2 = (await stand()).wieder[`0:${regel}`]
  soll('dann in drei Tagen', w2.fach === 1 && Math.abs(w2.am - Date.now() - 3 * 864e5) < 6e4, w2)
  await s.click('#hinaus')

  // Eine ganze Stufe bis zum Abzeichen
  const schaffen = async (f, wo = s) => {
    await stufe(f, 0, wo).press('Enter')
    while (await wo.locator('.fassung').count()) await waehlen(true, wo)
  }
  await schaffen('LI')
  soll('Abzeichen', /Spatium/.test(await s.textContent('#aufgabe h2')) && (await stand()).stufen.LI0, await s.textContent('#aufgabe'))
  await s.click('#hinaus')
  soll('Abzeichen in Worten', await stufe('LI', 0).getAttribute('aria-label') === `Lehrling, ${fach.LI.titel}: geschafft, Spatium`, await stufe('LI', 0).getAttribute('aria-label'))

  // Geselle: die Stelle, die der Kern beim Bau gefunden hat; daneben zeigt sie
  await stufe('ST', 1).click()
  const suche = async () => { const t = (await s.locator('.stueck > [aria-hidden]').allTextContents()).join('').replaceAll('⏎', ''); return D.aufgaben.find((a) => a.t && a.f.replaceAll('\n', '') === t) }
  let a = await suche()
  await s.locator('.stueck').nth(a.t[0]).press('Enter')
  await urteil(true); await weiter()
  a = await suche()
  await s.click('text=Lösung zeigen')
  await urteil(false)
  soll('Lösung am Ort', await s.locator('.stueck.da').count() === a.t.length && !await s.getByText('Lösung zeigen').count())
  await s.click('#hinaus')

  // Meister: der Kern meldet, was falsch ist; still reicht nicht, wenn die Regel es anders setzt
  await stufe('AZ', 2).click()
  a = D.aufgaben[(await s.inputValue('#setzfeld').then((f) => fach.AZ.stufen[2].find((i) => D.aufgaben[i].f === f)))]
  const kern = async (text) => {
    if (text != null) await s.fill('#setzfeld', text)
    await s.locator('#setzfeld').press('Control+Enter')
    await s.waitForFunction(() => { const k = document.querySelector('#kernstand'); return !k || /Kern/.test(k.textContent) }, null, { timeout: 60000 })
  }
  await kern()
  soll('Kern meldet die Regel', (await s.textContent('#kernstand')).includes('Der Kern meldet:'), await s.textContent('#kernstand'))
  await kern('Gut.')
  soll('grün, aber anders', await s.textContent('#kernstand') === 'Der Kern meldet nichts, die Regel setzt es anders.')
  await s.fill('#setzfeld', ''); await s.getByRole('button', { name: 'geschütztes Leerzeichen', exact: true }).click()
  soll('Zeichen aus dem Kasten', await s.inputValue('#setzfeld') === NB)
  await s.fill('#setzfeld', a.ri); await s.locator('#setzfeld').press('Control+Enter')
  await urteil(true); await weiter()
  await s.click('#hinaus')

  // Zeilenfall: Pfeiltasten, Ziehen, Antippen; der Text bleibt derselbe
  const lage = () => s.evaluate(() => { const k = document.querySelector('.kolumne'); return { b: k.raetsel.enden(), ziel: k.raetsel.bestes, zu: !!document.querySelector('.urteil') } })
  const kolumne = () => s.evaluate(() => [...document.querySelectorAll('.kolumne .worte')].map((z) => z.textContent).join(' '))
  const loesen = async (schritt) => {
    const text = await kolumne()
    soll('Rätsel hat Mängel', await s.locator('.meldungen li:not(.gut)').count() > 0)
    for (let i = 0; i < 30; i++) {
      const { b, ziel, zu } = await lage()
      const z = b.findIndex((x, k) => x !== ziel[k])
      if (zu || z < 0) break
      await schritt(z, b, ziel)
    }
    await urteil(true)
    soll('Text bleibt', await kolumne() === text)
    await weiter()
  }
  const griff = (z) => s.locator('.griff').nth(z)
  await stufe('MA', 0).click()
  await loesen((z, b, ziel) => griff(z).press(ziel[z] < b[z] ? 'ArrowLeft' : 'ArrowRight'))
  await loesen(async (z, b, ziel) => {
    const k = await griff(z).boundingBox(); const y = k.y + k.height / 2
    const hin = ziel[z] < b[z] ? -1 : 1
    await s.mouse.move(k.x + 6, y); await s.mouse.down()
    for (let d = 6; d < 500 && (await lage()).b[z] !== ziel[z]; d += 6) await s.mouse.move(k.x + 6 + hin * d, y)
    await s.mouse.up()
    soll('Ziehen verschiebt', (await lage()).b[z] === ziel[z], { z, ziel, da: (await lage()).b })
  })
  // Kürzer: das erste Wort der nächsten Zeile antippen; länger: das letzte, das hinaufsoll,
  // höchstens aus der Zeile darunter, denn ein Wort rückt nur um eine Zeile hinauf
  await loesen((z, b, ziel) => s.locator(`.wort[data-wort="${ziel[z] < b[z] ? ziel[z] : Math.min(ziel[z], b[z + 1]) - 1}"]`).click())
  soll('Zeilenfall geschafft', !!(await stand()).stufen.MA0)
  await s.click('#hinaus')

  // Nachtest mit dem andern Bogen, Antworten als Datei
  soll('Ergebnis erst nach dem Nachtest', !await s.locator('.vergleich').count() && /das Ergebnis|nachtest/i.test(await s.textContent('#testkasten')))
  await s.click('text=Zum Nachtest')
  // Einen Fehler übersehen, einmal falscher Alarm: Treffer und Fehlalarme stehen getrennt
  const t = (await stand()).test.nach; let verpasst = null; let alarm = false
  for (let i = 0; i < n; i++) {
    const x = D.test[t.bogen][t.reihe[i]]; const stimmt = s.getByRole('button', { name: 'Stimmt so' })
    if (x.t.length && !verpasst) { verpasst = x.r; await stimmt.press('Enter') } else if (!x.t.length && !alarm) { alarm = true; await s.locator('.stueck').first().press('Enter') } else await (x.t.length ? s.locator('.stueck').nth(x.t[0]) : stimmt).press('Enter')
  }
  const tafel = () => s.locator('.vergleich:visible tbody tr').allInnerTexts().then((z) => z.map((x) => x.replace(/\s+/g, ' ').trim()))
  const fehlerSaetze = D.test.A.filter((x) => x.t.length).length; const ohneFehler = n - fehlerSaetze
  const tafelSoll = [`Fehler gefunden ${fehlerSaetze} von ${fehlerSaetze} ${fehlerSaetze - 1} von ${fehlerSaetze}`, `Fehlalarme 0 von ${ohneFehler} 1 von ${ohneFehler}`]
  soll('Ergebnis am Ende', (await tafel()).join('|') === tafelSoll.join('|'), await tafel())
  soll('verpasste Regel verlinkt', await s.locator('.verpasst a:visible').getAttribute('href') === `./#${verpasst}`)
  await s.click('text=Zu den Fächern')
  soll('Ergebnis in der Übersicht', (await tafel()).join('|') === tafelSoll.join('|'), await tafel())
  const [liste] = await Promise.all([s.waitForEvent('download'), s.click('#test-sichern')])
  const test = JSON.parse(readFileSync(await liste.path(), 'utf8')).test
  soll('Antworten beider Tests', test.nach.bis && test.vor.bogen !== test.nach.bogen && test.nach.antworten.length === n, test)

  // Gautschbrief: erst, wenn in jedem Fach das Spatium steht
  soll('Brief noch zu', await s.isHidden('#brief'))
  await aendern(`(Z) => { for (const f of ${JSON.stringify(Object.keys(fach))}) if (f !== 'LI') Z.stufen[f + 0] = 1; delete Z.stufen.LI0; Z.ok = [] }`)
  await schaffen('LI')
  await s.click('text=Zum Gautschbrief')
  soll('Fokus auf dem Namen', await s.evaluate(() => document.activeElement.id) === 'brief-name')
  await s.keyboard.type('Zoé Muster')
  const [brief] = await Promise.all([s.waitForEvent('download'), s.click('#brief-laden')])
  const bild = readFileSync(await brief.path())
  soll('Brief als Bild', brief.suggestedFilename() === 'gautschbrief.png' && bild.subarray(1, 4).toString() === 'PNG' && bild.readUInt32BE(16) === 1080 && bild.length > 20000, bild.length)
  soll('Brief in Worten', /Zoé Muster hat die Setzerlehre bestanden/.test(await s.getAttribute('#brief-bild', 'aria-label')))
  await s.click('#loeschen')
  soll('Löschen fragt nach', Object.keys((await stand()).stufen).length > 0)
  await s.click('#loeschen')
  soll('gelöscht', !Object.keys((await stand()).stufen).length && await s.isHidden('#brief'))

  // Ohne localStorage: gleich spielbar, und die Seite sagt, was gilt
  const o = await oeffnen(() => Object.defineProperty(window, 'localStorage', { get () { throw new DOMException('zu', 'SecurityError') } }))
  soll('sagt, dass nichts bleibt', /speichert nichts/.test(await o.textContent('#speicher')))
  await schaffen('LI', o)
  await o.click('#hinaus')
  soll('ohne Speicher gemerkt', await stufe('LI', 0, o).evaluate((b) => b.classList.contains('voll')))

  const draussen = anfragen.filter((u) => !u.startsWith(hier) && !/^(data|blob):/.test(u) && !u.startsWith('https://rsa.saetzerei.com/schrift/'))
  soll('Spiel ohne Anfrage nach draussen', !draussen.length, draussen)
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

  // Trennleiter und Stapel: Der Browser hat sie bei irgendeiner Breite, umbruch.js seltener
  const zaehle = (absatz, regel) => seite.evaluate(([absatz, regel]) => {
    const wahl = document.querySelector('#zeilenfall-absatz'); const zug = document.querySelector('#breite-zeilenfall')
    wahl.value = absatz; wahl.dispatchEvent(new Event('change'))
    return ['browser', 'umbruch'].map((wer) => {
      document.querySelector(`#zeilenfall input[value="${wer}"]`).checked = true
      let n = 0
      for (let b = 12; b <= 21; b += 0.25) {
        zug.value = b; zug.dispatchEvent(new Event('input'))
        n += document.querySelector('#zeilenfall .stand').textContent.split(regel).length - 1
      }
      return n
    })
  }, [absatz, regel])
  for (const [absatz, regel] of [['1', 'MA11'], ['2', 'MA07']]) {
    const [vor, nach] = await zaehle(absatz, regel)
    soll(`${regel} im Vergleich`, vor > 0 && nach < vor, { vor, nach })
  }

  // Versuche: Jeder Zustand zeigt die Fassung und das Urteil des Kerns aus den Daten
  const nurText = (html) => seite.evaluate((h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent }, html)
  const daten = JSON.parse(await seite.locator('#versuche-daten').textContent())
  const zeigt = async (ort, f, name) => {
    const [satz, stand] = await Promise.all([seite.locator(`${ort} .satz`).textContent(), seite.locator(`${ort} .stand`).textContent()])
    const [html, text] = [await nurText(f.html), await nurText(f.text)]
    soll(name, satz === html && stand.startsWith(text), { satz, html, stand, text })
  }
  soll('Versuche sichtbar', await seite.locator('.versuch:visible').count() === 6)
  for (const b of daten.leer) {
    await seite.selectOption('#leer-beispiel', b.regel)
    for (const [w, f] of Object.entries(b.je)) {
      await seite.check(`input[name="leer"][value="${w}"]`)
      await zeigt('#versuch-leerzeichen', f, `Leerzeichen ${b.regel} ${w}`)
    }
  }
  for (const b of daten.strich) {
    await seite.selectOption('#strich-beispiel', b.regel)
    for (const [w, f] of Object.entries(b.je)) {
      const [s, a] = w.split(/-(?=[^-]+$)/)
      await seite.check(`input[name="strich"][value="${s}"]`); await seite.check(`input[name="abstand"][value="${a}"]`)
      await zeigt('#versuch-striche', f, `Strich ${b.regel} ${w}`)
    }
  }
  for (const [sp, x] of Object.entries(daten.anfuehrung)) {
    await seite.check(`input[name="anfuehrung"][value="${sp}"]`)
    soll(`Anführung ${sp}`, await seite.locator('#versuch-anfuehrung .satz').textContent() === await nurText(x.html))
  }
  for (const [k, x] of daten.ligatur.entries()) {
    await seite.selectOption('#ligatur-wort', String(k))
    for (const w of ['an', 'fuge']) {
      if (!x.je[w]) { soll(`Ligatur ${x.wort} gesperrt`, await seite.locator('input[name="ligatur"][value="fuge"]').isDisabled()); continue }
      await seite.check(`input[name="ligatur"][value="${w}"]`)
      await zeigt('#versuch-ligatur', x.je[w], `Ligatur ${x.wort} ${w}`)
    }
  }
  soll('Ligaturschrift geladen', await seite.evaluate(() => [...document.fonts].some((f) => /Ligaturprobe/.test(f.family) && f.status === 'loaded')))

  // Regler mit der Tastatur: Spalte schmaler, Urteil und Ansage folgen
  await seite.uncheck('#viereck-gekoppelt')
  await seite.locator('#viereck-durchschuss').press('Home')
  soll('Viereck per Tastatur', /MA05 Durchschuss 100/.test(await seite.locator('#versuch-viereck .befund').textContent()) &&
    await seite.getAttribute('#viereck-durchschuss', 'aria-valuetext') === '100 Prozent', await seite.locator('#versuch-viereck .befund').textContent())
  await seite.check('#viereck-gekoppelt')
  await seite.locator('#viereck-spalte').press('End')
  soll('Viereck gekoppelt', !/✗/.test(await seite.locator('#versuch-viereck .befund').innerText()) && await seite.locator('#versuch-viereck .befund .fund').count() === 0,
    await seite.locator('#versuch-viereck .befund').textContent())

  // Sichtmodus: Marken ja, Text und Umbruch wie zuvor; danach ist alles wieder da
  const lexikon = () => seite.evaluate(() => ({ text: document.querySelector('#regeln').textContent, hoehen: [...document.querySelectorAll('.regel')].map((r) => r.offsetHeight).join() }))
  const vorSicht = await lexikon()
  await seite.locator('#sicht').press('Enter')
  const mitSicht = await lexikon()
  soll('Sichtmodus an', await seite.getAttribute('#sicht', 'aria-pressed') === 'true' && await seite.locator('#regeln [data-sicht]').count() > 1000 && await seite.isVisible('#legende'))
  soll('Sichtmodus ändert nichts', mitSicht.text === vorSicht.text && mitSicht.hoehen === vorSicht.hoehen)
  await seite.selectOption('#leer-beispiel', daten.leer[0].regel)
  await seite.locator('#sicht').press('Enter')
  soll('Sichtmodus aus', await seite.locator('#regeln [data-sicht]').count() === 0 && (await lexikon()).hoehen === vorSicht.hoehen)

  // ‹Ausprobieren› wählt das Beispiel der Regel und nimmt den Fokus mit
  const sprung = seite.locator('.ausprobieren a[data-wahl]').first()
  const wahl = await sprung.getAttribute('data-wahl')
  await sprung.press('Enter')
  soll('Ausprobieren', await seite.evaluate((w) => { const v = document.querySelector(location.hash); return document.activeElement === v && v.querySelector('select').value === w }, wahl), wahl)
  // Beim Sprung zum Anker holt Chromium das Symbol der Seite neu
  soll('Lernen ohne Anfrage', anfragen.slice(vorher).every((u) => /^(data|blob):/.test(u) || u === `${hier}icon.png`), anfragen.slice(vorher))

  // Die Stelle in der Vorschau führt zur Regel, auch per Tastatur
  await seite.locator('#vorschau a', { hasText: '„' }).press('Enter')
  soll('Klick zur Regel', seite.url().endsWith('#AZ01'), seite.url())

  await setzerlehre()
} catch (e) {
  fehler.push(String(e.message || e).split('\n').slice(0, 12).join(' | '))
} finally {
  await browser.close()
  server.close()
}
for (const f of fehler) console.log('FEHLER', f)
console.log(fehler.length ? `Browser: ${fehler.length} Fehler` : 'Browser: derselbe Kern, dieselbe Fassung, keine Anfrage nach draussen')
process.exit(fehler.length ? 1 : 0)
