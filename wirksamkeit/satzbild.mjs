#!/usr/bin/env node
// Satzbild: dieselben Seiten in drei Breiten, je mit und ohne umbruch.js.
//
//   node wirksamkeit/satzbild.mjs                   die HTML-Prüflinge
//   node wirksamkeit/satzbild.mjs seite --netz      ein Ordner mit HTML-Seiten
//   node wirksamkeit/satzbild.mjs --json
//   node wirksamkeit/satzbild.mjs --paare <ordner>  Bogen für den blinden Paarvergleich
//
// Gezählt wird, was der Browser gesetzt hat, nicht was umbruch.js über sich sagt:
//   Cliffhanger  kleines Wort am Zeilenende, die nächste Zeile endet links davon (MA09)
//   Nase         ragt über 4,5 % der Spalte über beide Nachbarinnen hinaus (MA16)
//   Stapel       dasselbe Wort an drei Zeilenanfängen oder -enden (MA11)
//   Streuung     Standardabweichung der Zeilenlängen in Prozent der Spalte,
//                ohne Schlusszeile, gemittelt über die Absätze ab drei Zeilen
//   Zeilen       was der gerechnete Umbruch an Zeilen kostet
//
// umbruch.js rechnet gegen Cliffhanger, Nasen und Stapel. Weniger davon zeigt,
// dass es tut, was es soll, nicht dass Lesende es schöner finden: Dafür gibt es
// den Paarvergleich, und den machen Personen.
//
// Braucht playwright-core und Chromium (CHROMIUM_PATH). Ohne --netz lädt keine
// Seite etwas von draussen; Schriften aus dem Netz fehlen dann.
import { existsSync, mkdirSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs'
import { extname, join, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HIER = fileURLToPath(new URL('.', import.meta.url))
const args = process.argv.slice(2)
const paare = args.includes('--paare') ? args[args.indexOf('--paare') + 1] : null
if (args.includes('--paare') && (!paare || paare.startsWith('--'))) { console.error('--paare braucht einen Ordner'); process.exit(2) }
const netz = args.includes('--netz')
const ordner = args.find((a, i) => !a.startsWith('--') && args[i - 1] !== '--paare')
const wurzel = resolve(ordner ?? join(HIER, 'prueflinge'))
const BREITEN = [375, 812, 1440]
const TYPEN = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.woff2': 'font/woff2' }

const seiten = readdirSync(wurzel, { recursive: true }).map(String)
  .filter((n) => extname(n) === '.html' && !n.includes('node_modules') && (ordner || n.endsWith('richtig.html'))).sort()
if (!seiten.length) { console.error(`${wurzel}: keine HTML-Seite`); process.exit(2) }

let chromium
try { ({ chromium } = await import('playwright-core')) } catch { console.error('braucht playwright-core: npm install --no-save playwright-core'); process.exit(3) }
const pfad = process.env.CHROMIUM_PATH
const browser = await chromium.launch(pfad && existsSync(pfad) ? { executablePath: pfad } : {})
const ORT = 'http://satzbild.test/'
const kern = readFileSync(join(HIER, '../browser/umbruch.js'), 'utf8')

async function oeffnen (rel, width) {
  const s = await browser.newPage({ viewport: { width, height: 1000 }, deviceScaleFactor: paare ? 2 : 1 })
  await s.route('**/*', (r) => {
    const url = r.request().url()
    if (!url.startsWith(ORT)) return netz || url.startsWith('data:') ? r.continue() : r.abort()
    const datei = join(wurzel, decodeURIComponent(new URL(url).pathname))
    if (!datei.startsWith(wurzel) || !existsSync(datei) || statSync(datei).isDirectory()) return r.fulfill({ status: 404, body: '' })
    return r.fulfill({ contentType: TYPEN[extname(datei)] || 'application/octet-stream', body: readFileSync(datei) })
  })
  await s.goto(ORT + rel.split('\\').join('/'), { waitUntil: 'load' })
  // Von uns geladen, setzt umbruch.js nichts von selbst: hier entscheidet der Versuch
  await s.evaluate(async (code) => {
    await document.fonts.ready
    if (!window.feinsatzUmbruch) {
      const x = document.createElement('script')
      x.dataset.absaetze = 'nichts-von-selbst'; x.textContent = code
      document.head.append(x)
    }
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))
  }, kern)
  return s
}

