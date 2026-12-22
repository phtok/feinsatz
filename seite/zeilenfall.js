/* /feinsatz · zeilenfall.js — ‹Umbruch im Vergleich›: derselbe Absatz, einmal
   vom Browser gebrochen, einmal von umbruch.js. Gemessen werden die Zeilen,
   wie sie stehen; markiert wird, was das Satzbild meldet (MA03, MA07, MA09,
   MA11, MA16). */
(() => {
  'use strict'
  const feld = document.getElementById('zeilenfall')
  const U = () => window.feinsatzUmbruch
  const p = feld.querySelector('.satz'); const marken = feld.querySelector('.marken'); const stand = feld.querySelector('.stand')
  const zug = feld.querySelector('input[type=range]'); const absatz = feld.querySelector('select')
  const LEITER = +feld.dataset.leiter // so viele Trennstriche in Folge sind erlaubt (satzbild.mjs)

  // Ein Wort über zwei Zeilen ist getrennt: Es steht mit je einem Teil auf beiden
  const zeilen = () => {
    const aus = []; const r = document.createRange()
    for (const w of U().woerter(p)) {
      r.setStart(w.vonKnoten, w.von); r.setEnd(w.bisKnoten, w.bis)
      const kaesten = [...r.getClientRects()].filter((k) => k.width > 1)
      kaesten.forEach((k, i) => {
        const teil = { text: w.text.replace(/\u00ad/g, ''), links: k.left, anfang: i === 0, ende: i === kaesten.length - 1 }
        const z = aus[aus.length - 1]
        if (z && Math.abs(z.oben - k.top) < k.height / 2) { z.rechts = k.right; z.woerter.push(teil) } else aus.push({ oben: k.top, unten: k.bottom, links: k.left, rechts: k.right, woerter: [teil] })
      })
    }
    return aus
  }
  const maengel = (z) => {
    const st = getComputedStyle(p)
    const spalte = p.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight)
    const s = U().SCHWELLE * spalte; const n = z.length; const aus = []
    const erstes = (x) => x.woerter[0]; const letztes = (x) => x.woerter[x.woerter.length - 1]
    // Teile getrennter Wörter zählen im Stapel nicht: Der Rest beginnt keine Zeile neu
    const vorn = z.map((x) => erstes(x).anfang ? U().rein(erstes(x).text) : '')
    const hinten = z.map((x) => letztes(x).ende ? U().rein(letztes(x).text) : '')
    const getrennt = z.map((x) => !letztes(x).ende)
    z.forEach((x, i) => {
      const w = letztes(x)
      if (i + 1 < n && w.ende && U().istKlein(p, w.text) && z[i + 1].rechts < w.links) aus.push([i, i, `‹${w.text}› hängt über, MA09`])
      if (i > 0 && i < n - 2 && x.rechts - z[i - 1].rechts > s && x.rechts - z[i + 1].rechts > s) aus.push([i, i, 'Nase, MA16'])
      if (getrennt[i] && !getrennt[i - 1]) {
        let j = i
        while (getrennt[j + 1]) j++
        if (j - i + 1 > LEITER) aus.push([i, j, `${j - i + 1} Trennstriche in Folge, MA07`])
      }
      for (const [kante, wo] of [[vorn, 'Anfang'], [hinten, 'Ende']]) {
        if (!kante[i] || kante[i] === kante[i - 1]) continue
        let j = i
        while (kante[j + 1] === kante[i]) j++
        if (j - i > 1) aus.push([i, j, `‹${kante[i]}› ${j - i + 1}-mal am ${wo}, MA11`])
      }
    })
    const laengste = Math.max(...z.map((x) => x.rechts - x.links))
    const schluss = z[n - 1]
    if (n > 1 && schluss.woerter.length === 1 && schluss.woerter[0].anfang && schluss.rechts - schluss.links < laengste / 4) aus.push([n - 1, n - 1, `‹${schluss.woerter[0].text}› allein, MA03`])
    return aus.sort((a, b) => a[0] - b[0])
  }
  const messen = () => {
    if (!feld.open || !U()) return
    const eigen = feld.querySelector('input[type=radio]:checked').value === 'umbruch'
    p.toggleAttribute('data-umbruch', false)
    if (!eigen) p.setAttribute('data-umbruch', 'frei')
    U().setze(p)
    const z = zeilen(); const m = maengel(z)
    const o = marken.getBoundingClientRect()
    const betroffen = new Set(m.flatMap(([a, b]) => Array.from({ length: b - a + 1 }, (_, k) => a + k)))
    marken.replaceChildren(...[...betroffen].map((i) => {
      const k = document.createElement('span')
      k.style.cssText = `top:${z[i].oben - o.top}px;left:${z[i].links - o.left - 3}px;width:${z[i].rechts - z[i].links + 6}px;height:${z[i].unten - z[i].oben}px`
      return k
    }))
    const neu = m.length ? m.map(([a, b, t]) => `Zeile\u00a0${a + 1}${b > a ? `–${b + 1}` : ''}: ${t}`).join('; ') + '.' : 'Kein Mangel.'
    if (stand.textContent !== neu) stand.textContent = neu
    feld.dataset.maengel = m.length
  }
  let takt = 0
  const bald = () => { cancelAnimationFrame(takt); takt = requestAnimationFrame(() => { takt = requestAnimationFrame(messen) }) }
  zug.addEventListener('input', messen)
  absatz.addEventListener('change', () => {
    const wahl = absatz.selectedOptions[0]
    p.textContent = wahl.dataset.text
    if (wahl.dataset.breite) { zug.value = wahl.dataset.breite; zug.dispatchEvent(new Event('input')) }
    document.dispatchEvent(new CustomEvent('gesetzt', { detail: p }))
    messen()
  })
  for (const r of feld.querySelectorAll('input[type=radio]')) r.addEventListener('change', messen)
  feld.addEventListener('toggle', bald)
  addEventListener('resize', bald)
  document.fonts.ready.then(bald)
})()
