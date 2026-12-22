/* /feinsatz · zeilenfall.js — ‹Umbruch im Vergleich›: derselbe Absatz, einmal
   vom Browser gebrochen, einmal von umbruch.js. Gemessen werden die Zeilen,
   wie sie stehen; markiert wird, was das Satzbild meldet (MA09, MA16, MA03). */
(() => {
  'use strict'
  const feld = document.getElementById('zeilenfall')
  const U = () => window.feinsatzUmbruch
  const p = feld.querySelector('.satz'); const marken = feld.querySelector('.marken'); const stand = feld.querySelector('.stand')
  const zug = feld.querySelector('input[type=range]')

  const zeilen = () => {
    const aus = []; const r = document.createRange()
    for (const w of U().woerter(p)) {
      r.setStart(w.vonKnoten, w.von); r.setEnd(w.bisKnoten, w.bis)
      const k = r.getBoundingClientRect()
      const z = aus[aus.length - 1]
      if (z && Math.abs(z.oben - k.top) < k.height / 2) Object.assign(z, { rechts: k.right, letztes: w.text, letztesLinks: k.left, zahl: z.zahl + 1 })
      else aus.push({ zahl: 1, oben: k.top, unten: k.bottom, links: k.left, rechts: k.right, letztes: w.text, letztesLinks: k.left })
    }
    return aus
  }
  const maengel = (z) => {
    const st = getComputedStyle(p)
    const spalte = p.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight)
    const s = U().SCHWELLE * spalte; const n = z.length; const aus = []
    z.forEach((x, i) => {
      if (i + 1 < n && U().istKlein(p, x.letztes) && z[i + 1].rechts < x.letztesLinks) aus.push([i, `‹${x.letztes}› hängt über, MA09`])
      if (i > 0 && i < n - 2 && x.rechts - z[i - 1].rechts > s && x.rechts - z[i + 1].rechts > s) aus.push([i, 'Nase, MA16'])
    })
    const laengste = Math.max(...z.map((x) => x.rechts - x.links))
    if (n > 1 && z[n - 1].zahl === 1 && z[n - 1].rechts - z[n - 1].links < laengste / 4) aus.push([n - 1, `‹${z[n - 1].letztes}› allein, MA03`])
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
    marken.replaceChildren(...[...new Set(m.map(([i]) => i))].map((i) => {
      const k = document.createElement('span')
      k.style.cssText = `top:${z[i].oben - o.top}px;left:${z[i].links - o.left - 3}px;width:${z[i].rechts - z[i].links + 6}px;height:${z[i].unten - z[i].oben}px`
      return k
    }))
    const neu = m.length ? m.map(([i, t]) => `Zeile\u00a0${i + 1}: ${t}`).join('; ') + '.' : 'Kein Mangel.'
    if (stand.textContent !== neu) stand.textContent = neu
    feld.dataset.maengel = m.length
  }
  let takt = 0
  const bald = () => { cancelAnimationFrame(takt); takt = requestAnimationFrame(() => { takt = requestAnimationFrame(messen) }) }
  zug.addEventListener('input', messen)
  for (const r of feld.querySelectorAll('input[type=radio]')) r.addEventListener('change', messen)
  feld.addEventListener('toggle', bald)
  addEventListener('resize', bald)
  document.fonts.ready.then(bald)
})()