// Läuft im Browser: setzt alle Absätze mit oder ohne umbruch.js und zählt
const MESSEN = (mit) => {
  const U = window.feinsatzUmbruch
  const absaetze = [...document.querySelectorAll('main p')].filter((p) => {
    const cs = getComputedStyle(p)
    return p.offsetParent && !p.closest('[data-feinsatz="aus"], [data-umbruch="frei"], [contenteditable="true"]') &&
      !p.querySelector('br:not(.umbruch)') && !/justify|center|right|end/.test(cs.textAlign) && !(cs.textWrap || '').includes('balance') &&
      [...p.querySelectorAll('*')].every((k) => /^(inline|contents|none)/.test(getComputedStyle(k).display))
  })
  const zeilen = (p) => {
    const z = []; const r = document.createRange()
    let mitte = null; let links = 0
    for (const w of U.woerter(p)) {
      r.setStart(w.vonKnoten, w.von); r.setEnd(w.bisKnoten, w.bis)
      const teile = []
      for (const k of r.getClientRects()) {
        if (k.width < 1) continue
        const m = (k.top + k.bottom) / 2
        // Neue Zeile: anderer Ort in der Höhe (in Spalten auch weiter oben) und wieder links
        if (mitte === null || (Math.abs(m - mitte) > k.height / 2 && (k.left <= links || m < mitte))) {
          mitte = m; z.push({ links: k.left, rechts: k.right, woerter: [] })
        }
        links = k.left
        const zeile = z[z.length - 1]
        zeile.links = Math.min(zeile.links, k.left); zeile.rechts = Math.max(zeile.rechts, k.right)
        if (teile[teile.length - 1] !== zeile) teile.push(zeile)
        const da = zeile.woerter.find((x) => x.w === w)
        if (!da) zeile.woerter.push({ w, text: w.text.replace(/\u00ad/g, ''), links: k.left, geteilt: false })
      }
      if (teile.length > 1) for (const t of teile) t.woerter.find((x) => x.w === w).geteilt = true
    }
    return z.map((x) => ({ breite: x.rechts - x.links, woerter: x.woerter.map((w) => ({ ...w, ab: w.links - x.links })) }))
  }
  return absaetze.map((p, nr) => {
    for (const br of p.querySelectorAll('br.umbruch')) br.remove()
    p.normalize()
    if (mit) U.setze(p)
    p.dataset.versuch = nr
    const z = zeilen(p); const cs = getComputedStyle(p)
    const spalte = p.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
    const e = { nr, zeilen: z.length, cliffhanger: 0, nasen: 0, stapel: 0, streuung: null, ganz: p.getClientRects().length === 1, woerter: z.map((x) => x.woerter.length) }
    const kante = (x, ende) => { const w = x.woerter[ende ? x.woerter.length - 1 : 0]; return w && !w.geteilt ? U.rein(w.text) : '' }
    for (let i = 0; i < z.length - 1; i++) {
      const w = z[i].woerter[z[i].woerter.length - 1]
      if (w && !w.geteilt && U.istKlein(p, w.text) && z[i + 1].breite < w.ab - 1) e.cliffhanger++
      if (i > 0 && i < z.length - 2 && z[i].breite - Math.max(z[i - 1].breite, z[i + 1].breite) > U.SCHWELLE * spalte) e.nasen++
      if (i < z.length - 2 && [false, true].some((ende) => kante(z[i], ende) && [1, 2].every((d) => kante(z[i], ende) === kante(z[i + d], ende)))) e.stapel++
    }
    const b = z.slice(0, -1).map((x) => 100 * x.breite / spalte)
    if (b.length > 1) { const m = b.reduce((x, y) => x + y) / b.length; e.streuung = Math.sqrt(b.reduce((x, y) => x + (y - m) ** 2, 0) / b.length) }
    return e
  })
}

