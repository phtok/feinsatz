// Gegenlauf: typopo auf die Beispiele der Regeldatei. Kein Tor, eine Messung.
// npm i --no-save typopo && node tests/typopo_gegenlauf.mjs
import { fixTypos } from 'typopo'
import { readFileSync } from 'node:fs'
const R = JSON.parse(readFileSync(new URL('../feinsatz/regeln/regeln.json', import.meta.url),'utf8'))
const norm = s => s.replace(/[   ]/g,' ')
const vis = s => s.replace(/ /g,'⍽').replace(/ /g,'⸱').replace(/ /g,'ǀ').replace(/ /g,'ˑ')
const loc = sp => sp === 'de-CH' ? 'de-ch' : sp.startsWith('de') || sp==='*' ? 'de-de' : sp.startsWith('en') ? 'en-us' : null
const z = { falsch_gleich:0, falsch_gleich_breit:0, falsch_anders:0, falsch_unveraendert:0, richtig_bleibt:0, richtig_geaendert:0, ohne:0 }
const anders = [], zerstoert = []
for (const r of R.regeln) for (const b of r.beispiele) {
  const l = loc(b.sprache); if (!l) { z.ohne++; continue }
  if (b.falsch && b.richtig) {
    const t = fixTypos(b.falsch, l, { keepMarkdownCodeBlocks: true })
    if (t === b.richtig) z.falsch_gleich++
    else if (norm(t) === norm(b.richtig)) z.falsch_gleich_breit++
    else if (t === b.falsch) { z.falsch_unveraendert++; anders.push([r.id, 'lässt', b.falsch, t, b.richtig]) }
    else { z.falsch_anders++; anders.push([r.id, 'anders', b.falsch, t, b.richtig]) }
  }
  if (b.richtig) {
    const t = fixTypos(b.richtig, l, { keepMarkdownCodeBlocks: true })
    if (norm(t) === norm(b.richtig)) z.richtig_bleibt++
    else { z.richtig_geaendert++; zerstoert.push([r.id, b.richtig, t]) }
  }
}
console.log(JSON.stringify(z))
console.log('--- typopo verdirbt Richtiges')
for (const [id,a,t] of zerstoert) console.log(id, vis(a), '→', vis(t))
console.log('--- falsch: typopo anders/lässt')
for (const [id,k,a,t,s] of anders) console.log(id, k, vis(a), '→', vis(t), '| wir:', vis(s))
