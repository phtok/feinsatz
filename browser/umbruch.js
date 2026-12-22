/* /feinsatz · umbruch.js — Flattersatz gerechnet statt dem Browser überlassen.

   Gegen Cliffhanger (MA09) hilft kein geschütztes Leerzeichen (LZ11): Es
   klebt Wortgruppen zu Blöcken, und der Block reisst das nächste Loch. Ob
   ein kleines Wort am Zeilenende stört, hängt an der Zeile darunter; das
   sieht nur, wer den ganzen Absatz kennt. Darum wird gerechnet.

   Verfahren aus ‹Prolog II›, zuerst im Web in phtok/Stiftung-K
   (www/umbruch.js): Der gierige Umbruch bleibt stehen; nur störende Stellen
   werden entschärft, indem einzelne Wörter über eine Zeilengrenze wandern.
   Gesucht wird die Bruchfolge mit den wenigsten Mängeln:

     Cliffhanger  kleines Wort am Zeilenende, die nächste Zeile endet
                  links davon (Wortliste wie im Satzbild, MA09)
     Nase         eine Zeile ragt deutlich über beide Nachbarinnen hinaus (MA16)
     Kerbe        eine Zeile springt deutlich hinter beide zurück
     Stapel       dasselbe Wort an drei Zeilenanfängen oder -enden
                  übereinander (MA11)
     Ausgang      Schlusszeile kürzer als ein Drittel der Spalte
     Loch         eine Zeile bricht früher als nötig (Preis: was sie
                  gegenüber dem gierigen Umbruch verschenkt)

   Gesetzt wird mit <br class="umbruch"> hinter dem Leerzeichen; wer den Text
   kopiert oder vorliest, bekommt ihn unverändert. Ohne Skript bricht der
   Browser um wie bisher. Gemessen wird am echten Satz (Range über einer
   einzeiligen Probe des Absatzes), nicht mit Canvas. Bei jeder
   Breitenänderung und beim Aufklappen von <details> wird neu gerechnet.

     <script src="umbruch.js" defer data-absaetze="main p"></script>

   Wer einen Absatz selbst ändert, rechnet ihn mit feinsatzUmbruch.setze(p) neu.
   feinsatzUmbruch.spalte(messen(p), Breite).bewerten(Enden) sagt zu jedem anderen
   Umbruch desselben Absatzes, was er kostet und welche Mängel er hat.

   Ausgenommen: Absätze mit text-wrap: balance, data-umbruch="frei",
   contenteditable, mit Blöcken oder gesetztem <br> darin. Leerzeichen in nowrap/pre und geschützte bleiben im Wort. */
