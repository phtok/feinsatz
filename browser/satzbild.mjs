#!/usr/bin/env node
// /feinsatz · Satzbild — was nur der Browser sieht: die Familie MA (Makro).
//
// Abwählbares Modul neben dem Kern. Es lädt jede HTML-Seite eines Ordners in
// Chromium auf drei Achsen (schmal, quer, weit) und misst den gesetzten Text
// nach den Regeln der Familie MA in regeln.json:
//
//   MA01 Zeilenmass  höchstens --max Zeichen je Zeile (Standard 75)
//   MA02 Titel       Titel, dessen Schlusszeile kürzer ist als die Hälfte der
//                    längsten (ohne text-wrap: balance)
//   MA03 Schluss     Absatz, dessen Schlusszeile ein einzelnes kurzes Wort
//                    trägt (ohne text-wrap: pretty)
//   MA04 Rand        Text mindestens --rand px (Standard 16) vom Rand des
//                    Bildschirms; die Seite scrollt nicht seitlich
//   MA05 Durchschuss Zeilenabstand im Fliesstext 115–170 % des Schriftgrads
//
// Ausnahmen: data-feinsatz="aus" oder data-umbruch="frei" auf dem Element
// oder einem Vorfahren (MA01, MA02, MA03, MA05); data-rand="frei" und
// seitlich scrollbare Bereiche (MA04). Einzelne Regeln abwählen: --ohne MA05.
//
//   npx feinsatz-satzbild [ordner] [--max 75] [--rand 16] [--ohne MA02,MA05]
//                         [--netz] [--check]
//
// Ohne --check ein Bericht, mit --check ein Tor (Exit 1 bei Fund). Fremde
// Adressen (Schriften von einem CDN) bleiben gesperrt, ausser mit --netz.
// Braucht playwright-core und einen Chromium (CHROMIUM_PATH oder Playwright).

import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs'
import { createServer } from 'node:http'
import { join, extname, relative, resolve } from 'node:path'

const REGELN = {
  MA01: 'Zeilenmass',
  MA02: 'Titel ausgleichen',
  MA03: 'Schlusszeile',
  MA04: 'Rand',
  MA05: 'Durchschuss'
}
const DURCHSCHUSS = [1.15, 1.7]

const args = process.argv.slice(2)
const MIT_WERT = ['--max', '--rand', '--ohne']
const wert = (name, standard) => args.includes(name) ? args[args.indexOf(name) + 1] : standard
const check = args.includes('--check')
const netz = args.includes('--netz')
const MAX = Number(wert('--max', 75))
const RAND = Number(wert('--rand', 16))
const OHNE = wert('--ohne', '').split(',').map(s => s.trim().toUpperCase()).filter(Boolean)
for (const id of OHNE) {
  if (!REGELN[id]) {
    console.error(`--ohne ${id}: keine Regel des Satzbilds (${Object.keys(REGELN).join(', ')})`)
    process.exit(2)
  }
}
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
const MESSEN = ({ max, rand, ohne, durchschuss }) => {
  const funde = []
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

  // MA01 Zeilenmass
  const gang = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  const lauf = document.createRange()
  for (let t = gang.nextNode(); t && an('MA01'); t = gang.nextNode()) {
    const el = t.parentElement
    if (!el || el.closest(AUS) || NIE.includes(el.tagName)) continue
    const text = t.textContent.replace(/\s+/g, ' ').trim()
    if (text.length < 40 || !sichtbar(el)) continue
    lauf.selectNodeContents(t)
    const kaesten = [...lauf.getClientRects()].filter(r => r.width > 1 && r.height > 1)
    if (!kaesten.length) continue
    const proZeichen = kaesten.reduce((s, r) => s + r.width, 0) / text.length
    const zeichen = Math.round(Math.max(...kaesten.map(r => r.width)) / proZeichen)
    if (zeichen > max) funde.push({ regel: 'MA01', wo: wo(el), probe: `${zeichen} Zeichen: ${kurz(text)}` })
  }

  // MA02, MA03 Umbruch; MA05 Durchschuss
  const fliesst = el => !el.querySelector('br') && [...el.querySelectorAll('*')].every(k => {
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
  const TITEL = 'h1, h2, h3, h4, h5, h6, legend, summary'
  const ABSATZ = 'p, li, dd, dt, blockquote, figcaption, caption'
  for (const el of document.body.querySelectorAll(`${TITEL}, ${ABSATZ}`)) {
    if (el.closest(AUS)) continue
    const text = el.textContent.replace(/\s+/g, ' ').trim()
    if (!text.includes(' ') || !fliesst(el) || !sichtbar(el)) continue
    const z = zeilen(el)
    if (z.length < 2) continue
    const breit = z.map(x => x.rechts - x.links)
    const anteil = breit[breit.length - 1] / Math.max(...breit)
    const cs = getComputedStyle(el)
    const wrap = cs.textWrap || ''
    if (el.matches(TITEL)) {
      if (an('MA02') && !wrap.includes('balance') && anteil < 0.5) {
        funde.push({ regel: 'MA02', wo: wo(el), probe: `Schlusszeile ${Math.round(100 * anteil)} %: ${kurz(text)}` })
      }
      continue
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
    if (!an('MA03') || text.split(' ').length < 6 || /pretty|balance/.test(wrap)) continue
    const letzte = z[z.length - 1]
    let woerter = 0
    const g = document.createTreeWalker(el, NodeFilter.SHOW_TEXT)
    const r = document.createRange()
    for (let t = g.nextNode(); t && woerter < 2; t = g.nextNode()) {
      for (const m of t.textContent.matchAll(/\S+/g)) {
        r.setStart(t, m.index); r.setEnd(t, m.index + m[0].length)
        const k = r.getClientRects()[0]
        if (k && Math.abs((k.top + k.bottom) / 2 - letzte.mitte) < k.height / 2) woerter++
        if (woerter >= 2) break
      }
    }
    if (woerter === 1 && anteil < 0.25) {
      funde.push({ regel: 'MA03', wo: wo(el), probe: `ein Wort allein: …${text.slice(-40)}` })
    }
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
  return [...je.values()]
}

const liste = seiten(WURZEL)
const pfad = process.env.CHROMIUM_PATH
const browser = await chromium.launch(pfad && existsSync(pfad) ? { executablePath: pfad } : {})
const server = await serviere(WURZEL)
const hier = `http://127.0.0.1:${server.port}`
let zahl = 0
for (const rel of liste) {
  for (const achse of ACHSEN) {
    const seite = await browser.newPage({ viewport: { width: achse.width, height: achse.height } })
    await seite.route('**/*', r => netz || r.request().url().startsWith(hier)
      || r.request().url().startsWith('data:') ? r.continue() : r.abort())
    try {
      await seite.goto(`${hier}/${rel}`, { waitUntil: 'load', timeout: 30000 })
      await seite.evaluate(() => document.fonts.ready)
      const funde = await seite.evaluate(MESSEN, { max: MAX, rand: RAND, ohne: OHNE, durchschuss: DURCHSCHUSS })
      for (const f of funde) {
        zahl++
        console.log(`${check ? '✗' : '·'} ${rel} [${achse.tag}]  ${f.regel} ${REGELN[f.regel]}  ${f.wo}: ${f.probe}`)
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
console.log(zahl ? `\n${zahl} Fund${zahl === 1 ? '' : 'e'} im Satzbild (${n})` : `✓ Satzbild: ${n} gemessen`)
process.exit(check && zahl ? 1 : 0)
