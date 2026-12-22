#!/usr/bin/env node
// /feinsatz · Satzbild — was nur der Browser sieht: die Familie MA (Makro).
//
// Abwählbares Modul neben dem Kern. Es lädt jede HTML-Seite eines Ordners in
// Chromium auf drei Achsen (schmal, quer, weit) und misst den gesetzten Text
// nach den Regeln der Familie MA in regeln.json:
//
//   MA01 Zeilenmass  höchstens --max Zeichen je Zeile (Standard 75), geschätzt:
//                    breiteste Zeile eines Blocks durch seine mittlere Zeichenbreite
//   MA02 Titel       Titel, dessen Schlusszeile kürzer ist als die Hälfte der
//                    längsten (ohne text-wrap: balance)
//   MA03 Schluss     Absatz, dessen Schlusszeile ein einzelnes kurzes Wort
//                    trägt (ohne text-wrap: pretty)
//   MA04 Rand        Text mindestens --rand px (Standard 16) vom Rand des
//                    Bildschirms; die Seite scrollt nicht seitlich
//   MA05 Durchschuss Zeilenabstand im Fliesstext 115–170 % des Schriftgrads
//   MA07 Trennstriche  mehr als drei getrennte Zeilen nacheinander
//   MA08 Sprache     kein lang am Dokument (dann trennt der Browser nicht)
//   MA09 Cliffhanger kleines Wort am Zeilenende, die nächste Zeile endet
//                    links davon (Wortliste je Sprache: kleine_woerter_*)
//   MA10 Titel       Wort im Titel über zwei Zeilen getrennt
//   MA11 Stapel      dasselbe Wort an drei Zeilenanfängen oder -enden
//                    übereinander
//   MA16 Nase        Zeile im Flattersatz, die um mehr als 4,5 % der Spalte über
//                    die davor und die danach hinausragt (Mass wie umbruch.js)
//
// Stufen wie im Kern: F Fehler und W Warnung sind Tor, H Hinweis nur Bericht.
// Übersprungene Messungen (MA02, MA03 bei text-wrap: balance oder pretty)
// nennt der Bericht am Ende mit ihrer Zahl.
//
// Zugeklappte <details> misst das Satzbild aufgeklappt.
//
// Ausnahmen: data-feinsatz="aus" oder data-umbruch="frei" auf dem Element
// oder einem Vorfahren (alle ausser MA04, MA08); data-rand="frei" und
// seitlich scrollbare Bereiche (MA04). Einzelne Regeln abwählen: --ohne MA05.
// Ein <br class="umbruch"> (gerechneter Umbruch, browser/umbruch.js) zählt als
// Zeilenwechsel im Absatz; jedes andere <br> nimmt den Absatz aus.
//
//   npx feinsatz-satzbild [ordner] [--max 75] [--rand 16] [--ohne MA02,MA05]
//                         [--profil typo-profil.json] [--netz] [--check]
//
// --profil liest den Hausstil: ‹satzbild› (an, max, rand) und MA-Regeln in
// ‹aus›; Schalter der Kommandozeile gehen vor.
//
// Ohne --check ein Bericht, mit --check ein Tor (Exit 1 bei Fund der Stufe F
// oder W). Fremde Adressen (Schriften von einem CDN) bleiben gesperrt, ausser
// mit --netz. Braucht playwright-core und einen Chromium (CHROMIUM_PATH oder
// Playwright).

import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs'
import { createServer } from 'node:http'
import { join, extname, relative, resolve } from 'node:path'

