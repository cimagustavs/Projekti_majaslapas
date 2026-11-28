// Exports deck.html (LV and EN) to 16:9 PDFs and one PNG preview per slide.
// Usage: node marketing/rooster/deck/export.mjs
import fs from 'fs';
import path from 'path';
import { execFileSync } from 'child_process';
import { createRequire } from 'module';
const { chromium } = createRequire(import.meta.url)('playwright');
const dir = path.dirname(new URL(import.meta.url).pathname);
fs.mkdirSync(`${dir}/preview`, { recursive: true });
const b = await chromium.launch({ executablePath: '/opt/pw-browsers/chromium' });
for (const lang of ['lv', 'en']) {
  const p = await b.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 2 });
  await p.goto(`file://${dir}/deck.html${lang === 'en' ? '?lang=en' : ''}`);
  await p.evaluate(() => document.fonts.ready);
  const n = await p.locator('.slide').count();
  const shots = [];
  for (let i = 0; i < n; i++) { const f = `${dir}/preview/${lang}-${i + 1}.png`; await p.locator('.slide').nth(i).screenshot({ path: f }); shots.push(f); }
  // flat image PDF: renders the same on iPhone, Android and desktop (no soft masks)
  execFileSync('python3', [`${dir}/../../flatten_pdf.py`, `${dir}/rooster-deck-${lang}.pdf`, '960', '540', ...shots], { stdio: 'inherit' });
  console.log(lang, n, 'slides');
  await p.close();
}
await b.close();
