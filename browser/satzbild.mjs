#!/usr/bin/env node
// /feinsatz · Satzbild — was nur der Browser sieht: Zeilenmass und Umbruch.
//
// Abwählbares Modul neben dem Kern. Es lädt jede HTML-Seite eines Ordners in
// Chromium auf drei Achsen (schmal, quer, weit) und misst den gesetzten Text:
//
//   Zeilenmass  Zeichen pro Zeile der breitesten Zeile eines Textknotens
//               über --max (Standard 75).
//   Umbruch     Titel, dessen Schlusszeile kürzer ist als die Hälfte der
//               längsten (ohne text-wrap: balance); Absatz, dessen
//               Schlusszeile ein einzelnes kurzes Wort trägt (ohne pretty).
//
// Ausnahmen: data-feinsatz="aus" oder data-umbruch="frei" auf dem Element
// oder einem Vorfahren.
//
//   npx feinsatz-satzbild [ordner] [--max 75] [--check]
//
// Ohne --check ein Bericht, mit --check ein Tor (Exit 1 bei Fund).
// Braucht playwright-core und einen Chromium (CHROMIUM_PATH oder Playwright).

import { readFileSync, readdirSync, statSync, existsSync } from 'node:fs'
import { createServer } from 'node:http'
import { join, extname, relative, resolve } from 'node:path'

const args = process.argv.slice(2)
const wert = (name, standard) => args.includes(name) ? args[args.indexOf(name) + 1] : standard
const check = args.includes('--check')
const MAX = Number(wert('--max', 75))
const WURZEL = resolve(args.find((a, i) => !a.startsWith('--') && !['--max'].includes(args[i - 1])) ?? '.')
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
const MESSEN = (max) => {
  const funde = []
  const AUS = '[data-feinsatz="aus"], [data-umbruch="frei"], svg, pre, code, [contenteditable="true"]'
  const sichtbar = el => {
    for (let e = el; e && e !== document.documentElement; e = e.parentElement) {
      const cs = getComputedStyle(e)
      if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return false
    }
    return true
  }
  const wo = el => el.tagName.toLowerCase() + (typeof el.className === 'string' && el.className.trim()
    ? '.' + el.className.trim().split(/\s+/).join('.') : '')

  // Zeilenmass
  const gang = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT)
  const lauf = document.createRange()
  for (let t = gang.nextNode(); t; t = gang.nextNode()) {
    const el = t.parentElement
    if (!el || el.closest(AUS) || ['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE'].includes(el.tagName)) continue
    const text = t.textContent.replace(/\s+/g, ' ').trim()
    if (text.length < 40 || !sichtbar(el)) continue
    lauf.selectNodeContents(t)
    const kaesten = [...lauf.getClientRects()].filter(r => r.width > 1 && r.height > 1)
    if (!kaesten.length) continue
    const proZeichen = kaesten.reduce((s, r) => s + r.width, 0) / text.length
    const zeichen = Math.round(Math.max(...kaesten.map(r => r.width)) / proZeichen)
    if (zeichen > max) funde.push({ regel: 'Zeilenmass', wo: wo(el), probe: `${zeichen} Zeichen: ${text.slice(0, 48)}` })
  }

  // Umbruch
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
    const wrap = getComputedStyle(el).textWrap || ''
    if (el.matches(TITEL)) {
      if (!wrap.includes('balance') && anteil < 0.5) {
        funde.push({ regel: 'Umbruch', wo: wo(el), probe: `Titel, Schlusszeile ${Math.round(100 * anteil)} %: ${text.slice(0, 48)}` })
      }
      continue
    }
    if (text.split(' ').length < 6 || /pretty|balance/.test(wrap)) continue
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
      funde.push({ regel: 'Umbruch', wo: wo(el), probe: `Absatz endet mit einem Wort allein: …${text.slice(-48)}` })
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
let zahl = 0
for (const rel of liste) {
  for (const achse of ACHSEN) {
    const seite = await browser.newPage({ viewport: { width: achse.width, height: achse.height } })
    await seite.route('**/*', r => r.request().url().startsWith(`http://127.0.0.1:${server.port}`)
      || r.request().url().startsWith('data:') ? r.continue() : r.abort())
    try {
      await seite.goto(`http://127.0.0.1:${server.port}/${rel}`, { waitUntil: 'load', timeout: 15000 })
      await seite.evaluate(() => document.fonts.ready)
      for (const f of await seite.evaluate(MESSEN, MAX)) {
        zahl++
        console.log(`${check ? '✗' : '·'} ${rel} [${achse.tag}]  ${f.regel}  ${f.wo}: ${f.probe}`)
      }
    } catch (e) {
      console.error(`${rel} [${achse.tag}]: ${e.message.split('\n')[0]}`)
    } finally {
      await seite.close()
    }
  }
}
server.zu()
await browser.close()
console.log(zahl ? `\n${zahl} Fund${zahl === 1 ? '' : 'e'} im Satzbild (${liste.length} Seite${liste.length === 1 ? "" : "n"})`
  : `✓ Satzbild: ${liste.length} Seite${liste.length === 1 ? '' : 'n'} gemessen`)
process.exit(check && zahl ? 1 : 0)
