/* /feinsatz · versuche.js — die Experimente im Lexikon.
   Fassungen und Urteile kommen fertig aus der Regeldatei und vom Kern
   (versuche.py); hier wird nur umgeschaltet, gezogen und gemessen, was der
   Browser setzt. Dazu der Sichtmodus für unsichtbare Zeichen. */
(() => {
  'use strict'
  const $ = (id) => document.getElementById(id)
  const D = JSON.parse($('versuche-daten').textContent)
  const P = JSON.parse($('pruefen-daten').textContent)
  const NB = '\u00a0'; const NN = '\u202f'
  const wahl = (name) => document.querySelector(`input[name="${name}"]:checked`).value
  const komma = (x, n) => x.toFixed(n).replace('.', ',')
  const LAGE = { fund: '', gut: 'gut', offen: 'offen-lage' }

  /* Sichtmodus: jedes unsichtbare Zeichen im Lexikon bekommt eine Marke */
  const knopf = $('sicht'); const legende = $('legende'); const wurzel = document.documentElement
  const MARKEN = { ...P.marken, '\u00ad': 'sy' }
  const sichtbar = () => knopf.getAttribute('aria-pressed') === 'true'
  const markieren = (ort) => {
    const lauf = document.createTreeWalker(ort, NodeFilter.SHOW_TEXT)
    const knoten = []
    for (let t = lauf.nextNode(); t; t = lauf.nextNode()) {
      if (!t.parentElement.closest('.z, script, style, select, textarea, .nur-laut')) knoten.push(t)
    }
    for (const t of knoten) {
      // Einrückung im Quelltext ist kein Zeichen im Satz
      if (!t.nodeValue.trim() && (/\n/.test(t.nodeValue) || /flex|grid/.test(getComputedStyle(t.parentElement).display))) continue
      const teile = t.nodeValue.split(/([ \u00a0\u202f\u2009\u200a\u2060\u200c\u200b\u00ad])/)
      if (teile.length < 2) continue
      t.replaceWith(...teile.filter(Boolean).map((c) => {
        if (!MARKEN[c]) return c
        const s = document.createElement('span')
        s.className = 'z z-' + MARKEN[c]
        s.dataset.sicht = ''
        s.textContent = c
        return s
      }))
    }
  }
  const nachziehen = (ort) => { if (sichtbar()) markieren(ort) }
  const umschalten = () => {
    const an = !sichtbar()
    knopf.setAttribute('aria-pressed', String(an))
    wurzel.classList.toggle('sicht', an)
    legende.hidden = !an
    const lexikon = $('regeln')
    if (an) return markieren(lexikon)
    for (const s of lexikon.querySelectorAll('[data-sicht]')) s.replaceWith(...s.childNodes)
    lexikon.normalize()
  }
  legende.append(...[[' ', 'gewöhnlich'], [NB, 'geschützt'], [NN, 'schmal geschützt'], ['\u200c', 'ohne Breite']].map(([c, n]) => {
    const li = document.createElement('li'); const z = document.createElement('span')
    z.className = 'z z-' + MARKEN[c]; z.textContent = c
    li.append(z, n)
    return li
  }))
  knopf.addEventListener('click', umschalten)
  document.addEventListener('gesetzt', (e) => nachziehen(e.detail))
  knopf.hidden = false

  /* Ein Versuch: seine Regler und Schalter rufen `zeigen` auf */
  const versuche = {}
  const versuch = (name, zeigen) => {
    const ort = $('versuch-' + name)
    ort.hidden = false
    ort.addEventListener('input', (e) => zeigen(e.target))
    versuche[name] = { ort, zeigen }
    return ort
  }
  const setzen = (el, html) => { if (el.dataset.stand !== html) { el.dataset.stand = html; el.innerHTML = html } }
  const urteil = (x) => x.lage === 'fund' ? x.text : `<span class="${LAGE[x.lage]}">${x.text}</span>`
  const satz = (ort, html) => { const p = ort.querySelector('.satz'); p.innerHTML = html; nachziehen(p); return p }

  const leer = versuch('leerzeichen', () => {
    const b = D.leer.find((x) => x.regel === $('leer-beispiel').value)
    const f = b.je[wahl('leer')]
    const breite = $('leer-breite')
    leer.style.setProperty('--breite', breite.value + 'rem')
    const p = satz(leer, f.html)
    const px = Math.round(p.getBoundingClientRect().width)
    leer.querySelector('output').textContent = `${px}${NN}px`
    breite.setAttribute('aria-valuetext', `${px} Pixel`)
    // Am Zeilenende hat ein gewöhnliches Leerzeichen keine Breite: das breiteste zählt
    const z = Math.max(...[...p.querySelectorAll('.stelle-hier .z')].map((s) => s.getBoundingClientRect().width))
    const geviert = z / parseFloat(getComputedStyle(p).fontSize)
    setzen(leer.querySelector('.stand'), urteil(f) + `<span>${window.feinsatzGerissen(p).replace(/›$/, '›.')}${z ? ` Breite ${komma(geviert, 2)}${NB}Geviert.` : ''}</span>`)
  })

  const strich = versuch('striche', () => {
    const b = D.strich.find((x) => x.regel === $('strich-beispiel').value)
    const f = b.je[`${wahl('strich')}-${wahl('abstand')}`]
    satz(strich, f.html)
    setzen(strich.querySelector('.stand'), urteil(f))
  })

  const anf = versuch('anfuehrung', () => {
    const x = D.anfuehrung[wahl('anfuehrung')]
    satz(anf, x.html)
    $('az-aussen').innerHTML = x.zeichen.slice(0, 2).join('<br>')
    $('az-innen').innerHTML = x.zeichen.slice(2).join('<br>')
  })

  const lauf = versuch('laufweite', () => {
    const w = +$('laufweite').value; const [von, bis] = D.sperren.von_bis; const ab = $('nachlauf').checked
    lauf.querySelector('output').textContent = `${String(w).replace('-', '−')}${NN}%`
    $('laufweite').setAttribute('aria-valuetext', `${w} Prozent`)
    for (const p of lauf.querySelectorAll('.sperrprobe p')) {
      if (!p.firstChild) { const s = document.createElement('span'); s.textContent = D.sperren.zeile; p.append(s) }
      p.firstChild.style.letterSpacing = w / 100 + 'em'
      p.firstChild.style.marginRight = ab ? -w / 100 + 'em' : ''
    }
    const v = w < von ? 'zu eng' : w > bis ? 'zu weit' : 'gut'
    const zeile = (regel, gut, t) => `<span class="${gut ? 'gut' : 'fund'}"><a class="id" href="#${regel}">${regel}</a> ${t}</span>`
    setzen(lauf.querySelector('.stand'),
      zeile('LW01', v === 'gut', `Versalien ${v}: empfohlen sind ${von}–${bis}${NN}%.`) +
      zeile('LW02', w === 0, w === 0 ? 'Gemeine ungesperrt.' : `Gemeine ${w > 0 ? 'gesperrt' : 'verengt'}: richtig sind 0${NN}%.`) +
      zeile('LW03', ab || w === 0, ab || w === 0 ? 'Die Zeile steht in der Mitte.' : `Die Zeile steht um ${komma(Math.abs(w) / 200, 3)}${NB}Geviert neben der Mitte.`))
  })

  const lig = versuch('ligatur', (ziel) => {
    const x = D.ligatur[+$('ligatur-wort').value]
    const fuge = lig.querySelector('input[value="fuge"]')
    fuge.disabled = !x.je.fuge
    if (fuge.disabled && fuge.checked) lig.querySelector('input[value="an"]').checked = true
    const w = wahl('ligatur')
    const f = w === 'fuge' ? x.je.fuge : x.je.an
    const p = satz(lig, f.html)
    p.style.fontVariantLigatures = w === 'aus' ? 'no-common-ligatures' : ''
    p.style.letterSpacing = w === 'sperr' ? '.08em' : ''
    const mehr = w === 'aus' ? '<span>Ausgeschaltet verschwindet jede Ligatur, auch die richtige im Wortstamm.</span>'
      : w === 'sperr' ? '<span class="gut"><a class="id" href="#LI03">LI03</a> Gesperrt löst der Browser die Ligatur auf.</span>' : urteil(f)
    setzen(lig.querySelector('.stand'), mehr)
  })

  /* Das Viereck: Zeichen je Zeile geschätzt wie im Satzbild (MA01), die breiteste
     Zeile durch die mittlere Zeichenbreite */
  const V = { spalte: $('viereck-spalte'), grad: $('viereck-grad'), durchschuss: $('viereck-durchschuss'), rand: $('viereck-rand') }
  const M = D.masse
  const grenze = (r, w) => { r.value = Math.min(+r.max, Math.max(+r.min, w)) }
  let em = 0.47 // mittlere Zeichenbreite in Geviert, gemessen beim ersten Setzen
  const LESBAR = 14 // darunter zieht die Kopplung den Grad nicht: lieber eine kürzere Zeile
  const mitziehen = (ziel) => {
    const ideal = M.ideal
    const dazu = (zeichen) => 145 + (zeichen - ideal) * 0.8 // längere Zeile, mehr Durchschuss
    if (ziel === V.grad) grenze(V.spalte, ideal * em * V.grad.value + 2 * V.rand.value)
    if (ziel === V.spalte) grenze(V.rand, Math.max(M.rand, V.spalte.value * 0.05))
    if (ziel === V.rand && +V.rand.value < M.rand) V.rand.value = M.rand
    const textbreite = () => V.spalte.value - 2 * V.rand.value
    if (ziel === V.durchschuss) grenze(V.grad, Math.max(LESBAR, textbreite() / em / (ideal + (V.durchschuss.value - 145) / 0.8)))
    if (ziel === V.spalte || ziel === V.rand) grenze(V.grad, Math.max(LESBAR, textbreite() / em / ideal))
    if (ziel !== V.durchschuss) grenze(V.durchschuss, dazu(textbreite() / em / V.grad.value))
  }
  const viereck = versuch('viereck', (ziel) => {
    const bogen = viereck.querySelector('.bogen'); const p = bogen.querySelector('.satz')
    const platz = viereck.clientWidth - 2 * parseFloat(getComputedStyle(viereck).paddingLeft)
    // Ganze Schritte, sonst bliebe der Knopf kurz vor dem Ende stehen
    const max = +V.spalte.min + Math.floor((platz - V.spalte.min) / V.spalte.step) * V.spalte.step
    if (platz > 0 && +V.spalte.max !== max) V.spalte.max = max
    if ($('viereck-gekoppelt').checked) mitziehen(Object.values(V).includes(ziel) ? ziel : V.spalte)
    const setze = () => {
      bogen.style.setProperty('--bogen', V.spalte.value + 'px')
      p.style.cssText = `font-size:${V.grad.value}px;line-height:${V.durchschuss.value / 100};padding:16px ${V.rand.value}px`
    }
    setze()
    const r = document.createRange(); r.selectNodeContents(p)
    const zeilen = new Map()
    for (const k of r.getClientRects()) if (k.width > 1) { const z = Math.round(k.top); zeilen.set(z, (zeilen.get(z) || 0) + k.width) }
    const breiten = [...zeilen.values()]
    const mittel = breiten.reduce((a, b) => a + b, 0) / p.textContent.length
    if (!breiten.length) return
    em = mittel / V.grad.value
    const zeichen = Math.round(Math.max(...breiten) / mittel)
    for (const [k, einheit, laut] of [['spalte', 'px', 'Pixel'], ['grad', 'px', 'Pixel'], ['durchschuss', '%', 'Prozent'], ['rand', 'px', 'Pixel']]) {
      const w = V[k].value.replace('.', ',')
      V[k].parentElement.querySelector('output').textContent = w + NN + einheit
      V[k].setAttribute('aria-valuetext', `${w} ${laut}`)
    }
    const [eng, weit] = M.angenehm; const [unten, oben] = M.durchschuss
    const zeile = (regel, art, t) => `<li><span class="${art}"><a class="id" href="#${regel}">${regel}</a> ${t}</span></li>`
    const d = +V.durchschuss.value; const rand = +V.rand.value
    setzen(viereck.querySelector('.befund'),
      zeile('MA01', zeichen > M.max ? 'fund' : zeichen < eng ? 'offen-lage' : 'gut',
        `Rund ${zeichen}${NB}Zeichen` + (zeichen > M.max ? `: zu lang, höchstens ${M.max}.` : zeichen < eng ? `: kurz, angenehm sind ${eng} bis ${weit}.` : ': angenehm.')) +
      zeile('MA05', d < unten || d > oben ? 'fund' : 'gut', `Durchschuss ${d}${NN}%` + (d < unten ? `: zu eng, mindestens ${unten}${NN}%.` : d > oben ? `: zu weit, höchstens ${oben}${NN}%.` : ': im Rahmen.')) +
      zeile('MA04', rand < M.rand ? 'fund' : 'gut', `Rand ${rand}${NN}px` + (rand < M.rand ? `: zu knapp, mindestens ${M.rand}${NN}px.` : ': genug.')))
  })

  wurzel.classList.add('mit-versuchen')
  const alle = () => { for (const v of Object.values(versuche)) v.zeigen(null) }
  alle()
  document.fonts.ready.then(alle)
  addEventListener('resize', () => { versuche.leerzeichen.zeigen(null); versuche.viereck.zeigen(null) })

  /* ‹Ausprobieren› an einer Regel: der Versuch beginnt mit ihrem Beispiel */
  document.addEventListener('click', (e) => {
    const a = e.target.closest('.ausprobieren a')
    if (!a) return
    const ziel = $(a.hash.slice(1)); const feld = ziel.querySelector('select')
    if (ziel.tagName === 'DETAILS') ziel.open = true
    if (feld && a.dataset.wahl != null) {
      feld.value = a.dataset.wahl
      feld.dispatchEvent(new Event('input', { bubbles: true }))
      feld.dispatchEvent(new Event('change', { bubbles: true }))
    }
    // Tastatur und Vorleser landen im Versuch, nicht am Link
    ziel.tabIndex = -1
    if (ziel.tagName === 'DETAILS') ziel.querySelector('summary').focus({ preventScroll: true })
    else ziel.focus({ preventScroll: true })
  })
})()