// Regel: [Name, Stufe]; die Stufe muss der Regeldatei entsprechen (tests/test_regeln.py)
const REGELN = {
  MA01: ['Zeilenmass', 'F'],
  MA02: ['Titel ausgleichen', 'W'],
  MA03: ['Schlusszeile', 'W'],
  MA04: ['Rand', 'F'],
  MA05: ['Durchschuss', 'W'],
  MA07: ['Trennstriche in Folge', 'W'],
  MA08: ['Sprache angegeben', 'F'],
  MA09: ['Cliffhanger', 'W'],
  MA10: ['Titel nicht trennen', 'W'],
  MA11: ['Stapel', 'H'],
  MA16: ['Nase', 'H']
}
const DURCHSCHUSS = [1.15, 1.7]
const TRENNLEITER = 3
const NASE = 0.045 // gleich SCHWELLE in umbruch.js (tests/test_regeln.py)
// Kleine Wörter je Sprache (MA09) aus der Regeldatei: listen.kleine_woerter_<sprache>
const KLEIN = (() => {
  const datei = new URL('../feinsatz/regeln/regeln.json', import.meta.url)
  const listen = JSON.parse(readFileSync(datei, 'utf8')).listen
  return Object.fromEntries(Object.entries(listen)
    .filter(([k]) => k.startsWith('kleine_woerter_'))
    .map(([k, v]) => [k.slice('kleine_woerter_'.length), v.map(w => w.toLowerCase())]))
})()

const args = process.argv.slice(2)
const MIT_WERT = ['--max', '--rand', '--ohne', '--profil']
const wert = (name, standard) => args.includes(name) ? args[args.indexOf(name) + 1] : standard
const check = args.includes('--check')
const netz = args.includes('--netz')
const PROFIL = (() => {
  const datei = wert('--profil', '')
  if (!datei) return {}
  try {
    return JSON.parse(readFileSync(datei, 'utf8'))
  } catch (e) {
    console.error(`--profil ${datei}: ${e.message}`)
    process.exit(2)
  }
})()
if (PROFIL.satzbild?.an === false) {
  console.log(`○ Satzbild: im Profil ‹${PROFIL.id}› aus, nichts gemessen`)
  process.exit(0)
}
const MAX = Number(wert('--max', PROFIL.satzbild?.max ?? 75))
const RAND = Number(wert('--rand', PROFIL.satzbild?.rand ?? 16))
const OHNE = wert('--ohne', '').split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
for (const id of OHNE) {
  if (!REGELN[id]) {
    console.error(`--ohne ${id}: keine Regel des Satzbilds (${Object.keys(REGELN).join(', ')})`)
    process.exit(2)
  }
}
// Das Profil darf auch Regeln des Kerns abwählen; hier zählen die des Satzbilds
for (const id of PROFIL.aus?.regeln ?? []) if (REGELN[id]) OHNE.push(id)
const WURZEL = resolve(args.find((a, i) => !a.startsWith('--') && !MIT_WERT.includes(args[i - 1])) ?? '.')
const ACHSEN = [{ tag: 'schmal', width: 375, height: 812 },
                { tag: 'quer', width: 812, height: 375 },
                { tag: 'weit', width: 1440, height: 1000 }]
const UEBERGANGEN = ['node_modules', '.git', 'dist', 'build', 'vendor']
const TYPEN = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript',
                '.mjs': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml',
                '.png': 'image/png', '.jpg': 'image/jpeg', '.webp': 'image/webp',
                '.woff2': 'font/woff2', '.woff': 'font/woff' }

let chromium
try {
  ({ chromium } = await import('playwright-core'))
} catch {
  console.error('feinsatz-satzbild braucht playwright-core: npm i -D playwright-core')
  process.exit(2)
}

function seiten (ordner, aus = []) {
  for (const name of readdirSync(ordner)) {
    if (UEBERGANGEN.includes(name) || name.startsWith('.')) continue
    const voll = join(ordner, name)
    if (statSync(voll).isDirectory()) seiten(voll, aus)
    else if (extname(name) === '.html') aus.push(relative(WURZEL, voll).split('\\').join('/'))
  }
  return aus.sort()
}

function serviere (wurzel) {
  return new Promise(fertig => {
    const s = createServer((req, res) => {
      let p = decodeURIComponent(req.url.split('?')[0])
      if (p.endsWith('/')) p += 'index.html'
      const datei = join(wurzel, p)
      if (!datei.startsWith(wurzel) || !existsSync(datei) || statSync(datei).isDirectory()) {
        res.writeHead(404).end('')
        return
      }
      res.writeHead(200, { 'content-type': TYPEN[extname(datei)] || 'application/octet-stream' })
      res.end(readFileSync(datei))
    })
    s.listen(0, '127.0.0.1', () => fertig({ port: s.address().port, zu: () => s.close() }))
  })
}

