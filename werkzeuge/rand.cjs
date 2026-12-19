// Rand-Prüfung der Website: Kein Text darf näher als 16 px an den
// Bildschirmrand, keine Seite darf seitlich scrollen. Geprüft schmal
// (375 px) und breit (1400 px), hell und dunkel.
//   node werkzeuge/rand.cjs [seite/index.html]
const { chromium } = require('playwright');
const { resolve } = require('node:path');
const { pathToFileURL } = require('node:url');

(async () => {

const RAND = 16;
const ziel = pathToFileURL(resolve(process.argv[2] ?? 'seite/index.html')).href;
const browser = await chromium.launch();
let fehler = 0;

for (const breite of [375, 1400]) {
  for (const schema of ['light', 'dark']) {
    const seite = await browser.newPage({ viewport: { width: breite, height: 800 }, colorScheme: schema });
    await seite.goto(ziel, { waitUntil: 'load' });
    await seite.evaluate(() => document.fonts.ready);
    const befund = await seite.evaluate((rand) => {
      const vw = document.documentElement.clientWidth;
      const funde = new Set();
      const gang = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      for (let n; (n = gang.nextNode());) {
        if (!n.textContent.trim()) continue;
        const el = n.parentElement;
        // Text in scrollbaren Codezeilen darf unter dem Rand weiterlaufen.
        if (el.closest('code') && getComputedStyle(el.closest('code')).overflowX === 'auto') continue;
        const r = document.createRange();
        r.selectNodeContents(n);
        for (const q of r.getClientRects()) {
          if (q.width && (q.left < rand - 0.5 || q.right > vw - rand + 0.5)) {
            funde.add(`${n.textContent.trim().slice(0, 40)} (${Math.round(q.left)}–${Math.round(q.right)} px)`);
          }
        }
      }
      return { ueberlauf: document.documentElement.scrollWidth > vw, funde: [...funde] };
    }, RAND);
    const name = `${breite} px ${schema === 'light' ? 'hell' : 'dunkel'}`;
    if (befund.ueberlauf) { fehler++; console.log(`${name}: Seite scrollt seitlich`); }
    for (const f of befund.funde.slice(0, 10)) { fehler++; console.log(`${name}: Text am Rand: ${f}`); }
    if (!befund.ueberlauf && !befund.funde.length) console.log(`${name}: Rand gehalten`);
    await seite.close();
  }
}
await browser.close();
process.exit(fehler ? 1 : 0);
})();
