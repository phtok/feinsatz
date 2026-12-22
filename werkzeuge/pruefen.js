/* /feinsatz · pruefen.js — Oberfläche zu ‹Prüfen›.
   Der Text im Feld bleibt, wie er ist. Sichere Korrekturen sind übernommen,
   bis jemand sie lässt; Vorschläge bleiben offen, bis jemand entscheidet.
   Positionen zählen Codepunkte, darum läuft hier alles über [...text]. */
(() => {
  'use strict'
  const $ = (id) => document.getElementById(id)
  const D = JSON.parse($('pruefen-daten').textContent)
  const feld = $('text'); const sprache = $('sprache'); const lage = $('lage')
  const ergebnis = $('ergebnis'); const vorschau = $('vorschau'); const liste = $('eingriffe')
  const bilanz = $('bilanz'); const kopieren = $('kopieren'); const kopiert = $('kopiert'); const haus = $('mit-hausstil')

  // Vorgabe ist Deutsch; der Browser entscheidet nur, welches
  const wunsch = (navigator.languages || []).filter((s) => /^de\b/.test(s)).map((s) => [...sprache.options].find((o) => o.value === s) || [...sprache.options].find((o) => o.value === 'de')).find(Boolean)
  if (wunsch) sprache.value = wunsch.value

  let worker = null; let geladen = false; let nr = 0; let uhr = 0
  let zeichen = []; let eingriffe = []; let geprueft = null
  const entschieden = new Map() // Entscheide überleben ein erneutes Prüfen

  const el = (name, eigen = {}, ...kinder) => {
    const k = document.createElement(name)
    for (const [a, w] of Object.entries(eigen)) if (w != null) k.setAttribute(a, w)
    k.append(...kinder)
    return k
  }
  const hex = (c) => 'U+' + c.codePointAt(0).toString(16).toUpperCase().padStart(4, '0')
  // Unsichtbares als Marke in echter Breite, mit Namen für Vorleser
  const gesetzt = (zz, laut) => {
    const aus = []
    for (const c of zz) {
      const m = D.marken[c]
      if (!m) { aus.push(c); continue }
      aus.push(el('span', { class: 'z z-' + m, title: `${D.namen[c]} ${hex(c)}` }, c))
      if (laut) aus.push(el('span', { class: 'nur-laut' }, D.namen[c]))
    }
    return aus
  }

  const schluessel = (e) => {
    const [a, b] = e.teile[0]
    return [e.regeln[0], zeichen.slice(Math.max(0, a - 12), a).join(''), zeichen.slice(a, b + 6).join('')].join('\u0000')
  }
  const stoert = (x, y) => x.teile.some(([a, b]) => y.teile.some(([c, d]) => (a < d && c < b) || (a === c && (a === b || c === d))))
  const gewaehlt = () => eingriffe.filter((e) => e.wahl === true)

  /* Die gewählten Teile in Reihenfolge; offene Vorschläge und Meldungen als Stelle dazu */
  const stuecke = () => {
    const teile = []
    for (const e of eingriffe) {
      if (e.wahl === false && e.art !== 'M') continue
      for (const [a, b, neu] of e.teile) teile.push({ a, b, neu: e.wahl ? neu : null, e })
    }
    // Was gesetzt wird, geht vor: ein offener Vorschlag darüber steht nur in der Liste
    const fest = teile.filter((t) => t.neu != null)
    return teile.filter((t) => t.neu != null || !fest.some((f) => (f.a < t.b && t.a < f.b)))
      .sort((x, y) => x.a - y.a || x.b - y.b)
  }
  const fassung = () => {
    let aus = ''; let i = 0
    for (const { a, b, neu } of stuecke()) {
      if (neu == null) continue
      aus += zeichen.slice(i, a).join('') + neu
      i = b
    }
    return aus + zeichen.slice(i).join('')
  }

  const zahl = (n, eins, viele) => `${n}\u00a0${n === 1 ? eins : viele}`
  const zeigeBilanz = () => {
    const da = eingriffe.filter((e) => e.art !== 'M')
    const ja = gewaehlt().length; const offen = da.filter((e) => e.wahl == null).length
    const meldungen = eingriffe.length - da.length
    bilanz.textContent = !eingriffe.length ? 'Nichts zu korrigieren.'
      : [zahl(ja, 'Korrektur übernommen', 'Korrekturen übernommen'), offen && zahl(offen, 'Vorschlag offen', 'Vorschläge offen'),
          meldungen && zahl(meldungen, 'Meldung', 'Meldungen')].filter(Boolean).join(', ') + '.'
  }

  const zeigeVorschau = () => {
    vorschau.replaceChildren()
    let i = 0
    for (const { a, b, neu, e } of stuecke()) {
      if (a < i) continue
      vorschau.append(zeichen.slice(i, a).join(''))
      // Ein verändertes Leerzeichen allein wäre keine Fläche: ohne Umbruch, mit Marke
      const inhalt = neu == null ? zeichen.slice(a, b) : [...neu]
      const art = neu != null ? 'neu' : e.art === 'M' ? 'meldung' : 'offen'
      const marke = el('a', { class: 'stelle ' + art, href: '#' + e.regeln[0], title: `${e.regeln.join(', ')}: ${e.meldung}` })
      // vor dem Inhalt: dahinter dürfte die Zeile vor dem Leerzeichen brechen
      marke.append(el('span', { class: 'nur-laut' }, `(${{ neu: 'korrigiert', offen: 'offen', meldung: 'Meldung' }[art]}, ${e.regeln[0]}) `))
      if (inhalt.length) marke.append(...gesetzt(inhalt, false))
      else marke.append(el('span', { class: 'fehlt' }))
      vorschau.append(marke)
      i = b
    }
    vorschau.append(zeichen.slice(i).join(''))
  }

  /* Vorher und nachher mit etwas Umfeld, bis zur Wortgrenze */
  const ausschnitt = (e, neu) => {
    const von = e.teile[0][0]; const bis = e.teile[e.teile.length - 1][1]
    let a = Math.max(0, von - 9); let b = Math.min(zeichen.length, bis + 9)
    while (a > 0 && a > von - 20 && /\S/.test(zeichen[a - 1])) a--
    while (b < zeichen.length && b < bis + 20 && /\S/.test(zeichen[b])) b++
    for (let i = von - 1; i >= a; i--) if (zeichen[i] === '\n') { a = i + 1; break }
    for (let i = bis; i < b; i++) if (zeichen[i] === '\n') { b = i; break }
    const k = el(neu ? 'ins' : 'del', { lang: e.sprache })
    k.append(el('span', { class: 'nur-laut' }, neu ? ' nachher: ' : 'vorher: '), a > 0 ? '…' : '')
    let i = a
    for (const [x, y, ersatz] of e.teile) {
      k.append(zeichen.slice(i, x).join(''))
      const inhalt = neu ? [...ersatz] : zeichen.slice(x, y)
      k.append(el('mark', {}, ...(inhalt.length ? gesetzt(inhalt, true) : [el('span', { class: 'fehlt' })])))
      i = y
    }
    k.append(zeichen.slice(i, b).join(''), b < zeichen.length ? '…' : '')
    return k
  }

  const zeigeListe = () => {
    liste.replaceChildren(...eingriffe.map((e, k) => {
      const li = el('li', { class: 'eingriff', 'data-art': e.art })
      const zeile = el('p', { class: 'gegenueber' }, ausschnitt(e, false))
      if (e.art !== 'M') zeile.append(el('span', { class: 'pfeil', 'aria-hidden': 'true' }, ' → '), ausschnitt(e, true))
      const regeln = el('span', { class: 'warum' })
      for (const r of e.regeln) regeln.append(el('a', { class: 'id', href: '#' + r }, r), ' ')
      regeln.append(document.querySelector(`#${e.regeln[0]} .titel`)?.textContent || e.meldung)
      li.append(zeile, regeln)
      if (e.art === 'M') li.append(el('span', { class: 'wahl nur-meldung' }, 'nur Meldung'))
      else {
        const knopf = (name, wert) => {
          const b = el('button', { type: 'button', 'aria-pressed': String(e.wahl === wert), 'aria-label': `${name}: ${e.regeln[0]}, Stelle ${k + 1}` }, name)
          b.addEventListener('click', () => entscheide(e, e.wahl === wert && e.art === 'H' ? null : wert))
          e.knoepfe.set(wert, b)
          return b
        }
        e.knoepfe = new Map()
        li.append(el('span', { class: 'wahl', role: 'group', 'aria-label': 'Entscheid' }, knopf('Übernehmen', true), knopf('Lassen', false)))
      }
      return li
    }))
  }

  const entscheide = (e, wert) => {
    e.wahl = wert
    entschieden.set(schluessel(e), wert)
    // Zwei Eingriffe an derselben Stelle schliessen sich aus
    if (wert) for (const x of eingriffe) if (x !== e && x.wahl && stoert(x, e)) { x.wahl = false; entschieden.set(schluessel(x), false) }
    for (const x of eingriffe) x.knoepfe?.forEach((b, w) => b.setAttribute('aria-pressed', String(x.wahl === w)))
    kopiert.textContent = ''
    zeigeVorschau(); zeigeBilanz()
  }

  const profil = () => haus.checked ? JSON.stringify(window.feinsatzHausstil.profil()) : ''

  const zeige = (text, sp, pr, d) => {
    zeichen = [...text]
    eingriffe = d.eingriffe.map((e) => ({ ...e }))
    for (const e of eingriffe) {
      const s = schluessel(e)
      e.wahl = e.art === 'M' ? false : entschieden.has(s) ? entschieden.get(s) : e.art === 'A' ? true : null
    }
    geprueft = { text, sp, pr }
    vorschau.lang = sp
    kopiert.textContent = ''
    ergebnis.hidden = false
    ergebnis.classList.remove('veraltet')
    zeigeListe(); zeigeVorschau(); zeigeBilanz()
    lage.textContent = ''
  }

  const starten = () => {
    if (worker) return
    lage.textContent = 'Lädt den Prüfer, einmalig …'
    worker = new Worker('pruefer.js?v=' + D.version, { type: 'module' })
    const kaputt = (grund) => {
      worker?.terminate(); worker = null; geladen = false
      lage.textContent = `Der Prüfer lädt nicht (${grund}). Nochmals ‹Prüfen›, oder in der Kommandozeile: feinsatz check.`
    }
    worker.onerror = (e) => kaputt(e.message || 'Verbindung')
    worker.onmessage = ({ data }) => {
      if (data.bereit) { geladen = true; return }
      if (data.nr == null) return kaputt(data.fehler)
      if (data.nr !== nr) return // inzwischen neu gefragt
      if (data.fehler) lage.textContent = `Prüfung abgebrochen: ${data.fehler}`
      else zeige(offenerText.text, offenerText.sp, offenerText.pr, data.ergebnis)
    }
  }
  let offenerText = null

  const pruefen = () => {
    const text = feld.value; const sp = sprache.value; const pr = profil()
    clearTimeout(uhr)
    if (!text.trim()) { nr++; ergebnis.hidden = true; lage.textContent = 'Zuerst einen Text einfügen.'; return }
    if (!pr && text === D.beispiel.text && D.beispiel[sp]) { nr++; return zeige(text, sp, pr, D.beispiel[sp]) }
    starten()
    if (geladen) lage.textContent = 'Prüft …'
    offenerText = { text, sp, pr }
    worker.postMessage({ nr: ++nr, text, sprache: sp, profil: pr })
  }
  // Ist der Prüfer da, prüft jede Änderung mit; vorher nur auf Knopfdruck
  const geaendert = () => {
    if (geprueft && (feld.value !== geprueft.text || sprache.value !== geprueft.sp || profil() !== geprueft.pr)) ergebnis.classList.add('veraltet')
    clearTimeout(uhr)
    if (geladen) uhr = setTimeout(pruefen, 400)
    else if (!ergebnis.hidden) lage.textContent = 'Text geändert: nochmals ‹Prüfen›.'
  }

  $('pruefen-knopf').addEventListener('click', pruefen)
  $('beispiel-knopf').addEventListener('click', () => {
    feld.value = D.beispiel.text
    if (!D.beispiel[sprache.value]) sprache.value = 'de-CH'
    pruefen()
  })
  feld.addEventListener('input', geaendert)
  sprache.addEventListener('change', () => { if (feld.value.trim() && (geladen || !ergebnis.hidden)) pruefen() })
  haus.addEventListener('change', () => {
    if (haus.checked) sprache.value = window.feinsatzHausstil.sprache()
    if (feld.value.trim() && (geladen || !ergebnis.hidden)) pruefen()
  })
  document.addEventListener('hausstil', () => { if (haus.checked) geaendert() })
  kopieren.addEventListener('click', async () => {
    if (ergebnis.classList.contains('veraltet')) { kopiert.textContent = 'Text geändert: zuerst prüfen.'; return }
    try {
      await navigator.clipboard.writeText(fassung())
      const offen = eingriffe.filter((e) => e.wahl == null).length
      kopiert.textContent = 'Kopiert' + (offen ? `; ${zahl(offen, 'Stelle', 'Stellen')} unverändert, weil offen.` : '.')
    } catch { kopiert.textContent = 'Der Browser sperrt das Kopieren.' }
  })
  $('pruefen').classList.add('mit-skript')
})()
