// Exports onepager.html (LV and EN) to A4 PDFs and PNG previews.
// Usage: node marketing/rooster/deck/export-onepager.mjs
import path from 'path';
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
for (const lang of ['lv', 'en']) {
  const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 2 });
  await p.goto(`file://${dir}/onepager.html${lang === 'en' ? '?lang=en' : ''}`);
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => { const e = document.querySelector('.page'); return e.scrollHeight - e.clientHeight; });
  if (over > 0) console.log(lang, 'overflows by', over, 'px');
  await p.pdf({ path: `${dir}/rooster-1lapa-${lang}.pdf`, format: 'A4', printBackground: true, preferCSSPageSize: true });
  await p.screenshot({ path: `${dir}/preview/onepager-${lang}.png` });
  await p.close();
}
await b.close();
console.log('exported');
