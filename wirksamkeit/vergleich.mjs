// Typopo und SmartyPants im Messgerüst, aufgerufen von messen.py:
//   echo '[{"id": …, "sprache": "de", "format": "md", "text": …}]' | node wirksamkeit/vergleich.mjs typopo
//
// Jedes Werkzeug bekommt nur, wofür es gedacht ist; sonst steht statt eines
// Texts der Grund. Typopo: reiner Text in den Sprachen, die es kennt.
// SmartyPants: reiner Text und HTML, Zeichen statt Entitäten.
//   npm install --no-save typopo@3.2.0 smartypants@0.2.2
import { readFileSync } from 'node:fs'

const FASSUNGEN = { typopo: '3.2.0', smartypants: '0.2.2' }
const SPRACHEN = { de: 'de-de', 'de-DE': 'de-de', 'de-CH': 'de-ch', en: 'en-us', 'en-US': 'en-us' }

const name = process.argv[2]
if (!FASSUNGEN[name]) { console.error(`unbekanntes Werkzeug ‹${name}›: ${Object.keys(FASSUNGEN).join(', ')}`); process.exit(2) }
let modul, da
try {
  modul = await import(name)
  da = JSON.parse(readFileSync(new URL(`../node_modules/${name}/package.json`, import.meta.url), 'utf8')).version
} catch {
  console.error(`${name} fehlt: npm install --no-save ${name}@${FASSUNGEN[name]}`); process.exit(3)
}
if (da !== FASSUNGEN[name]) { console.error(`${name} ${da} statt ${FASSUNGEN[name]}`); process.exit(3) }

// ‹rein›: kein Code, kein Tag, keine Adresse im Text (messen.py rechnet es aus)
const setzen = {
  // Leerzeilen gliedern hier Absätze; Typopo entfernt sie sonst
  typopo: ({ text, sprache, format, rein }) => format === 'html' || !rein ? { grund: 'Typopo liest reinen Text, kein HTML und keinen Code' }
    : !SPRACHEN[sprache] ? { grund: `Typopo kennt ${sprache} nicht` }
      : { text: modul.fixTypos(text, SPRACHEN[sprache], { removeLines: false }) },
  // Einstellung 1: Standard. Es kennt nur englische Anführungen, auch im deutschen Text
  smartypants: ({ text, format, rein }) => format === 'html' || rein ? { text: modul.smartypantsu(text, 1) }
    : { grund: 'SmartyPants liest HTML und reinen Text, keinen Markdown-Code' }
}
const texte = JSON.parse(readFileSync(0, 'utf8')).map((t) => ({ id: t.id, ...setzen[name](t) }))
console.log(JSON.stringify({ werkzeug: name, fassung: da, texte }))
