// Exports the three one-page layouts (A = onepager.html, B = onepager-b.html, C = onepager-c.html)
// in LV and EN to flat-image A4 PDFs (they render the same on iPhone, Android and desktop) and PNG previews.
// Usage: node marketing/rooster/deck/export-onepager.mjs
import path from 'path';
import { execFileSync } from 'child_process';
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
for (const [file, v] of [['onepager.html', 'a'], ['onepager-b.html', 'b'], ['onepager-c.html', 'c']]) {
  for (const lang of ['lv', 'en']) {
    const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 3 });
    await p.goto(`file://${dir}/${file}${lang === 'en' ? '?lang=en' : ''}`);
    await p.evaluate(() => document.fonts.ready);
    const over = await p.evaluate(() => { const e = document.querySelector('.page'); return Math.max(e.scrollHeight - e.clientHeight, ...[...e.querySelectorAll('.side, .main, .body')].map((x) => x.scrollHeight - x.clientHeight)); });
    if (over > 0) console.log(v, lang, 'overflows by', over, 'px');
    const png = `${dir}/preview/onepager-${v}-${lang}.png`;
    await p.screenshot({ path: png });
    execFileSync('python3', [`${dir}/../../flatten_pdf.py`, `${dir}/rooster-1lapa-${v}-${lang}.pdf`, '595.28', '841.89', png], { stdio: 'ignore' });
    await p.close();
  }
}
await b.close();
console.log('exported');