// Läuft im Browser
const MESSEN = ({ max, rand, ohne, durchschuss, leiter, nase, klein }) => {
  const funde = []
  // Wo der Browser selbst ausgleicht (text-wrap), misst das Satzbild nicht: gezählt, nicht verschwiegen
  const uebersprungen = { MA02: 0, MA03: 0 }
  const an = id => !ohne.includes(id)
  const AUS = '[data-feinsatz="aus"], [data-umbruch="frei"], svg, pre, code, [contenteditable="true"]'
  const NIE = ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE']
  const sichtbar = el => {
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e)
      if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return false
      // nur für Vorleser (1 px, abgeschnitten)
      if (cs.overflow !== 'visible' || cs.clip !== 'auto') {
        const k = e.getBoundingClientRect()
        if (k.width <= 1 || k.height <= 1) return false
      }
    }
    return true
  }
  const wo = el => el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
    ? '.' + el.className.trim().split(/\s+/).join('.') : '')
  const kurz = s => s.length > 48 ? s.slice(0, 47) + '…' : s

  // MA01 Zeilenmass, geschätzt: je Block (Absatz, Zelle, Titel …) die breiteste
  // Zeile durch die mittlere Zeichenbreite des Blocks. Inline-Auszeichnung
  // (em, a, strong) teilt den Block nicht.
  const block = el => {
    let b = el
    while (b.parentElement && b !== document.body && /^(inline|contents)/.test(getComputedStyle(b).display)) {
      b = b.parentElement
    }
    return b
  }
  const bloecke = new Map()
  const gang = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  for (let t = gang.nextNode(); t && an('MA01'); t = gang.nextNode()) {
    const el = t.parentElement
    if (!el || el.closest(AUS) || NIE.includes(el.tagName) || !t.textContent.trim()) continue
    const b = block(el)
    if (!bloecke.has(b)) bloecke.set(b, [])
    bloecke.get(b).push(t)
  }
  const lauf = document.createRange()
  for (const [b, knoten] of bloecke) {
    const text = knoten.map(x => x.textContent).join('').replace(/\s+/g, ' ').trim()
    if (text.length < 40 || !sichtbar(b)) continue
    const z = []
    let summe = 0
    for (const x of knoten) {
      lauf.selectNodeContents(x)
      for (const k of lauf.getClientRects()) {
        if (k.width <= 1 || k.height <= 1) continue
        summe += k.width
        const da = z.find(y => Math.abs(y.mitte - (k.top + k.bottom) / 2) < k.height / 2)
        if (da) { da.links = Math.min(da.links, k.left); da.rechts = Math.max(da.rechts, k.right) }
        else z.push({ mitte: (k.top + k.bottom) / 2, links: k.left, rechts: k.right })
      }
    }
    if (!z.length) continue
    const zeichen = Math.round(Math.max(...z.map(y => y.rechts - y.links)) / (summe / text.length))
    if (zeichen > max) funde.push({ regel: 'MA01', wo: wo(b), probe: `geschätzt ${zeichen} Zeichen: ${kurz(text)}` })
  }

  // MA02, MA03, MA07, MA09, MA10, MA11, MA16 Umbruch; MA05 Durchschuss
  const fliesst = el => !el.querySelector('br:not(.umbruch)') && [...el.querySelectorAll('*')].every(k => {
    const d = getComputedStyle(k).display
    return d.startsWith('inline') || d === 'contents' || d === 'none'
  })
  const zeilen = el => {
    const r = document.createRange()
    r.selectNodeContents(el)
    const z = []
    for (const k of r.getClientRects()) {
      if (k.width < 1 || k.height < 1) continue
      const da = z.find(x => Math.abs(x.mitte - (k.top + k.bottom) / 2) < k.height / 2)
      if (da) { da.links = Math.min(da.links, k.left); da.rechts = Math.max(da.rechts, k.right) }
      else z.push({ mitte: (k.top + k.bottom) / 2, links: k.left, rechts: k.right })
    }
    return z.sort((a, b) => a.mitte - b.mitte)
  }
  // Jedes Wort mit seinen Kästen je Zeile; ein Wort über zwei Zeilen ist getrennt.
  const woerter = (el, z) => {
    const aus = []
    const g = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
    const r = document.createRange()
    for (let t = g.nextNode(); t; t = g.nextNode()) {
      for (const m of t.textContent.matchAll(/\S+/g)) {
        r.setStart(t, m.index); r.setEnd(t, m.index + m[0].length)
        const teile = new Map()
        for (const k of r.getClientRects()) {
          if (k.width < 1 || k.height < 1) continue
          const i = z.findIndex(x => Math.abs(x.mitte - (k.top + k.bottom) / 2) < k.height / 2)
          if (i < 0) continue
          const da = teile.get(i)
          teile.set(i, da ? { links: Math.min(da.links, k.left), rechts: Math.max(da.rechts, k.right) }
            : { links: k.left, rechts: k.right })
        }
        if (teile.size) aus.push({ text: m[0].replace(/\u00ad/g, ''), teile })
      }
    }
    return aus
  }
  const rein = w => w.toLowerCase().replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '')
  const TITEL = 'h1, h2, h3, h4, h5, h6, legend, summary'
  const ABSATZ = 'p, li, dd, dt, blockquote, figcaption, caption'
  for (const el of document.body.querySelectorAll(`${TITEL}, ${ABSATZ}`)) {
    if (el.closest(AUS)) continue
    const text = el.textContent.replace(/\u00ad/g, '').replace(/\s+/g, ' ').trim()
    if (!text || !fliesst(el) || !sichtbar(el)) continue
    const z = zeilen(el)
    if (z.length < 2) continue
    const w = woerter(el, z)
    const getrennt = w.filter(x => x.teile.size > 1)
    const breit = z.map(x => x.rechts - x.links)
    const anteil = breit[breit.length - 1] / Math.max(...breit)
    const cs = getComputedStyle(el)
    const wrap = cs.textWrap || ''
    if (el.matches(TITEL)) {
      if (an('MA10') && getrennt.length) {
        funde.push({ regel: 'MA10', wo: wo(el), probe: `${kurz(getrennt[0].text)} getrennt: ${kurz(text)}` })
      }
      if (an('MA02') && text.includes(' ') && wrap.includes('balance')) uebersprungen.MA02++
      else if (an('MA02') && text.includes(' ') && anteil < 0.5) {
        funde.push({ regel: 'MA02', wo: wo(el), probe: `Schlusszeile ${Math.round(100 * anteil)} %: ${kurz(text)}` })
      }
      continue
    }
    if (!text.includes(' ')) continue
    // Wörter je Zeile, von links nach rechts (Teile getrennter Wörter auf beiden Zeilen)
    const jeZeile = z.map(() => [])
    for (const x of w) for (const [i, k] of x.teile) jeZeile[i].push({ ...k, wort: x })
    for (const l of jeZeile) l.sort((a, b) => a.links - b.links)
    if (an('MA07')) {
      let folge = 0
      let laengste = 0
      for (let i = 0; i < z.length - 1; i++) {
        const geteilt = getrennt.some(x => x.teile.has(i) && x.teile.has(i + 1))
        folge = geteilt ? folge + 1 : 0
        laengste = Math.max(laengste, folge)
      }
      if (laengste > leiter) {
        funde.push({ regel: 'MA07', wo: wo(el), probe: `${laengste} getrennte Zeilen in Folge: ${kurz(text)}` })
      }
    }
    if (an('MA09')) {
      const sprache = (el.closest('[lang]')?.getAttribute('lang') || '').toLowerCase().split('-')[0]
      const liste = klein[sprache] || []
      for (let i = 0; i < z.length - 1 && liste.length; i++) {
        const letztes = jeZeile[i][jeZeile[i].length - 1]
        if (!letztes || letztes.wort.teile.size > 1) continue
        const roh = letztes.wort.text.replace(/^[^\p{L}]+/u, '')
        if (!/^\p{L}+$/u.test(roh) || !liste.includes(roh.toLowerCase())) continue
        if (z[i + 1].rechts < letztes.links - 1) {
          funde.push({ regel: 'MA09', wo: wo(el), probe: `‹${roh}› am Zeilenende: ${kurz(text)}` })
          break
        }
      }
    }
    if (an('MA11')) {
      for (const [ende, lage] of [[false, 'Zeilenanfängen'], [true, 'Zeilenenden']]) {
        // Teile getrennter Wörter zählen nicht: Der Rest eines Worts beginnt keine Zeile neu.
        const kante = jeZeile.map((l, i) => {
          const k = ende ? l[l.length - 1] : l[0]
          const zeilenDesWorts = k ? [...k.wort.teile.keys()] : []
          return k && (ende ? Math.max(...zeilenDesWorts) : Math.min(...zeilenDesWorts)) === i ? rein(k.wort.text) : ''
        })
        const i = kante.findIndex((x, j) => x && x === kante[j + 1] && x === kante[j + 2])
        if (i >= 0) {
          funde.push({ regel: 'MA11', wo: wo(el), probe: `‹${kante[i]}› an drei ${lage}: ${kurz(text)}` })
          break
        }
      }
    }
    // MA16 nur im Flattersatz; die Schlusszeile endet, wo der Text endet, und zählt nicht als Nachbarin
    if (an('MA16') && !/justify|center/.test(cs.textAlign)) {
      const spalte = el.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight)
      let weiteste = 0
      let nr = 0
      for (let i = 1; i < z.length - 2; i++) {
        const ragt = breit[i] - Math.max(breit[i - 1], breit[i + 1])
        if (ragt > nase * spalte && ragt > weiteste) { weiteste = ragt; nr = i + 1 }
      }
      if (nr) {
        funde.push({ regel: 'MA16', wo: wo(el), probe: `Zeile ${nr} ragt ${Math.round(100 * weiteste / spalte)} % der Spalte hinaus: ${kurz(text)}` })
      }
    }
    if (an('MA05') && text.length >= 40) {
      const grad = parseFloat(cs.fontSize)
      let abstand = parseFloat(cs.lineHeight)
      if (!Number.isFinite(abstand)) {
        const schritte = z.slice(1).map((x, i) => x.mitte - z[i].mitte).sort((a, b) => a - b)
        abstand = schritte[Math.floor(schritte.length / 2)]
      }
      const v = abstand / grad
      if (v < durchschuss[0] || v > durchschuss[1]) {
        funde.push({ regel: 'MA05', wo: wo(el), probe: `Zeilenabstand ${Math.round(100 * v)} % des Schriftgrads: ${kurz(text)}` })
      }
    }
    if (!an('MA03') || text.split(' ').length < 6) continue
    if (/pretty|balance/.test(wrap)) {
      uebersprungen.MA03++
      continue
    }
    const schluss = jeZeile[jeZeile.length - 1]
    if (schluss.length === 1 && anteil < 0.25) {
      funde.push({ regel: 'MA03', wo: wo(el), probe: `ein Wort allein: …${text.slice(-40)}` })
    }
  }

  // MA08 Sprache
  if (an('MA08') && !(document.documentElement.getAttribute('lang') || '').trim()) {
    funde.push({ regel: 'MA08', wo: 'html', probe: 'kein lang am Dokument: der Browser trennt nicht' })
  }

  // MA04 Rand
  if (an('MA04')) {
    const vw = document.documentElement.clientWidth
    const ueber = document.documentElement.scrollWidth - vw
    if (ueber > 0) funde.push({ regel: 'MA04', wo: 'html', probe: `Seite scrollt seitlich um ${ueber} px` })
    const rollt = el => {
      for (let e = el; e && e !== document.body; e = e.parentElement) {
        if (['auto', 'scroll'].includes(getComputedStyle(e).overflowX)) return true
      }
      return false
    }
    const g = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
    for (let t = g.nextNode(); t; t = g.nextNode()) {
      const el = t.parentElement
      if (!el || !t.textContent.trim() || NIE.includes(el.tagName)) continue
      if (el.closest('[data-rand="frei"]') || rollt(el) || !sichtbar(el)) continue
      const r = document.createRange()
      r.selectNodeContents(t)
      for (const q of r.getClientRects()) {
        if (q.width <= 1 || q.right <= 0) continue
        if (q.left < rand - 0.5 || q.right > vw - rand + 0.5) {
          const abstand = Math.round(Math.min(q.left, vw - q.right))
          const lage = abstand < 0 ? `${-abstand} px über den Rand` : `${abstand} px vom Rand`
          funde.push({ regel: 'MA04', wo: wo(el), probe: `${lage}: ${kurz(t.textContent.trim())}` })
          break
        }
      }
    }
  }

  const je = new Map()
  for (const f of funde) if (!je.has(f.regel + f.wo)) je.set(f.regel + f.wo, f)
  return { funde: [...je.values()], uebersprungen }
}

