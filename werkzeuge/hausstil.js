/* /feinsatz · hausstil.js — Oberfläche zu ‹Hausstil›.
   Fragen, Fassungen und Wirkung hat der Kern beim Bau gerechnet
   (feinsatz/hausstil.py). Hier wird nur gewählt und zusammengesetzt, in
   derselben Reihenfolge wie `feinsatz profil`: dieselbe Datei, Byte für Byte. */
(() => {
  'use strict'
  const $ = (id) => document.getElementById(id)
  const D = JSON.parse($('hausstil-daten').textContent)
  const sprache = $('haus-sprache'); const titel = $('haus-titel'); const meldung = $('haus-meldung')
  const wahl = {} // Frage → Wahl; was fehlt, gilt als Standard

  const el = (name, eigen = {}, ...kinder) => {
    const k = document.createElement(name)
    for (const [a, w] of Object.entries(eigen)) if (w != null) k.setAttribute(a, w)
    k.append(...kinder)
    return k
  }
  const gesetzt = (html, eigen) => { const k = el('dd', { ...eigen, 'data-feinsatz': 'aus' }); k.innerHTML = html; return k }
  const standard = (f) => f.standard[sprache.value]
  const aktuell = (f) => wahl[f.id] || standard(f)

  const kennung = (s) => {
    s = s.toLowerCase()
    for (const [a, b] of [['ä', 'ae'], ['ö', 'oe'], ['ü', 'ue'], ['ß', 'ss'], ['æ', 'ae']]) s = s.replaceAll(a, b)
    s = s.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
    return s.replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '') || 'hausstil'
  }
  const name = () => titel.value.trim() || 'Hausstil'
  const profil = () => {
    const d = { $schema: D.schema, id: kennung(name()), titel: name(), version: '1.0.0', regeln: D.regeln }
    for (const f of D.fragen) {
      if (aktuell(f) === standard(f)) continue
      for (const [k, v] of Object.entries(f.wahl.find((w) => w.id === aktuell(f)).profil)) {
        if (k === 'sprache') {
          d.sprachen ||= {}
          const { grund, ...da } = d.sprachen[sprache.value] || {}
          d.sprachen[sprache.value] = { ...da, ...v, grund: [grund, v.grund].filter(Boolean).join(' ') }
        } else if (Array.isArray(v)) d[k] = [...(d[k] || []), ...v]
        else d[k] = v
      }
    }
    return d
  }
  const datei = () => [...JSON.stringify(profil(), null, 2)].map((c) => D.unsichtbar.includes(c) ? '\\u' + c.codePointAt(0).toString(16).padStart(4, '0') : c).join('') + '\n'
  const befehl = () => {
    const teile = ['feinsatz profil', '--sprache ' + sprache.value]
    if (titel.value.trim()) teile.push(`--titel '${name().replaceAll("'", "'\\''")}'`)
    for (const f of D.fragen) if (aktuell(f) !== standard(f)) teile.push(`--antwort ${f.id}=${aktuell(f)}`)
    return teile.length > 3 ? teile.join(' \\\n  ') : teile.join(' ')
  }

  const felder = new Map()
  const zeigeFrage = (f) => {
    const { paar, grund, folgen } = felder.get(f.id)
    const w = f.wahl.find((x) => x.id === aktuell(f))
    const x = D.wirkung[D.wie[sprache.value]][f.id][w.id]
    const zeile = (art, html, lage) => {
      const dd = gesetzt(html, { lang: sprache.value })
      if (lage) dd.append(el('span', { class: 'folge-lage' }, lage))
      return el('div', { class: art }, el('dt', {}, art), dd)
    }
    paar.replaceChildren(...(x.bisher ? [zeile('bisher', x.bisher, x.lage?.bisher)] : []), zeile(x.bisher ? 'neu' : 'gesetzt', x.neu, x.lage?.neu))
    grund.textContent = w.grund
    window.feinsatzUmbruch?.setze(grund)
    folgen.hidden = !x.beispiele.length
    folgen.open = false
    const n = x.beispiele.length
    folgen.replaceChildren(el('summary', {}, n === 1 ? 'Ein Beispiel der Regeln ändert sich' : `${n} Beispiele der Regeln ändern sich`),
      el('ul', {}, ...x.beispiele.map(([r, alt, neu, folge]) => {
        const li = el('li', { 'data-feinsatz': 'aus' }, el('a', { class: 'id', href: '#' + r }, r), ' ')
        const s = el('span', { lang: sprache.value }); s.innerHTML = alt; li.append(s)
        if (neu != null) { const t = el('span', { lang: sprache.value }); t.innerHTML = neu; li.append(el('span', { class: 'pfeil' }, ' → '), t) }
        if (folge) li.append(el('span', { class: 'folge-lage' }, folge))
        return li
      })))
  }
  const zeigeDatei = () => {
    $('haus-datei').textContent = datei()
    $('haus-befehl').textContent = befehl()
    meldung.textContent = ''
    document.dispatchEvent(new Event('hausstil'))
  }
  const zeige = () => {
    for (const f of D.fragen) {
      for (const r of document.getElementsByName('haus-' + f.id)) r.checked = r.value === aktuell(f)
      zeigeFrage(f)
    }
    zeigeDatei()
  }

  $('haus-fragen').append(...D.fragen.map((f) => {
    const paar = el('dl', { class: 'paar' }); const grund = el('p', { class: 'haus-grund' }); const folgen = el('details', { class: 'folgen' })
    felder.set(f.id, { paar, grund, folgen })
    const schalter = el('div', { class: 'schalter' }, ...f.wahl.map((w) => {
      const r = el('input', { type: 'radio', name: 'haus-' + f.id, value: w.id })
      r.addEventListener('change', () => { wahl[f.id] = w.id; zeigeFrage(f); zeigeDatei() })
      return el('label', {}, r, w.titel)
    }))
    return el('fieldset', { class: 'haus-frage' }, el('legend', {}, f.titel), schalter,
      el('div', { class: 'haus-wirkung', 'aria-live': 'polite' }, paar, grund), folgen)
  }))
  sprache.addEventListener('change', zeige)
  titel.addEventListener('input', zeigeDatei)
  $('haus-laden').addEventListener('click', () => {
    const url = URL.createObjectURL(new Blob([datei()], { type: 'application/json' }))
    const a = el('a', { href: url, download: D.datei })
    a.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    meldung.textContent = 'Gespeichert.'
  })
  $('haus-kopieren').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(datei()); meldung.textContent = 'Kopiert.' } catch { meldung.textContent = 'Der Browser sperrt das Kopieren.' }
  })
  const wunsch = (navigator.languages || []).map((s) => D.wie[s] ? s : /^de\b/.test(s) ? 'de' : null).find(Boolean)
  if (wunsch) sprache.value = wunsch
  window.feinsatzHausstil = { profil, sprache: () => sprache.value }
  $('hausstil').classList.add('mit-skript')
  zeige()
})()
