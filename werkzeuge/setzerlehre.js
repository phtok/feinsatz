/* /feinsatz · setzerlehre.js — das Lernspiel.
   Aufgaben und Fundstellen hat der Kern beim Bau gerechnet (lehre.py, aus der
   Regeldatei). Was jemand selbst setzt, prüft derselbe Kern im Browser
   (pruefer.js), was jemand umbricht, bewertet umbruch.js. Hier wird nichts
   beurteilt, nur gefragt, gezeigt und gemerkt. Der Stand bleibt im Browser. */
(() => {
  'use strict'
  const $ = (id) => document.getElementById(id)
  const D = JSON.parse($('lehre-daten').textContent)
  const NB = '\u00a0'; const TAG = 864e5
  const STUFEN = ['Lehrling', 'Geselle', 'Meister']; const BLEI = ['Spatium', 'Halbgeviert', 'Geviert']
  const ARTEN = ['waehlen', 'finden', 'setzen']
  const ABSTAND = [1, 3, 7] // Tage, bis Falsches wiederkommt
  const RUNDE = 6
  const fach = Object.fromEntries(D.familien.map((f) => [f.id, f]))

  const el = (name, eigen = {}, ...kinder) => {
    const k = document.createElement(name)
    for (const [a, w] of Object.entries(eigen)) if (w != null) k.setAttribute(a, w)
    k.append(...kinder)
    return k
  }
  const html = (name, eigen, inhalt) => { const k = el(name, eigen); k.innerHTML = inhalt; return k }
  const knopf = (name, tun, eigen = {}) => { const b = el('button', { type: 'button', class: 'knopf', ...eigen }, name); b.addEventListener('click', tun); return b }
  const mischen = (x) => { const a = [...x]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [a[i], a[j]] = [a[j], a[i]] } return a }
  const datum = (ms) => new Date(ms).toLocaleDateString('de-CH', { day: 'numeric', month: 'long', year: 'numeric' }).replace('. ', '.' + NB)
  const zahl = (n, eins, viele) => `${n}${NB}${n === 1 ? eins : viele}`

  /* Der Stand. Ohne localStorage gilt er, bis die Seite zugeht */
  const ORT = 'feinsatz-setzerlehre'
  const leer = () => ({ fassung: 1, ok: [], stufen: {}, wieder: {}, test: {}, name: '' })
  let merkt = true; let Z = leer()
  try {
    const da = JSON.parse(localStorage.getItem(ORT) || 'null')
    if (da && da.fassung === 1) Z = { ...leer(), ...da }
    localStorage.setItem(ORT, JSON.stringify(Z))
  } catch { merkt = false }
  const sichern = () => { if (merkt) try { localStorage.setItem(ORT, JSON.stringify(Z)) } catch { merkt = false; speicher() } }
  const speicher = () => { if (!merkt) $('speicher').textContent = 'Dieser Browser speichert nichts. Der Stand gilt, bis du die Seite schliesst.' }

  /* Eine Stufe ist geschafft, wenn jede Regel darin einmal sitzt; bei wenigen
     Regeln zählen die Aufgaben */
  const regelnVon = (f, s) => [...new Set(f.stufen[s].map((i) => D.aufgaben[i].r))]
  const sitzt = (i, s) => Z.ok.includes(D.aufgaben[i].k[s])
  const fortschritt = (f, s) => {
    const liste = f.stufen[s]; const regeln = regelnVon(f, s)
    if (regeln.length < D.min) {
      const soll = Math.min(D.min, liste.length)
      return { da: Math.min(soll, liste.filter((i) => sitzt(i, s)).length), soll }
    }
    return { da: regeln.filter((r) => liste.some((i) => D.aufgaben[i].r === r && sitzt(i, s))).length, soll: regeln.length }
  }
  const erreicht = (f, s) => !!Z.stufen[f.id + s]
  const faellig = () => Object.entries(Z.wieder).filter(([, w]) => w.am <= Date.now()).map(([k]) => k)
    .filter((k) => auswahl(k).length)
  const auswahl = (k) => {
    const [s, r] = k.split(':')
    return D.aufgaben.map((a, i) => i).filter((i) => D.aufgaben[i].r === r && D.aufgaben[i].k[s])
  }

  /* Unsichtbares als Marke in echter Breite, dazu Namen für Vorleser */
  const marken = (text) => {
    const aus = []
    for (const c of text) {
      const m = D.marken[c]
      if (c === '\n') aus.push(el('span', { class: 'z-nl' }, '⏎'), '\n')
      else if (m) aus.push(el('span', { class: 'z z-' + m }, c))
      else if (typeof aus[aus.length - 1] === 'string' && aus[aus.length - 1] !== '\n') aus[aus.length - 1] += c
      else aus.push(c)
    }
    return aus
  }
  const laut = (text) => [...text.replace(/ {2,}/g, (x) => `, ${x.length} Leerzeichen, `)].map((c) =>
    c === '\n' ? ', Zeilenende, ' : c !== ' ' && D.namen[c] && !/[%§€°‰]/.test(c) ? `, ${D.namen[c]}, ` : c === '\t' ? ', Tabulator, ' : c).join('')
    .replace(/ *,(?: *,)+ */g, ', ').replace(/^, |, $/g, '')
  const legende = (...texte) => {
    const da = [...new Set(texte.join(''))].filter((c) => D.marken[c])
    if (!da.length) return ''
    return el('ul', { class: 'legende', 'aria-hidden': 'true' }, ...da.map((c) => el('li', {}, el('span', { class: 'z z-' + D.marken[c] }, c), D.namen[c] || 'Tabulator')))
  }

  /* Übersicht */
  const stelleKnopf = (b) => {
    const f = fach[b.dataset.familie]; const s = +b.dataset.stufe; const da = erreicht(f, s)
    const { da: n, soll } = fortschritt(f, s)
    b.classList.toggle('voll', da)
    b.querySelector('.stufe-stand').replaceChildren(el('span', { class: `blei blei-${s}`, 'aria-hidden': 'true' }), da ? BLEI[s] : `${n}/${soll}`)
    b.setAttribute('aria-label', `${STUFEN[s]}, ${f.titel}: ${da ? `geschafft, ${BLEI[s]}` : `${n} von ${soll}`}`)
  }
  const gespielt = () => Z.ok.length > 0 || Object.keys(Z.wieder).length > 0
  /* Vor- und Nachtest nebeneinander, erst wenn beide gemacht sind. Treffer und
     Fehlalarme getrennt, ohne Prozente: Zwölf Sätze tragen keine. */
  const zaehle = ({ antworten }) => {
    const mit = antworten.filter((x) => x.fund); const ohne = antworten.filter((x) => !x.fund)
    return { gefunden: [mit.filter((x) => x.richtig).length, mit.length], alarm: [ohne.filter((x) => !x.richtig).length, ohne.length] }
  }
  const auswertung = () => {
    const v = zaehle(Z.test.vor); const n = zaehle(Z.test.nach)
    const zeile = (name, k) => el('tr', {}, el('th', { scope: 'row' }, name), ...[v, n].map((x) => el('td', {}, `${x[k][0]} von${NB}${x[k][1]}`)))
    const tafel = el('table', { class: 'vergleich' },
      el('thead', {}, el('tr', {}, el('td'), el('th', { scope: 'col' }, 'Vortest'), el('th', { scope: 'col' }, 'Nachtest'))),
      el('tbody', {}, zeile('Fehler gefunden', 'gefunden'), zeile('Fehlalarme', 'alarm')))
    const verpasst = [...new Set(Z.test.nach.antworten.filter((x) => x.fund && !x.richtig && D.regeln[x.regel]).map((x) => x.regel))]
    const teile = [tafel, el('p', { class: 'leise' }, 'Fehlalarm: ein richtiger Satz, in dem du einen Fehler sahst. Die Tests haben verschiedene Sätze und sind kurz; ein kleiner Unterschied kann Zufall sein.')]
    if (verpasst.length) {
      teile.push(el('p', {}, 'Im Nachtest verpasst:'), el('ul', { class: 'verpasst' }, ...verpasst.map((r) => el('li', {}, el('a', { class: 'id', href: `./#${r}` }, r), ' ', html('span', {}, D.regeln[r].titel)))))
    }
    return teile
  }
  const zeigeTestkasten = () => {
    const { vor, nach } = Z.test; const n = D.test.A.length
    const zeige = vor?.bis || !gespielt()
    $('testkasten').hidden = !zeige
    if (!zeige) return
    const b = $('testkasten-knopf'); const stufe = Object.keys(Z.stufen).length > 0
    b.hidden = !!vor?.bis && (!stufe || !!nach?.bis)
    $('test-sichern').hidden = !vor?.bis
    const welcher = vor?.bis ? 'Nachtest' : 'Vortest'
    $('testkasten-titel').textContent = nach?.bis ? 'Vor- und Nachtest' : welcher
    b.textContent = `${(vor?.bis ? nach : vor)?.antworten?.length ? 'Weiter im' : 'Zum'} ${welcher}`
    $('testkasten-text').textContent = nach?.bis ? `Gemacht am ${datum(vor.bis)} und am ${datum(nach.bis)}.`
      : !vor?.bis ? `${n}${NB}Sätze, bevor du die erste Aufgabe löst. Ohne Auflösung; das Ergebnis steht nach dem Nachtest hier.`
        : stufe ? `${n}${NB}neue Sätze, ohne Auflösung.` : `Vortest gemacht am ${datum(vor.bis)}. Der Nachtest kommt nach dem ersten Abzeichen.`
    $('testkasten-ergebnis').replaceChildren(...(nach?.bis ? auswertung() : []))
  }
  const zeigeUebersicht = (ziel) => {
    runde = null
    $('spiel').hidden = true; $('werkstatt').hidden = false
    document.querySelectorAll('.stufe').forEach(stelleKnopf)
    zeigeTestkasten()
    const k = faellig()
    $('wiederkasten').hidden = !k.length
    $('wieder-text').textContent = `${zahl(k.length, 'Regel', 'Regeln')}, die einmal falsch ${k.length === 1 ? 'war' : 'waren'}.`
    const offen = D.familien.filter((f) => !erreicht(f, 0)).length
    $('brief').hidden = offen > 0
    $('brief-weg').textContent = offen ? `Gegautscht wird, wer in jedem Fach das Spatium hat. Es ${offen === 1 ? 'fehlt' : 'fehlen'} noch ${offen}.` : ''
    if (!offen) { $('brief-name').value = Z.name; zeichneBrief() }
    if (ziel) { ziel.focus({ preventScroll: true }); ziel.scrollIntoView({ block: 'center', behavior: 'instant' }) }
  }

  /* Eine Runde: höchstens sechs Aufgaben, Falsches kommt nach zwei anderen wieder */
  let runde = null
  const starten = (r) => {
    runde = { pos: 0, daneben: 0, neu: [], ...r }
    $('werkstatt').hidden = true; $('spiel').hidden = false
    zeigeAufgabe()
  }
  const stufeStarten = (f, s) => {
    const offen = f.stufen[s].filter((i) => !sitzt(i, s))
    const klein = regelnVon(f, s).length < D.min
    const da = new Set(f.stufen[s].filter((i) => sitzt(i, s)).map((i) => D.aufgaben[i].r))
    let wahl = klein ? mischen(offen) : mischen(offen.filter((i) => !da.has(D.aufgaben[i].r)))
    if (!wahl.length) wahl = mischen(f.stufen[s]) // geschafft: noch einmal zum Üben
    const gesehen = new Set()
    if (!klein) wahl = wahl.filter((i) => !gesehen.has(D.aufgaben[i].r) && gesehen.add(D.aufgaben[i].r))
    starten({ art: 'stufe', f, s, liste: wahl.slice(0, RUNDE).map((i) => ({ i, s })) })
  }
  const wiederholen = () => starten({ art: 'wieder', liste: mischen(faellig()).slice(0, 2 * RUNDE).map((k) => ({ i: mischen(auswahl(k))[0], s: +k[0] })) })
  const testen = () => {
    const wann = Z.test.vor?.bis ? 'nach' : 'vor'
    let t = Z.test[wann]
    if (!t) {
      const bogen = wann === 'vor' ? (Math.random() < 0.5 ? 'A' : 'B') : (Z.test.vor.bogen === 'A' ? 'B' : 'A')
      t = Z.test[wann] = { bogen, reihe: mischen(D.test[bogen].keys()), antworten: [], von: Date.now(), geloest: Z.ok.length, version: D.version }
      sichern()
    }
    starten({ art: 'test', wann, t, liste: t.reihe, pos: t.antworten.length })
  }
  const abschliessen = (aufgabe, ok) => {
    const { i, s } = aufgabe; const a = D.aufgaben[i]; const k = `${s}:${a.r}`
    if (ok) {
      if (!Z.ok.includes(a.k[s])) Z.ok.push(a.k[s])
      if (runde.art === 'wieder' && Z.wieder[k] && !aufgabe.nochmals) {
        const n = Z.wieder[k].fach + 1
        if (n >= ABSTAND.length) delete Z.wieder[k]
        else Z.wieder[k] = { fach: n, am: Date.now() + ABSTAND[n] * TAG }
      }
    } else {
      runde.daneben++
      Z.wieder[k] = { fach: 0, am: Date.now() + ABSTAND[0] * TAG }
      const andere = mischen(auswahl(k).filter((j) => j !== i))
      runde.liste.splice(Math.min(runde.pos + 3, runde.liste.length), 0, { i: andere[0] ?? i, s, nochmals: true })
    }
    const f = D.familien.find((x) => x.stufen[s].includes(i)); const p = fortschritt(f, s)
    if (p.da >= p.soll && !erreicht(f, s)) { Z.stufen[f.id + s] = Date.now(); runde.neu.push([f, s]) }
    sichern()
  }
  const kopf = (ort, da, von) => {
    $('spiel-ort').textContent = ort
    $('spiel-zahl').textContent = von ? `${da} von ${von}` : ''
    $('bahn').style.width = `${von ? 100 * (da - 1) / von : 100}%`
  }
  const buehne = (titel, ...teile) => {
    const h = el('h2', { tabindex: '-1' }, titel)
    $('aufgabe').replaceChildren(h, ...teile)
    return h
  }
  const hinsehen = (h) => { h.focus({ preventScroll: true }); scrollTo({ top: 0, behavior: 'instant' }) }
  const zeigeAufgabe = () => {
    if (runde.pos >= runde.liste.length) return zeigeEnde()
    const n = runde.liste.length
    if (runde.art === 'test') {
      kopf(runde.wann === 'vor' ? 'Vortest' : 'Nachtest', runde.pos + 1, n)
      const x = D.test[runde.t.bogen][runde.liste[runde.pos]]
      return hinsehen(finden({ ...x, test: true }, null))
    }
    const aufgabe = runde.liste[runde.pos]; const a = D.aufgaben[aufgabe.i]
    const f = D.familien.find((x) => x.stufen[aufgabe.s].includes(aufgabe.i))
    kopf(`${f.titel}, ${STUFEN[aufgabe.s]}`, runde.pos + 1, n)
    const art = f.umbruch ? umbrechen : { waehlen, finden, setzen }[ARTEN[aufgabe.s]]
    hinsehen(art(a, (ok, mehr) => { abschliessen(aufgabe, ok); aufloesen(a, ok, mehr) }, f, aufgabe.s))
  }
  const weiter = () => { runde.pos++; zeigeAufgabe() }
  const aufloesen = (a, ok, mehr) => {
    const r = D.regeln[a.r]; const ort = el('div', { class: 'aufloesung' })
    const urteil = el('p', { class: 'urteil ' + (ok ? 'ja' : 'nein'), role: 'status' })
    ort.append(urteil)
    if (a.kf != null) {
      const zeile = (art, inhalt) => el('div', { class: art }, el('dt', {}, art), html('dd', { lang: a.sp, 'data-feinsatz': 'aus' }, inhalt))
      const paar = el('div', { class: 'bsp' }, el('dl', { class: 'paar' }, zeile('falsch', a.kf), zeile('richtig', a.kr)))
      if (a.w.length) paar.append(html('ul', { class: 'wechsel' }, a.w.map((w) => `<li>${w}</li>`).join('')))
      ort.append(paar)
    }
    if (mehr) ort.append(mehr)
    const satz = el('p')
    satz.append(html('a', { class: 'id', href: `./#${a.r}` }, a.r), ' ', html('strong', {}, r.titel))
    const regel = html('p', {}, r.regel)
    if (!a.text) ort.append(satz, regel)
    const b = knopf('Weiter', weiter, { class: 'knopf haupt-knopf' })
    ort.append(el('div', { class: 'tun' }, b))
    $('aufgabe').append(ort)
    if (!a.text) window.feinsatzUmbruch.setze(regel)
    // Der Fokus auf ‹Weiter› und die Meldung kommen nacheinander, sonst schluckt der Vorleser sie
    b.focus({ preventScroll: true })
    setTimeout(() => { urteil.textContent = ok ? 'Richtig.' : 'Falsch, kommt wieder.' }, 60)
    requestAnimationFrame(() => ort.scrollIntoView({ block: 'nearest', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth' }))
  }
  const zeigeEnde = () => {
    if (runde.art === 'test') {
      runde.t.bis = Date.now(); sichern()
      kopf(runde.wann === 'vor' ? 'Vortest' : 'Nachtest')
      return hinsehen(buehne('Fertig', ...(runde.wann === 'vor' ? [el('p', {}, 'Jetzt die Fächer. Der Nachtest kommt nach dem ersten Abzeichen.')]
        : [el('div', { class: 'ergebnis' }, ...auswertung()), el('p', {}, 'Das Ergebnis steht auch in der Übersicht. Dort kannst du die Antworten herunterladen; gesendet wird nichts.')]),
        el('div', { class: 'tun' }, knopf('Zu den Fächern', () => zeigeUebersicht(document.querySelector('.stufe')), { class: 'knopf haupt-knopf' }))))
    }
    const { f, s, neu, daneben } = runde
    const n = runde.liste.length - daneben
    const teile = [el('p', {}, daneben ? `${zahl(n, 'Aufgabe', 'Aufgaben')} gelöst, ${daneben}${NB}davon nicht auf Anhieb. Was falsch war, kommt morgen wieder.` : `${zahl(n, 'Aufgabe', 'Aufgaben')}, alle auf Anhieb.`)]
    const freie = D.familien.every((x) => erreicht(x, 0)) && neu.some(([, x]) => x === 0)
    let titel = 'Runde geschafft'
    if (neu.length) {
      const [g, x] = neu[neu.length - 1]
      titel = freie ? 'Freigesprochen' : BLEI[x]
      teile.unshift(el('p', { class: 'lead' }, el('span', { class: `blei blei-${x} voll`, 'aria-hidden': 'true' }), ` ${STUFEN[x]} in ‹${g.titel}› geschafft.`))
    }
    const tun = el('div', { class: 'tun' })
    if (freie) tun.append(knopf('Zum Gautschbrief', () => zeigeUebersicht($('brief-name')), { class: 'knopf haupt-knopf' }))
    else if (runde.art === 'stufe') {
      // dieselbe Stufe zu Ende, sonst dieselbe Stufe im nächsten Fach
      const p = fortschritt(f, s); const ab = D.familien.indexOf(f)
      const naechstes = !erreicht(f, s) ? f : [...D.familien.slice(ab + 1), ...D.familien.slice(0, ab)].find((x) => x.stufen[s].length && !erreicht(x, s))
      if (naechstes) tun.append(knopf(naechstes === f ? `Weiter, ${p.da} von ${p.soll}` : `Weiter: ${naechstes.titel}`, () => stufeStarten(naechstes, s), { class: 'knopf haupt-knopf' }))
    }
    kopf(runde.art === 'wieder' ? 'Wiederholen' : `${f.titel}, ${STUFEN[s]}`)
    hinsehen(buehne(titel, ...teile, tun))
  }

  /* Lehrling: Fassung wählen */
  const waehlen = (a, fertig) => {
    const fassungen = mischen([[a.f, false], [a.ri, true]]).map(([t, ok], i) => {
      const b = el('button', { type: 'button', class: 'fassung', lang: a.sp, 'data-feinsatz': 'aus' },
        el('span', { class: 'nur-laut', lang: 'de' }, `Fassung ${i + 1}: `), el('span', { class: 'nur-laut' }, laut(t)), el('span', { 'aria-hidden': 'true' }, ...marken(t)))
      b.dataset.ok = ok
      b.addEventListener('click', () => {
        if (b.getAttribute('aria-disabled')) return
        for (const x of fassungen) {
          x.setAttribute('aria-disabled', 'true')
          x.classList.add(x.dataset.ok === 'true' ? 'da' : 'daneben')
        }
        fertig(ok)
      })
      return b
    })
    return buehne('Welche Fassung stimmt?', el('div', { class: 'fassungen' }, ...fassungen), legende(a.f, a.ri))
  }

  /* Geselle: die Stelle antippen. Ein Stück ist ein Wort samt Abstand dahinter */
  const finden = (a, fertig) => {
    const zeile = el('p', { class: 'zeile-finden', lang: a.sp, 'data-feinsatz': 'aus', 'data-umbruch': 'frei' })
    const stuecke = [...a.f.matchAll(/([^ \t\n]+)([ \t\n]*)/g)].map((m) => m[0])
    let zu = false
    const antworten = (i) => {
      if (zu) return
      zu = true
      if (a.test) {
        runde.t.antworten.push({ regel: a.r, satz: runde.liste[runde.pos], fund: a.t.length > 0, tipp: i, richtig: a.t.length ? a.t.includes(i) : i == null })
        sichern()
        return weiter()
      }
      tun.remove()
      knoepfe.forEach((b, k) => {
        b.setAttribute('aria-disabled', 'true')
        if (a.t.includes(k)) b.classList.add('da')
        else if (k === i) b.classList.add('daneben')
      })
      fertig(a.t.includes(i))
    }
    const knoepfe = stuecke.map((t, i) => {
      const name = laut(t.replace(/ $/, ''))
      const b = el('button', { type: 'button', class: 'stueck' }, el('span', { class: 'nur-laut' }, name), el('span', { 'aria-hidden': 'true' }, ...marken(t.replace(/\n/g, ''))))
      if (t.includes('\n')) b.lastChild.append(el('span', { class: 'z-nl' }, '⏎'))
      b.addEventListener('click', () => antworten(i))
      zeile.append(b)
      if (t.includes('\n')) zeile.append(el('br'))
      return b
    })
    const tun = el('div', { class: 'tun' }, a.test ? knopf('Stimmt so', () => antworten(null)) : knopf('Lösung zeigen', () => antworten(-1)))
    return buehne(a.test ? 'Stimmt der Satz? Sonst die Stelle antippen.' : 'Wo ist der Fehler?', zeile, legende(a.f), tun)
  }

  /* Meister: selbst setzen, bis der Kern nichts mehr meldet */
  let worker = null; let geladen = false; let nr = 0; let warte = null
  const fragen = (text, sprache, antwort) => {
    if (!worker) {
      worker = new Worker('pruefer.js?v=' + D.version, { type: 'module' })
      const kaputt = (grund) => { worker?.terminate(); worker = null; geladen = false; warte?.({ fehler: `Der Prüfer lädt nicht (${grund}). Nochmals ‹Prüfen›.` }) }
      worker.onerror = (e) => kaputt(e.message || 'Verbindung')
      worker.onmessage = ({ data }) => {
        if (data.bereit) { geladen = true; return }
        if (data.nr == null) return kaputt(data.fehler)
        if (data.nr === nr) warte?.(data.fehler ? { fehler: `Prüfung abgebrochen: ${data.fehler}` } : data.ergebnis)
      }
    }
    warte = antwort
    worker.postMessage({ nr: ++nr, text, sprache })
  }
  const setzen = (a, fertig, f) => {
    const feld = el('textarea', { id: 'setzfeld', rows: String(Math.max(2, a.f.split('\n').length + 1)), lang: a.sp, spellcheck: 'false', autocomplete: 'off', autocapitalize: 'off', autocorrect: 'off' })
    feld.value = a.f
    const spiegel = el('p', { class: 'spiegel', lang: a.sp, 'aria-hidden': 'true', 'data-feinsatz': 'aus', 'data-umbruch': 'frei' })
    const stand = el('p', { id: 'kernstand', role: 'status' })
    let zu = false
    const ende = (ok) => { zu = true; warte = null; feld.readOnly = true; kasten.remove(); tun.remove(); stand.remove(); fertig(ok) }
    const spiegeln = () => { spiegel.replaceChildren(...marken(feld.value)); stand.textContent = '' }
    const pruefen = () => {
      const text = feld.value.replace(/\n+$/, '')
      stand.textContent = geladen ? 'Prüft …' : `Lädt den Prüfer, einmalig, rund 6${NB}MB …`
      fragen(text, a.sp, (d) => {
        if (zu || !feld.isConnected || feld.value.replace(/\n+$/, '') !== text) return
        if (d.fehler) { stand.textContent = d.fehler; return }
        const rot = d.eingriffe.filter((e) => !a.rest.includes(e.regeln[0]))
        if (rot.length) stand.textContent = `Der Kern meldet: ${[...new Set(rot.map((e) => `${e.regeln[0]}, ${e.meldung}`))].join('; ')}.`.replace(/([.!?])\.$/, '$1')
        else if (text === a.ri) ende(true)
        else stand.textContent = 'Der Kern meldet nichts, die Regel setzt es anders.'
      })
    }
    const einfuegen = (c) => { feld.setRangeText(c, feld.selectionStart, feld.selectionEnd, 'end'); feld.focus(); spiegeln() }
    const kasten = el('div', { class: 'kasten-zeichen', role: 'group', 'aria-label': 'Zeichen einfügen' }, ...f.zeichen.map((c) => {
      const unsichtbar = D.marken[c]; const name = D.namen[c] || c
      const b = knopf(unsichtbar ? name : c, () => einfuegen(c), { class: unsichtbar ? 'wort' : '', 'aria-label': name, title: name })
      b.addEventListener('pointerdown', (e) => e.preventDefault()) // die Schreibmarke bleibt im Feld
      return b
    }))
    const tun = el('div', { class: 'tun' }, knopf('Prüfen', pruefen, { class: 'knopf haupt-knopf' }), knopf('Lösung zeigen', () => ende(false)))
    feld.addEventListener('input', spiegeln)
    feld.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); pruefen() } })
    spiegeln()
    return buehne('Setze den Satz richtig', el('div', { class: 'setzen' }, el('label', { for: 'setzfeld' }, 'Satz'), feld, spiegel, kasten), legende(a.f, ...f.zeichen), stand, tun)
  }

  /* Zeilenfall: Umbrüche verschieben. Zeilen stehen wie in umbruch.js als Folge ihrer Enden */
  const MELDUNG = {
    klippe: (z, w) => `Zeile${NB}${z}: ‹${w}› hängt über (MA09).`, nase: (z) => `Zeile${NB}${z} ragt hinaus (MA16).`, kerbe: (z) => `Zeile${NB}${z} springt zurück.`,
    stapel: (z) => `Zeilen${NB}${z - 1} bis${NB}${z + 1}: dasselbe Wort übereinander (MA11).`,
    ausgang: () => 'Die letzte Zeile ist zu kurz.', loch: (z) => `Zeile${NB}${z} bricht zu früh.`
  }
  const umbrechen = (a, fertig, f, stufe) => {
    const U = window.feinsatzUmbruch
    const mess = el('p', { class: 'messblock', 'aria-hidden': 'true' }, a.text)
    const kolumne = el('ol', { class: 'kolumne', 'data-feinsatz': 'aus', 'data-umbruch': 'frei' })
    const meldungen = el('ul', { class: 'meldungen', role: 'status', 'data-umbruch': 'frei' })
    const tun = el('div', { class: 'tun' })
    const block = el('div', {}, kolumne)
    const h = buehne('Bring die Zeilen in Ordnung', el('p', { id: 'umbruch-weg' }, 'Griff ziehen oder Wort antippen. Tastatur: Pfeiltasten am Griff.'), block, meldungen, tun, mess)
    $('aufgabe').style.position = 'relative'
    const rem = parseFloat(getComputedStyle(document.documentElement).fontSize)
    const woerter = a.text.split(' '); const m = U.messen(mess)
    mess.remove()
    const platz = Math.min($('aufgabe').clientWidth - 2.6 * rem - 3, 24 * rem)
    // Die Spalte, in der der Browser Mängel lässt und umbruch.js keine
    const spalten = []
    for (let L = platz; L >= 11 * rem; L -= rem / 4) {
      const sp = U.spalte(m, L); const bestes = sp?.bestes()
      if (!bestes) continue
      const gierig = sp.gierig(); const da = sp.bewerten(gierig); const ziel = sp.bewerten(bestes)
      if (da.maengel.length && da.kosten > ziel.kosten) spalten.push({ L, sp, bestes, gierig, ziel, guete: 10 * ziel.maengel.length + Math.abs(da.maengel.length - stufe - 1) })
    }
    if (!spalten.length) throw new Error(`Kein Zeilenfall für ${a.r}`)
    const { L, sp, bestes, gierig, ziel } = spalten.reduce((x, y) => (y.guete < x.guete ? y : x))
    let b = [...gierig]; let zu = false
    kolumne.style.width = L + 'px'
    const start = (i, e = b) => (i ? e[i - 1] : 0)
    // Zeile i endet neu bei `ende`; die folgenden bleiben, solange sie passen
    const verschoben = (e, i, ende) => {
      const aus = e.slice(0, i); aus.push(ende)
      for (const x of e.slice(i + 1)) {
        let von = aus[aus.length - 1]
        while (von < x && !sp.enden[von].includes(x)) aus.push(von = sp.enden[von][0])
        if (von < x) aus.push(x)
      }
      while (aus[aus.length - 1] < sp.n) aus.push(sp.enden[aus[aus.length - 1]][0])
      return aus
    }
    const zeichnen = () => {
      const { kosten, maengel } = sp.bewerten(b)
      while (kolumne.children.length > b.length) kolumne.lastChild.remove()
      while (kolumne.children.length < b.length) kolumne.append(neueZeile(kolumne.children.length))
      b.forEach((ende, i) => {
        const li = kolumne.children[i]; const von = start(i)
        const da = maengel.filter((x) => x.art === 'stapel' ? Math.abs(x.zeile - i) < 2 : x.zeile === i)
        const ganz = da.some((x) => x.art !== 'klippe')
        const worte = li.firstChild
        worte.replaceChildren(...woerter.slice(von, ende).flatMap((w, k) => {
          const s = el('span', { class: 'wort' }, w)
          s.dataset.wort = von + k
          if (da.some((x) => x.wort === von + k)) s.classList.add('mangel')
          return k ? [' ', s] : [s]
        }))
        worte.classList.toggle('mangel', ganz)
        const g = li.lastChild
        g.hidden = zu || i === b.length - 1
        g.setAttribute('aria-valuenow', ende - von)
        g.setAttribute('aria-valuemax', sp.enden[von][0] - von)
        g.setAttribute('aria-valuetext', `endet mit ‹${woerter[ende - 1]}›, ${zahl(ende - von, 'Wort', 'Wörter')}`)
      })
      const gut = !maengel.length || (maengel.length <= ziel.maengel.length && kosten <= ziel.kosten + 0.01)
      const geloest = gut && kosten < ziel.kosten + 1.5
      const zeilen = geloest ? [el('li', { class: 'gut' }, 'umbruch.js findet keinen Mangel.')]
        : maengel.length ? maengel.map((x) => el('li', {}, MELDUNG[x.art](x.zeile + 1, woerter[x.wort])))
          : [el('li', {}, b.length > bestes.length ? 'Eine Zeile mehr als nötig.' : 'Kein Mangel, aber es geht ruhiger.')]
      const neu = zeilen.map((x) => x.textContent).join(' ')
      if (meldungen.dataset.stand !== neu) { meldungen.dataset.stand = neu; meldungen.replaceChildren(...zeilen) }
      return geloest
    }
    const ende = (ok) => {
      zu = true
      zeichnen()
      tun.remove(); $('umbruch-weg').remove()
      fertig(ok)
    }
    const setze = (neu) => { b = neu; if (zeichnen()) ende(true) }
    const neueZeile = (i) => {
      const g = el('button', { type: 'button', class: 'griff', role: 'slider', 'aria-label': `Ende von Zeile ${i + 1}`, 'aria-orientation': 'horizontal', 'aria-valuemin': '1' })
      let zug = null
      const los = () => {
        if (!zug) return
        const gezogen = zug.gezogen
        zug = null; g.style.transform = ''
        if (gezogen && zeichnen()) ende(true)
      }
      g.addEventListener('pointerdown', (e) => {
        if (zu || e.button) return
        e.preventDefault(); g.focus({ preventScroll: true })
        try { g.setPointerCapture(e.pointerId) } catch { /* ohne Fang zieht es sich nur im Griff */ }
        zug = { x: e.clientX, b: [...b], rechts: sp.breite(start(i), b[i]), gezogen: false }
      })
      g.addEventListener('pointermove', (e) => {
        if (!zug) return
        const von = start(i, zug.b); const hier = Math.min(L, Math.max(0, zug.rechts + e.clientX - zug.x))
        const nah = sp.enden[von].reduce((x, y) => (Math.abs(sp.breite(von, y) - hier) < Math.abs(sp.breite(von, x) - hier) ? y : x))
        zug.gezogen = true
        b = nah === zug.b[i] ? [...zug.b] : verschoben(zug.b, i, nah)
        zeichnen()
        g.hidden = false // auch wenn die Zeile gerade die letzte ist: der Griff bleibt in der Hand
        g.style.transform = `translateX(${hier - sp.breite(von, b[i])}px)`
      })
      g.addEventListener('pointerup', los)
      g.addEventListener('pointercancel', () => { if (zug) { b = zug.b; zug = null; g.style.transform = ''; zeichnen() } })
      g.addEventListener('keydown', (e) => {
        const d = { ArrowLeft: -1, ArrowDown: -1, ArrowRight: 1, ArrowUp: 1 }[e.key]
        if (!d || zu) return
        e.preventDefault()
        if (sp.enden[start(i)].includes(b[i] + d)) setze(verschoben(b, i, b[i] + d))
        if (!zu && g.hidden) kolumne.children[Math.max(0, i - 1)].lastChild.focus()
      })
      return el('li', { class: 'zeile' }, el('span', { class: 'worte' }), g)
    }
    // Ein Wort antippen: Es beginnt eine Zeile, oder es rückt in die Zeile darüber
    kolumne.addEventListener('click', (e) => {
      const w = e.target.closest('.wort')
      if (!w || zu) return
      const k = +w.dataset.wort; const i = b.findIndex((x) => k < x)
      if (k > start(i)) setze(verschoben(b, i, k))
      else if (i && sp.enden[start(i - 1)].includes(k + 1)) setze(verschoben(b, i - 1, k + 1))
    })
    tun.append(knopf('Von vorn', () => setze([...gierig])), knopf('Lösung zeigen', () => { b = [...bestes]; ende(false) }))
    zeichnen()
    kolumne.raetsel = { bestes, enden: () => [...b] } // für den Test
    return h
  }

  /* Der Gautschbrief als Bild: gezeichnet im Browser, nirgends gespeichert */
  const briefText = () => {
    const wann = Math.max(...D.familien.map((f) => Z.stufen[f.id + 0]))
    const regeln = new Set(D.familien.flatMap((f) => regelnVon(f, 0))).size
    return { wer: Z.name.trim() || 'Wer diesen Brief vorweist', was: ['hat die Setzerlehre bestanden und', 'ist freigesprochen.'], womit: `${regeln}${NB}Regeln in ${D.familien.length}${NB}Fächern`, wann: datum(wann) }
  }
  const zeichneBrief = async () => {
    const c = $('brief-bild'); const x = c.getContext('2d'); const t = briefText()
    const [papier, tinte, grau, petrol, linie] = ['#f7f2e8', '#1c2321', '#5d6663', '#0e5f58', '#d9d0bf']
    const s = (gewicht, grad) => `${gewicht} ${grad}px "Inclusive Duldeck", system-ui, sans-serif`
    await Promise.all([400, 600].map((g) => document.fonts.load(s(g, 40)).catch(() => {})))
    const schreibe = (text, y, gewicht, grad, farbe, links = 96) => { x.font = s(gewicht, grad); x.fillStyle = farbe; x.fillText(text, links, y) }
    x.fillStyle = papier; x.fillRect(0, 0, c.width, c.height)
    x.fillStyle = petrol; x.fillRect(0, 0, c.width, 24)
    x.textBaseline = 'alphabetic'
    schreibe('Gautschbrief', 226, 600, 138, tinte, 90)
    schreibe('Kund und zu wissen:', 330, 400, 40, grau)
    let grad = 76
    do { x.font = s(600, grad) } while (x.measureText(t.wer).width > c.width - 192 && --grad > 30)
    schreibe(t.wer, 428, 600, grad, petrol)
    t.was.forEach((z, i) => schreibe(z, 496 + 56 * i, 400, 40, tinte))
    x.fillStyle = linie; x.fillRect(96, 614, c.width - 192, 2)
    // Jedes Fach mit seinem Blei: Spatium, Halbgeviert, Geviert; gefüllt, was erreicht ist
    const halb = Math.ceil(D.familien.length / 2)
    D.familien.forEach((f, i) => {
      const links = i < halb ? 96 : 566; const y = 690 + 68 * (i % halb); let l = links
      ;[8, 16, 32].forEach((b, k) => {
        if (f.stufen[k].length) {
          x.fillStyle = x.strokeStyle = erreicht(f, k) ? petrol : grau; x.lineWidth = 2
          if (erreicht(f, k)) x.fillRect(l, y - 27, b, 32); else x.strokeRect(l + 1, y - 26, b - 2, 30)
        }
        l += b + 8
      })
      schreibe(f.id === 'MA' ? 'Zeilenfall' : f.titel.split(/[:,]| im Text| an Wort| allgemein| und Laufweite| und Apostroph/)[0], y, 400, 34, tinte, links + 96)
    })
    x.fillStyle = linie; x.fillRect(96, 1084, c.width - 192, 2)
    schreibe('Gott grüss die Kunst', 1166, 600, 48, tinte)
    schreibe(`${t.womit}, ${t.wann}`, 1222, 400, 32, grau)
    schreibe('fein.saetzerei.com/setzerlehre', 1268, 400, 32, grau)
    c.setAttribute('aria-label', `Gautschbrief. ${t.wer} ${t.was.join(' ')} ${t.womit}, ${t.wann}. Gott grüss die Kunst.`)
  }
  const briefDatei = async () => {
    await zeichneBrief()
    const blob = await new Promise((ja) => $('brief-bild').toBlob(ja, 'image/png'))
    return new File([blob], 'gautschbrief.png', { type: 'image/png' })
  }
  const herunterladen = (datei) => {
    const a = el('a', { href: URL.createObjectURL(datei), download: datei.name })
    document.body.append(a); a.click(); a.remove()
    setTimeout(() => URL.revokeObjectURL(a.href), 10000)
  }
  $('brief-name').addEventListener('input', () => { Z.name = $('brief-name').value; sichern(); zeichneBrief() })
  $('brief-laden').addEventListener('click', async () => { herunterladen(await briefDatei()); $('brief-meldung').textContent = 'Heruntergeladen.' })
  try { $('brief-teilen').hidden = !navigator.canShare?.({ files: [new File([''], 'x.png', { type: 'image/png' })] }) } catch { /* bleibt verborgen */ }
  $('brief-teilen').addEventListener('click', async () => {
    try { await navigator.share({ files: [await briefDatei()], title: 'Gautschbrief' }) } catch (e) { if (e.name !== 'AbortError') $('brief-meldung').textContent = 'Teilen geht hier nicht. Das Bild herunterladen geht immer.' }
  })

  $('faecher').addEventListener('click', (e) => { const b = e.target.closest('.stufe'); if (b) stufeStarten(fach[b.dataset.familie], +b.dataset.stufe) })
  $('wieder-knopf').addEventListener('click', wiederholen)
  $('testkasten-knopf').addEventListener('click', testen)
  $('test-sichern').addEventListener('click', () => herunterladen(new File([JSON.stringify({ spiel: 'setzerlehre', version: D.version, test: Z.test, stufen: Z.stufen, geloest: Z.ok.length }, null, 2) + '\n'], 'setzerlehre-test.json', { type: 'application/json' })))
  $('hinaus').addEventListener('click', () => {
    const { f, s } = runde
    zeigeUebersicht(f ? document.querySelector(`[data-familie="${f.id}"][data-stufe="${s}"]`) : $('inhalt'))
  })
  const loeschen = $('loeschen')
  const ruhe = () => { loeschen.textContent = 'Stand löschen'; delete loeschen.dataset.sicher }
  loeschen.addEventListener('click', () => {
    if (!loeschen.dataset.sicher) {
      loeschen.dataset.sicher = '1'; loeschen.textContent = 'Ja, löschen'
      $('loeschen-meldung').textContent = 'Abzeichen, Wiederholungen und Testantworten gehen verloren.'
      return
    }
    Z = leer(); sichern(); ruhe(); zeigeUebersicht()
    $('loeschen-meldung').textContent = 'Gelöscht.'
  })
  loeschen.addEventListener('blur', () => { if (loeschen.dataset.sicher) { ruhe(); $('loeschen-meldung').textContent = '' } })

  document.body.classList.add('mit-skript')
  $('spiel').classList.add('sicht')
  speicher()
  zeigeUebersicht()
})()