const liste = seiten(WURZEL)
const pfad = process.env.CHROMIUM_PATH
const browser = await chromium.launch(pfad && existsSync(pfad) ? { executablePath: pfad } : {})
const server = await serviere(WURZEL)
const hier = `http://127.0.0.1:${server.port}`
let zahl = 0
let hinweise = 0
const uebersprungen = { MA02: 0, MA03: 0 }
for (const rel of liste) {
  for (const achse of ACHSEN) {
    const seite = await browser.newPage({ viewport: { width: achse.width, height: achse.height } })
    await seite.route('**/*', r => netz || r.request().url().startsWith(hier)
      || r.request().url().startsWith('data:') ? r.continue() : r.abort())
    try {
      await seite.goto(`${hier}/${rel}`, { waitUntil: 'load', timeout: 30000 })
      await seite.evaluate(() => document.fonts.ready.then(() =>
        new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))))
      // Zugeklapptes aufklappen: gemessen wird, was Leser nach dem Klick sehen
      await seite.evaluate(() => {
        for (const d of document.querySelectorAll('details')) { d.removeAttribute('name'); d.open = true }
        return new Promise(r => setTimeout(() => requestAnimationFrame(() => requestAnimationFrame(r)), 50))
      })
      const messung = await seite.evaluate(MESSEN, { max: MAX, rand: RAND, ohne: OHNE, durchschuss: DURCHSCHUSS,
                                                     leiter: TRENNLEITER, nase: NASE, klein: KLEIN })
      const funde = messung.funde
      // je Seite einmal zählen (auf der schmalen Achse), nicht je Breite
      if (achse.tag === 'schmal') for (const id in uebersprungen) uebersprungen[id] += messung.uebersprungen[id]
      for (const f of funde) {
        const [name, stufe] = REGELN[f.regel]
        const tor = stufe !== 'H'
        if (tor) zahl++
        else hinweise++
        // wie im Kern: ✗ Tor, · Hinweis (nur Bericht)
        console.log(`${tor ? '✗' : '·'} ${rel} [${achse.tag}]  ${f.regel} ${stufe} ${name}  ${f.wo}: ${f.probe}`)
      }
    } catch (e) {
      console.error(`${rel} [${achse.tag}]: ${e.message.split('\n')[0]}`)
      if (check) zahl++
    } finally {
      await seite.close()
    }
  }
}
server.zu()
await browser.close()
const n = `${liste.length} Seite${liste.length === 1 ? '' : 'n'}`
const h = hinweise ? `, ${hinweise} Hinweis${hinweise === 1 ? '' : 'e'}` : ''
const ueber = [['MA02', 'Titel', 'Titeln', 'balance'], ['MA03', 'Absatz', 'Absätzen', 'pretty oder balance']]
  .filter(([id]) => uebersprungen[id])
  .map(([id, eins, mehr, wert]) => `${id} in ${uebersprungen[id]} ${uebersprungen[id] === 1 ? eins : mehr} (text-wrap: ${wert})`)
if (ueber.length) console.log(`○ übersprungen, dort gleicht der Browser aus: ${ueber.join(', ')}`)
console.log(zahl ? `\n${zahl} Fund${zahl === 1 ? '' : 'e'} im Tor, Satzbild (${n}${h})` : `✓ Satzbild: ${n} gemessen${h}`)
process.exit(check && zahl ? 1 : 0)