const zahlen = (liste) => {
  const summe = (k) => liste.reduce((x, y) => x + y[k], 0)
  const s = liste.filter((x) => x.streuung !== null)
  return { zeilen: summe('zeilen'), cliffhanger: summe('cliffhanger'), nasen: summe('nasen'), stapel: summe('stapel'),
    streuung: s.length ? Math.round(10 * s.reduce((x, y) => x + y.streuung, 0) / s.length) / 10 : null }
}
const ergebnis = []; const proben = []
for (const breite of BREITEN) {
  const ohne = []; const mit = []
  for (const rel of seiten) {
    const s = await oeffnen(rel, breite)
    const a = await s.evaluate(MESSEN, false)
    const bild = async (x) => s.locator(`[data-versuch="${x.nr}"]`).screenshot()
    const vorher = paare ? await Promise.resolve().then(async () => { const m = new Map(); for (const x of a) if (x.ganz && x.zeilen > 2) m.set(x.nr, await bild(x)); return m }) : null
    const b = await s.evaluate(MESSEN, true)
    // Einzeilige Absätze haben keinen Umbruch; gezählt werden dieselben auf beiden Seiten
    for (const x of a) if (x.zeilen > 1) { ohne.push(x); mit.push(b[x.nr]) }
    if (paare) {
      for (const x of a) {
        if (vorher.has(x.nr) && b[x.nr].woerter.join() !== x.woerter.join()) proben.push({ seite: rel, breite, absatz: x.nr + 1, ohne: vorher.get(x.nr), mit: await bild(x) })
      }
    }
    await s.close()
  }
  ergebnis.push({ breite, absaetze: ohne.length, ohne: zahlen(ohne), mit: zahlen(mit) })
}
await browser.close()

if (args.includes('--json')) console.log(JSON.stringify({ seiten: seiten.length, breiten: ergebnis }, null, 1))
else {
  const zelle = (x) => String(x ?? '–').padStart(11)
  console.log(`${seiten.length} ${seiten.length === 1 ? 'Seite' : 'Seiten'} aus ${relative(process.cwd(), wurzel) || '.'}${ordner ? '' : ' (Prüflinge: Probe des Geräts, kein Ergebnis)'}`)
  console.log(`${'Breite'.padEnd(9)}${'Umbruch'.padEnd(12)}${['Absätze', 'Zeilen', 'Cliffhanger', 'Nasen', 'Stapel', 'Streuung %'].map(zelle).join(' ')}`)
  for (const e of ergebnis) {
    for (const art of ['ohne', 'mit']) {
      const z = e[art]
      console.log(`${(art === 'ohne' ? `${e.breite} px` : '').padEnd(9)}${(art === 'ohne' ? 'Browser' : 'umbruch.js').padEnd(12)}${[e.absaetze, z.zeilen, z.cliffhanger, z.nasen, z.stapel, z.streuung?.toFixed(1)].map(zelle).join(' ')}`)
    }
  }
}

// Paarvergleich: Der Bogen geht an die Personen, der Schlüssel bleibt hier.
if (paare) {
  const ziel = resolve(paare); const bogen = join(ziel, 'bogen')
  if (existsSync(bogen)) { console.error(`${bogen} gibt es schon; ein Bogen und sein Schlüssel gehören zusammen`); process.exit(2) }
  mkdirSync(bogen, { recursive: true })
  const kennung = Math.random().toString(36).slice(2, 8)
  const schluessel = proben.map((p, i) => {
    const id = String(i + 1).padStart(2, '0'); const mitLinks = Math.random() < 0.5
    writeFileSync(join(bogen, `${id}-a.png`), mitLinks ? p.mit : p.ohne)
    writeFileSync(join(bogen, `${id}-b.png`), mitLinks ? p.ohne : p.mit)
    return { paar: id, umbruch: mitLinks ? 'a' : 'b', seite: p.seite, breite: p.breite, absatz: p.absatz }
  })
  writeFileSync(join(ziel, 'schluessel.json'), JSON.stringify({ bogen: kennung, paare: schluessel }, null, 1) + '\n')
  const vorlage = readFileSync(join(HIER, 'paarvergleich.html'), 'utf8')
  writeFileSync(join(bogen, 'index.html'), vorlage.replace('%%bogen%%', JSON.stringify({ bogen: kennung, paare: schluessel.map((x) => x.paar) })))
  console.error(`${proben.length} Paare: ${join(paare, 'bogen')} weitergeben, ${join(paare, 'schluessel.json')} nicht`)
}
