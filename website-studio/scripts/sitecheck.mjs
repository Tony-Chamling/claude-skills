// website-studio quality gate
// Usage: node sitecheck.mjs <input.html | https://url>
// Loads the page in headless system Edge/Chrome and prints a PASS/WARN/FAIL
// table of ~18 quality checks (a11y, SEO/meta, links, focus, motion,
// skill conventions). Exit 0 = no FAILs, 1 = FAILs, 2 = could not run.
import puppeteer from 'puppeteer-core';
import { existsSync, statSync } from 'node:fs';
import { resolve, dirname, join } from 'node:path';
import { pathToFileURL } from 'node:url';

const input = process.argv[2];
if (!input) { console.error('usage: node sitecheck.mjs <input.html | https://url>'); process.exit(2); }

const EDGE = 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe';
const EDGE64 = 'C:/Program Files/Microsoft/Edge/Application/msedge.exe';
const CHROME = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const exe = [EDGE, EDGE64, CHROME].find(p => existsSync(p));
if (!exe) { console.error('No system Edge/Chrome found.'); process.exit(2); }

// WCAG 1.4.3 contrast minima; 2.5.8 target size; single-file page budget
const CONTRAST_NORMAL = 4.5, CONTRAST_LARGE = 3, TAP_MIN = 24;
const HTML_BUDGET_KB = 200, TITLE_RANGE = [10, 60], DESC_RANGE = [50, 160];

const isUrl = /^https?:\/\//i.test(input);
const fileDir = isUrl ? null : dirname(resolve(input));
const url = isUrl ? input : pathToFileURL(resolve(input)).href;

const results = [];
const add = (level, name, note = '') => results.push({ level, name, note });

const browser = await puppeteer.launch({ executablePath: exe, headless: true });
const page = await browser.newPage();
const consoleErrors = [];
page.on('console', m => { if (m.type() === 'error') consoleErrors.push(m.text()); });
page.on('pageerror', e => consoleErrors.push(String(e)));
await page.setViewport({ width: 1280, height: 900 });
await page.goto(url, { waitUntil: 'networkidle0' });

