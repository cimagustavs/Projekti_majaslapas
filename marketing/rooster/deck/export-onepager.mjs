// Exports onepager.html (LV and EN) to A4 PDFs and PNG previews.
// Usage: node marketing/rooster/deck/export-onepager.mjs
import path from 'path';
import { execFileSync } from 'child_process';
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
for (const lang of ['lv', 'en']) {
  const p = await b.newPage({ viewport: { width: 794, height: 1123 }, deviceScaleFactor: 3 });
  await p.goto(`file://${dir}/onepager.html${lang === 'en' ? '?lang=en' : ''}`);
  await p.evaluate(() => document.fonts.ready);
  const over = await p.evaluate(() => { const e = document.querySelector('.page'); return e.scrollHeight - e.clientHeight; });
  if (over > 0) console.log(lang, 'overflows by', over, 'px');
  await p.screenshot({ path: `${dir}/preview/onepager-${lang}.png` });
  // flat image PDF: renders the same on iPhone, Android and desktop (no soft masks)
  execFileSync('python3', [`${dir}/../../flatten_pdf.py`, `${dir}/rooster-1lapa-${lang}.pdf`, '595.28', '841.89', `${dir}/preview/onepager-${lang}.png`], { stdio: 'inherit' });
  await p.close();
}
await b.close();
console.log('exported');
