// website-studio screenshot tool
// Usage: node screenshot.mjs <input.html | https://url> [outDir] [waitMs]
// Writes: full.png (1280px full page), <id>.png per [id] section, mobile.png (390px)
// Uses the system Edge/Chrome via puppeteer-core — no Chromium download.
// waitMs: extra settle time after load, for canvas/WebGL/animated pages (default 0).
import puppeteer from 'puppeteer-core';
import { existsSync, mkdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';

const [input, outDir = 'shots', waitMs = '0'] = process.argv.slice(2);
if (!input) { console.error('usage: node screenshot.mjs <input.html | https://url> [outDir] [waitMs]'); process.exit(1); }
const settle = Number(waitMs) || 0;

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const EDGE64 = 'C:/Program Files/Microsoft/Edge/Application/msedge.exe';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const exe = [EDGE, EDGE64, CHROME].find(p => existsSync(p));
if (!exe) { console.error('No system Edge/Chrome found — install one or set executablePath.'); process.exit(2); }

mkdirSync(outDir, { recursive: true });
const isUrl = /^https?:\/\//i.test(input);
const url = isUrl ? input : pathToFileURL(resolve(input)).href;
const browser = await puppeteer.launch({ executablePath: exe, headless: true });
const page = await browser.newPage();

// desktop full + per-section crops
await page.setViewport({ width: 1280, height: 900 });
await page.goto(url, { waitUntil: 'networkidle0' });
if (settle) await new Promise(r => setTimeout(r, settle));
// auto-scroll so reveal-on-scroll / lazy content actually triggers, then back to top
async function scrollThrough(p){
  await p.evaluate(async () => {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const step = Math.round(innerHeight * 0.6);
    for (let y = 0; y < document.body.scrollHeight; y += step) { window.scrollTo(0, y); await sleep(150); }
    window.scrollTo(0, document.body.scrollHeight); await sleep(700);   // dwell so bottom observers fire
  });
}
await scrollThrough(page);
await page.evaluate(() => window.scrollTo(0, 0));
await new Promise(r => setTimeout(r, 400));
await page.screenshot({ path: `${outDir}/full.png`, fullPage: true });

const ids = await page.$$eval('[id]', els => els.map(e => e.id).filter(Boolean));
let crops = 0;
for (const id of ids) {
  const el = await page.$(`[id="${id}"]`);
  if (el) { try { await el.screenshot({ path: `${outDir}/${id}.png` }); crops++; } catch {} }
}

// mobile full
await page.setViewport({ width: 390, height: 844 });
await page.reload({ waitUntil: 'networkidle0' });
if (settle) await new Promise(r => setTimeout(r, settle));
await scrollThrough(page);
await page.evaluate(() => window.scrollTo(0, 0));
await new Promise(r => setTimeout(r, 400));
await page.screenshot({ path: `${outDir}/mobile.png`, fullPage: true });

await browser.close();
console.log(`wrote ${outDir}/full.png, mobile.png, and ${crops} section crops`);