const d = await page.evaluate(({ CONTRAST_NORMAL, CONTRAST_LARGE, TAP_MIN }) => {
  const html = document.documentElement.outerHTML;
  // strip CSS comments so a mention in a comment can't satisfy a check
  const styleText = [...document.querySelectorAll('style')].map(s => s.textContent).join('\n')
    .replace(/\/\*[\s\S]*?\*\//g, '');

  // WCAG relative-luminance contrast
  const rgb = s => { const m = s.match(/rgba?\(([\d.]+)[, ]+([\d.]+)[, ]+([\d.]+)(?:[,/ ]+([\d.]+))?/); return m ? { r: +m[1], g: +m[2], b: +m[3], a: m[4] === undefined ? 1 : +m[4] } : null; };
  const lum = ({ r, g, b }) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const ratio = (c1, c2) => { const [hi, lo] = [lum(c1), lum(c2)].sort((x, y) => y - x); return (hi + 0.05) / (lo + 0.05); };
  // nearest ancestor with a solid background; page default = white
  const bgOf = el => { for (let e = el; e; e = e.parentElement) { const c = rgb(getComputedStyle(e).backgroundColor); if (c && c.a > 0.9) return c; } return { r: 255, g: 255, b: 255 }; };

  const contrastFails = [];
  for (const el of [...document.querySelectorAll('p,li,a,h1,h2,h3,h4,h5,h6,span,td,button,label')].slice(0, 300)) {
    const direct = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 2);
    if (!direct) continue;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const col = rgb(cs.color); if (!col) continue;
    const size = parseFloat(cs.fontSize), bold = +cs.fontWeight >= 700;
    const need = size >= 24 || (size >= 18.66 && bold) ? CONTRAST_LARGE : CONTRAST_NORMAL;
    const r = ratio(col, bgOf(el));
    if (r < need) contrastFails.push(`<${el.tagName.toLowerCase()}> "${el.textContent.trim().slice(0, 24)}" ${r.toFixed(2)}:1 (needs ${need}:1)`);
  }

  const tapFails = [];
  for (const el of document.querySelectorAll('a,button')) {
    const cs = getComputedStyle(el);
    if (cs.display === 'inline' || cs.display === 'none') continue; // inline text links are WCAG-exempt
    const b = el.getBoundingClientRect();
    if (b.width > 0 && (b.width < TAP_MIN || b.height < TAP_MIN)) tapFails.push(`<${el.tagName.toLowerCase()}> ${Math.round(b.width)}x${Math.round(b.height)}`);
  }

  const iconOnly = [...document.querySelectorAll('a,button')]
    .filter(el => !el.textContent.trim() && !el.getAttribute('aria-label') && el.children.length > 0)
    .map(el => el.outerHTML.slice(0, 60));

  const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].map(h => +h.tagName[1]);
  let headingSkip = '';
  for (let i = 1; i < hs.length; i++) if (hs[i] > hs[i - 1] + 1) headingSkip = `h${hs[i - 1]} followed by h${hs[i]}`;

  return {
    title: document.title || '',
    desc: document.querySelector('meta[name="description"]')?.content || '',
    viewport: !!document.querySelector('meta[name="viewport"]'),
    lang: document.documentElement.lang || '',
    favicon: !!document.querySelector('link[rel~="icon"]'),
    ogMissing: ['title', 'description', 'image'].filter(p => !document.querySelector(`meta[property="og:${p}"]`)),
    h1count: document.querySelectorAll('h1').length,
    headingSkip,
    imgsNoAlt: [...document.images].filter(i => i.getAttribute('alt') === null).map(i => i.getAttribute('src')),
    imgsNoDim: [...document.images].filter(i => !((i.getAttribute('width') && i.getAttribute('height')) || getComputedStyle(i).aspectRatio !== 'auto')).map(i => i.getAttribute('src')),
    contrastFails, tapFails, iconOnly,
    ids: [...document.querySelectorAll('[id]')].map(e => e.id),
    hrefs: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')),
    usesMotion: /transition|animation|@keyframes/.test(styleText),
    hasPRM: /prefers-reduced-motion/.test(styleText),
    outlineNone: /outline\s*:\s*(none|0)[^.]/.test(styleText),
    hasFocusStyle: /:focus(-visible)?[^{]*\{[^}]*(outline|box-shadow|border)/.test(styleText),
    hasMarkers: html.includes('══ SECTION:'),
    hasMap: html.includes('CONTENT MAP:'),
  };
}, { CONTRAST_NORMAL, CONTRAST_LARGE, TAP_MIN });
await browser.close();

// ---- node-side: internal links ----
const badLinks = [];
for (const href of d.hrefs) {
  if (href.startsWith('#')) {
    if (href.length > 1 && !d.ids.includes(href.slice(1))) badLinks.push(href);
  } else if (!/^[a-z][a-z0-9+.-]*:/i.test(href) && !href.startsWith('//') && fileDir) {
    const target = href.split('#')[0].split('?')[0];
    if (target && !existsSync(join(fileDir, target))) badLinks.push(href);
  }
}
if (isUrl) {
  for (const href of d.hrefs) {
    if (href.startsWith('/') && !href.startsWith('//')) {
      try { const r = await fetch(new URL(href, url), { method: 'HEAD' }); if (!r.ok) badLinks.push(`${href} (${r.status})`); }
      catch { badLinks.push(href); }
    }
  }
}

// ---- assemble the checks ----
if (!d.title) add('FAIL', 'title', 'missing');
else if (d.title.length < TITLE_RANGE[0] || d.title.length > TITLE_RANGE[1]) add('WARN', 'title', `${d.title.length} chars (aim ${TITLE_RANGE[0]}-${TITLE_RANGE[1]})`);
else add('PASS', 'title');
if (!d.desc) add('FAIL', 'meta description', 'missing');
else if (d.desc.length < DESC_RANGE[0] || d.desc.length > DESC_RANGE[1]) add('WARN', 'meta description', `${d.desc.length} chars (aim ${DESC_RANGE[0]}-${DESC_RANGE[1]})`);
else add('PASS', 'meta description');
add(d.viewport ? 'PASS' : 'FAIL', 'viewport meta');
add(d.lang ? 'PASS' : 'FAIL', 'html lang', d.lang);
add(d.favicon ? 'PASS' : 'WARN', 'favicon');
add(d.ogMissing.length ? 'WARN' : 'PASS', 'open graph', d.ogMissing.length ? `missing og:${d.ogMissing.join(', og:')}` : '');
add(d.h1count === 1 ? 'PASS' : 'FAIL', 'single h1', `${d.h1count} found`);
add(d.headingSkip ? 'FAIL' : 'PASS', 'heading order', d.headingSkip);
add(d.imgsNoAlt.length ? 'FAIL' : 'PASS', 'img alt', d.imgsNoAlt.join(', '));
add(d.imgsNoDim.length ? 'WARN' : 'PASS', 'img dimensions (CLS)', d.imgsNoDim.join(', '));
add(d.contrastFails.length ? 'FAIL' : 'PASS', 'contrast', d.contrastFails.slice(0, 5).join(' | '));
add(badLinks.length ? 'FAIL' : 'PASS', 'internal links', badLinks.join(', '));
add(consoleErrors.length ? 'FAIL' : 'PASS', 'console errors', consoleErrors.slice(0, 3).join(' | '));
add(d.outlineNone && !d.hasFocusStyle ? 'FAIL' : 'PASS', 'focus visible', d.outlineNone && !d.hasFocusStyle ? 'outline removed without :focus-visible replacement' : '');
add(d.usesMotion && !d.hasPRM ? 'FAIL' : 'PASS', 'reduced motion', d.usesMotion && !d.hasPRM ? 'animations without prefers-reduced-motion guard' : '');
add(d.iconOnly.length ? 'FAIL' : 'PASS', 'icon-only aria-label', d.iconOnly.slice(0, 3).join(' | '));
add(d.hasMarkers && d.hasMap ? 'PASS' : 'WARN', 'section markers + map', 'skill convention; donor pages predate it');
add(d.tapFails.length ? 'WARN' : 'PASS', 'tap targets ≥24px', d.tapFails.slice(0, 5).join(' | '));
if (!isUrl) {
  const kb = statSync(resolve(input)).size / 1024;
  add(kb > HTML_BUDGET_KB ? 'WARN' : 'PASS', 'html size budget', `${kb.toFixed(0)} KB (budget ${HTML_BUDGET_KB} KB)`);
}

const order = { FAIL: 0, WARN: 1, PASS: 2 };
results.sort((a, b) => order[a.level] - order[b.level]);
for (const r of results) console.log(`${r.level.padEnd(4)}  ${r.name}${r.note ? '  — ' + r.note : ''}`);
const fails = results.filter(r => r.level === 'FAIL').length;
const warns = results.filter(r => r.level === 'WARN').length;
console.log(`\nsitecheck: ${fails} FAIL, ${warns} WARN, ${results.length - fails - warns} PASS`);
process.exit(fails ? 1 : 0);