(() => {
  'use strict'

  const skript = document.currentScript
  const ABSAETZE = (skript && skript.dataset.absaetze) || 'main p'
  const KLEIN = {
    de: 'der die das den dem des ein eine einen einem einer eines und oder aber denn doch sondern als wie dass ob wenn weil an am ans auf aus bei beim bis durch für gegen im in ins mit nach ohne seit über um unter vom von vor zu zum zur zwischen',
    en: 'a an the and or but nor as if that at by for from in into of on to with',
    fr: 'le la les un une des du au aux et ou mais que à avec dans de en par pour sans sous sur'
  }
  const klein = Object.fromEntries(Object.entries(KLEIN).map(([k, v]) => [k, new Set(v.split(' '))]))
  const SCHWELLE = 0.045 // Nase: Sprung über 4,5 % der Spalte
  const AUSGANG = 1 / 3 // Schlusszeile mindestens ein Drittel der Spalte
  const LOCH = 12 // Preis eines Lochs über die ganze Spalte
  const KLIPPE = 4 // Grundpreis eines Cliffhangers, dazu sein Überhang: teurer als
  // eine Zeile mehr samt kurzem Ausgang, denn das Satzbild meldet jeden (MA09)
  const ZEILE = 1.5 // Preis einer Zeile mehr
  const STAPEL = 2 // wie ein kurzer Ausgang: lieber ein Wort verschieben, als ihn stehen lassen

  const istKlein = (el, text) => {
    const sp = (el.closest('[lang]')?.getAttribute('lang') || '').toLowerCase().split('-')[0]
    const roh = text.replace(/^[^\p{L}]+/u, '')
    return !!klein[sp] && /^\p{L}+$/u.test(roh) && klein[sp].has(roh.toLowerCase())
  }

  // Das Wort ohne Satzzeichen, Gross- und Kleinschreibung gleich (wie im Satzbild, MA11)
  const rein = (t) => t.toLowerCase().replace(/\u00ad/g, '').replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}]+$/gu, '')

  /* Die Wörter eines Absatzes über Elementgrenzen hinweg, getrennt nur an
     gewöhnlichen Leerzeichen ausserhalb von nowrap und pre. Je Wort Anfang
     und Ende im DOM, je Lücke das Leerzeichen, hinter das ein <br> käme. */
  function woerter (p) {
    const liste = []
    let wort = null
    const lauf = document.createTreeWalker(p, NodeFilter.SHOW_TEXT)
    for (let t = lauf.nextNode(); t; t = lauf.nextNode()) {
      const ws = getComputedStyle(t.parentElement).whiteSpace
      const fest = /nowrap|pre/.test(ws) && !/pre-line|pre-wrap/.test(ws)
      const s = t.nodeValue
      for (let i = 0; i < s.length; i++) {
        if (!fest && /[ \t\r\n]/.test(s[i])) {
          if (wort) { wort.bisKnoten = t; wort.bis = i; wort.lueckeKnoten = t; wort.luecke = i; liste.push(wort); wort = null } else if (liste.length) {
            const l = liste[liste.length - 1]
            l.lueckeKnoten = t; l.luecke = i
          }
        } else {
          if (!wort) wort = { vonKnoten: t, von: i, text: '' }
          wort.text += s[i]
          wort.bisKnoten = t; wort.bis = i + 1
        }
      }
    }
    if (wort) liste.push({ ...wort, lueckeKnoten: null, luecke: -1 })
    return liste
  }

  function aufheben (p) {
    for (const br of p.querySelectorAll('br.umbruch')) br.remove()
    p.normalize()
  }

  /* Linke und rechte Kante jedes Worts, gemessen auf einer Zeile: eine unsichtbare
     Probe des Absatzes ohne Umbruch. So zählen Innenabstände und Wortzwischenräume,
     wie der Browser sie setzt. */
  function messen (p, w = woerter(p)) {
    const st = getComputedStyle(p)
    const probe = p.cloneNode(true)
    probe.removeAttribute('id')
    probe.setAttribute('aria-hidden', 'true')
    probe.style.cssText = 'position:absolute;visibility:hidden;white-space:nowrap;width:max-content;max-width:none;left:0;top:0'
    p.parentNode.appendChild(probe)
    const knoten = (wurzel) => {
      const aus = []
      const g = document.createTreeWalker(wurzel, NodeFilter.SHOW_TEXT)
      for (let t = g.nextNode(); t; t = g.nextNode()) aus.push(t)
      return aus
    }
    const echt = knoten(p)
    const kopie = knoten(probe)
    const dort = (t) => kopie[echt.indexOf(t)]
    const r = document.createRange()
    const links = []
    const rechts = []
    for (const x of w) {
      r.setStart(dort(x.vonKnoten), x.von); r.setEnd(dort(x.bisKnoten), x.bis)
      const k = [...r.getClientRects()].filter((q) => q.width > 0)
      links.push(k.length ? Math.min(...k.map((q) => q.left)) : NaN)
      rechts.push(k.length ? Math.max(...k.map((q) => q.right)) : NaN)
    }
    // Die erste Zeile beginnt am Rand des Absatzes, nicht erst beim Text: Innenabstand
    // und Rahmen einer Marke am Anfang zählen mit
    links[0] = Math.min(links[0], probe.getBoundingClientRect().left + parseFloat(st.paddingLeft))
    probe.remove()
    if (links.some(isNaN)) return null
    return { klein: w.map((x) => istKlein(p, x.text)), rein: w.map((x) => rein(x.text)), links, rechts }
  }

  /* Der gemessene Absatz in einer Spalte der Breite L. Zeilen stehen als Folge
     ihrer Enden: [4, 9, 12] heisst Wörter 0–3, 4–8, 9–11. null, wenn nichts
     umbricht oder ein Wort nicht in die Spalte passt. */
  function spalte (m, L) {
    const { links, rechts } = m
    const n = links.length
    const breiteW = links.map((x, k) => rechts[k] - x)
    const breite = (i, j) => rechts[j - 1] - links[i]
    if (breite(0, n) <= L || breiteW.some((b) => b > L)) return null

    const enden = []
    for (let a = 0; a < n; a++) {
      const e = []
      for (let j = a + 1; j <= n && breite(a, j) <= L; j++) e.push(j)
      enden.push(e.reverse()) // längste zuerst: gierig vorn
    }
    const s = SCHWELLE * L
    // Drei Zeilen q–a, a–b, b–c: gleiches Wort an allen Anfängen oder Enden
    const stapel = (q, a, b, c) => {
      const gleich = (x, y, z) => m.rein[x] && m.rein[x] === m.rein[y] && m.rein[x] === m.rein[z]
      return gleich(q, a, b) || gleich(a - 1, b - 1, c - 1)
    }
    // Cliffhanger: Grundpreis plus Überhang über die nächste Zeile
    const klippe = (a, b, c) => {
      if (!m.klein[b - 1] || breite(b, c) >= breite(a, b) - breiteW[b - 1]) return 0
      return KLIPPE + LOCH * (breite(a, b) - breite(b, c)) / L
    }
    const nase = (q, a, b, c) => {
      const da = breite(a, b) - breite(q, a)
      const db = breite(a, b) - breite(b, c)
      return Math.sign(da) === Math.sign(db) && Math.abs(da) > s && Math.abs(db) > s
    }
    // Loch: Die Zeile bricht früher als der gierige Umbruch. Es kostet,
    // was sie gegenüber ihm verschenkt, ein grosses überproportional:
    // lieber ein kleines Wort weiterschieben als eine halbe Zeile leeren.
    const loch = (a, b) => {
      if (b >= enden[a][0]) return 0
      const f = (breite(a, enden[a][0]) - breite(a, b)) / L
      return LOCH * f * (1 + 4 * f)
    }
    const hauch = (a, b, t) => 1e-3 * (L - breite(a, b)) / L * Math.pow(0.5, t)
    // Zeile t (a–b) ist zu, die nächste reicht bis c; q ist der Anfang der Zeile davor, sonst −1
    const schritt = (q, a, b, c, t) => {
      let kosten = ZEILE + hauch(a, b, t) + klippe(a, b, c) + loch(a, b)
      if (q >= 0 && c < n && nase(q, a, b, c)) kosten += 1
      if (q >= 0 && stapel(q, a, b, c)) kosten += STAPEL
      return kosten
    }
    const ausgang = (a) => a > 0 && breite(a, n) < AUSGANG * L ? 2 : 0

    // Kosten sind nur die Mängel, keine Glättung. Bei Gleichstand gewinnt,
    // was dem gierigen Umbruch am nächsten liegt (ein Hauch je Lücke, vorn mehr).
    const bestes = () => {
      const best = new Map()
      const key = (q, a, b) => (q + 1) * 1e8 + a * 1e4 + b
      let stufe = []
      for (const b of enden[0]) { const k = key(-1, 0, b); best.set(k, { kosten: ZEILE, p: -1, a: 0, b, von: null }); stufe.push(k) }
      let ziel = null
      let t = 0
      while (stufe.length) {
        const naechste = []
        for (const k of stufe) {
          const z = best.get(k)
          if (z.b === n) {
            const kosten = z.kosten + ausgang(z.a)
            if (!ziel || kosten < ziel.kosten) ziel = { kosten, z }
            continue
          }
          for (const c of enden[z.b]) {
            const kosten = z.kosten + schritt(z.p, z.a, z.b, c, t)
            const k2 = key(z.a, z.b, c)
            const alt = best.get(k2)
            if (!alt || kosten < alt.kosten) {
              if (!alt) naechste.push(k2)
              best.set(k2, { kosten, p: z.a, a: z.b, b: c, von: z })
            }
          }
        }
        stufe = naechste
        t++
      }
      if (!ziel) return null
      const b = []
      for (let z = ziel.z; z; z = z.von) b.unshift(z.b)
      return b
    }
    const gierig = () => {
      const b = []
      for (let a = 0; a < n; a = enden[a][0]) b.push(enden[a][0])
      return b
    }
    /* Dieselbe Rechnung für einen fremden Umbruch: Kosten und Mängel je Zeile */
    const bewerten = (b) => {
      const maengel = []
      let kosten = ZEILE
      b.forEach((ende, t) => {
        const a = t ? b[t - 1] : 0
        const q = t > 1 ? b[t - 2] : t ? 0 : -1
        if (ende === n) {
          kosten += ausgang(a)
          if (ausgang(a)) maengel.push({ zeile: t, art: 'ausgang' })
          return
        }
        const c = b[t + 1]
        kosten += schritt(q, a, ende, c, t)
        if (klippe(a, ende, c)) maengel.push({ zeile: t, art: 'klippe', wort: ende - 1 })
        if (q >= 0 && c < n && nase(q, a, ende, c)) maengel.push({ zeile: t, art: breite(a, ende) > breite(q, a) ? 'nase' : 'kerbe' })
        if (q >= 0 && stapel(q, a, ende, c)) maengel.push({ zeile: t, art: 'stapel' })
        if (loch(a, ende) > ZEILE) maengel.push({ zeile: t, art: 'loch' })
      })
      return { kosten, maengel }
    }
    return { n, breite, enden, bestes, gierig, bewerten }
  }

  function setze (p) {
    aufheben(p)
    if (p.isContentEditable || p.closest('[data-umbruch="frei"]')) return
    const st = getComputedStyle(p)
    if ((st.textWrap || '').includes('balance') || !p.offsetParent) return
    // Nur fliessender Text: keine Blöcke und kein gesetztes <br> im Absatz
    if (p.querySelector('br') || [...p.querySelectorAll('*')].some((k) => {
      const d = getComputedStyle(k).display
      return !(d.startsWith('inline') || d === 'contents' || d === 'none')
    })) return
    const w = woerter(p)
    if (w.length < 3) return
    // Eine Spur Luft für Innenabstände an Zeilenanfang und -ende (Code-Spannen)
    const L = p.clientWidth - parseFloat(st.paddingLeft) - parseFloat(st.paddingRight) - 0.3 * parseFloat(st.fontSize)
    if (L <= 0) return
    const m = messen(p, w)
    const b = m && spalte(m, L)?.bestes()
    if (!b) return
    // Von hinten, damit die Stellen in einem Textknoten gültig bleiben
    for (let i = b.length - 2; i >= 0; i--) {
      const vor = w[b[i] - 1]
      if (!vor.lueckeKnoten) continue
      const rest = vor.lueckeKnoten.splitText(vor.luecke + 1)
      const br = document.createElement('br')
      br.className = 'umbruch'
      rest.parentNode.insertBefore(br, rest)
    }
  }

  window.feinsatzUmbruch = { setze, woerter, messen, spalte, istKlein, rein, SCHWELLE }

  let absaetze = []
  let breiteVorher = 0
  let takt = 0
  const neu = () => {
    if (document.documentElement.clientWidth === breiteVorher) return
    breiteVorher = document.documentElement.clientWidth
    for (const p of absaetze) setze(p)
  }
  const start = () => {
    absaetze = [...document.querySelectorAll(ABSAETZE)]
    neu()
    // Zugeklapptes lässt sich nicht messen: gerechnet wird beim Aufklappen
    document.addEventListener('toggle', (e) => {
      if (e.target.open) for (const p of absaetze) if (e.target.contains(p)) setze(p)
    }, true)
    addEventListener('resize', () => { cancelAnimationFrame(takt); takt = requestAnimationFrame(neu) })
  }
  const bereit = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()
  const geladen = new Promise((r) => (document.readyState === 'loading' ? addEventListener('DOMContentLoaded', r) : r()))
  Promise.all([bereit, geladen]).then(start)
})()
