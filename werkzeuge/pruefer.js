/* /feinsatz · pruefer.js — der Kern der Kommandozeile im Browser.
   Ein Worker lädt Python (Pyodide) und dieselben Dateien, die `feinsatz
   check` ausführt (kern/*.py, regeln.json). Alles kommt von der eigenen
   Adresse; der Text geht nur vom Fenster in diesen Worker und zurück. */
const PYODIDE = '314.0.8' // gleich wie der Weg in vercel.json
const FASSUNG = new URL(self.location).search
const DATEIEN = ['__init__.py', 'kern.py', 'satz.py', 'vorschau.py']

const holen = async (pfad) => {
  const r = await fetch(new URL(pfad + FASSUNG, self.location))
  if (!r.ok) throw new Error(`${pfad}: ${r.status}`)
  return r.text()
}

const bereit = (async () => {
  const { loadPyodide } = await import(`./pyodide/${PYODIDE}/pyodide.mjs`)
  const [py, regeln, ...quellen] = await Promise.all([
    loadPyodide(), holen('regeln.json'), ...DATEIEN.map((d) => holen('kern/' + d))
  ])
  py.FS.mkdirTree('/kern/feinsatz/regeln')
  DATEIEN.forEach((d, i) => py.FS.writeFile('/kern/feinsatz/' + d, quellen[i]))
  py.FS.writeFile('/kern/feinsatz/regeln/regeln.json', regeln)
  return py.runPython(`
import json, sys
sys.path.insert(0, "/kern")
from feinsatz.vorschau import eingriffe
from feinsatz.satz import Profil
lambda text, sprache, profil: json.dumps(eingriffe(text, sprache, profil=Profil.aus_daten(json.loads(profil)) if profil else None))
`)
})()
bereit.then(() => postMessage({ bereit: true }), (e) => postMessage({ fehler: String(e.message || e) }))

onmessage = async ({ data: { nr, text, sprache, profil } }) => {
  let pruefen
  try { pruefen = await bereit } catch { return } // schon gemeldet
  try {
    postMessage({ nr, ergebnis: JSON.parse(pruefen(text, sprache, profil || '')) })
  } catch (e) {
    postMessage({ nr, fehler: String(e.message || e).trim().split('\n').pop() })
  }
}
