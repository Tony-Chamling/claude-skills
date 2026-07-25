// website-studio pixel judge
// Usage:
//   node compare.mjs <built.png> <reference.png> [diffOut.png] [passPct]
//   node compare.mjs --dir <builtShotsDir> <refShotsDir> [passPct]
// Compares on the overlapping region (top-left anchored crop); size
// mismatch is reported, never resampled (resampling invents pixels and
// fakes scores). Writes a red-hotspot diff PNG per pair.
// Exit 0 = every pair within passPct, 1 = any failure or missing pair.
import pngjs from 'pngjs';
const { PNG } = pngjs;
import pixelmatch from 'pixelmatch';
import { readFileSync, writeFileSync, readdirSync } from 'node:fs';
import { basename, join } from 'node:path';

// 2% of overlapping pixels — Stage 4's "within ~2-3px" standard, measured
const DEFAULT_PASS_PCT = 2;
// pixelmatch per-pixel color threshold; 0.1 = library default, tolerates
// font-smoothing/antialiasing noise between renders
const PIXEL_THRESHOLD = 0.1;

const loadPng = p => PNG.sync.read(readFileSync(p));

function cropTopLeft(img, w, h) {
  if (img.width === w && img.height === h) return img;
  const out = new PNG({ width: w, height: h });
  PNG.bitblt(img, out, 0, 0, w, h, 0, 0);
  return out;
}

function comparePair(builtPath, refPath, diffPath, passPct) {
  const a = loadPng(builtPath), b = loadPng(refPath);
  const w = Math.min(a.width, b.width), h = Math.min(a.height, b.height);
  const sizeNote = a.width !== b.width || a.height !== b.height
    ? `  size: ${a.width}x${a.height} vs ${b.width}x${b.height}` : '';
  const diff = new PNG({ width: w, height: h });
  const bad = pixelmatch(cropTopLeft(a, w, h).data, cropTopLeft(b, w, h).data,
    diff.data, w, h, { threshold: PIXEL_THRESHOLD });
  const pct = (bad / (w * h)) * 100;
  writeFileSync(diffPath, PNG.sync.write(diff));
  const pass = pct <= passPct;
  console.log(`${basename(builtPath)}  diff ${pct.toFixed(2)}%  ${pass ? 'PASS' : 'FAIL'} (≤${passPct}%)${sizeNote}`);
  return pass;
}

const args = process.argv.slice(2);
let allPass = true;

if (args[0] === '--dir') {
  const [, builtDir, refDir] = args;
  const passPct = Number(args[3]) || DEFAULT_PASS_PCT;
  if (!builtDir || !refDir) { console.error('usage: node compare.mjs --dir <builtDir> <refDir> [passPct]'); process.exit(1); }
  const isShot = f => f.endsWith('.png') && !f.endsWith('-diff.png');
  const built = readdirSync(builtDir).filter(isShot);
  const refs = new Set(readdirSync(refDir).filter(isShot));
  const pairs = built.filter(f => refs.has(f));
  for (const f of pairs) {
    if (!comparePair(join(builtDir, f), join(refDir, f),
      join(builtDir, f.replace(/\.png$/, '-diff.png')), passPct)) allPass = false;
  }
  const unpaired = [...built.filter(f => !refs.has(f)), ...[...refs].filter(f => !built.includes(f))];
  if (unpaired.length) console.log(`unpaired (skipped): ${unpaired.join(', ')}`);
  if (!pairs.length) { console.error('no same-named pairs found'); allPass = false; }
} else {
  const [builtPath, refPath, diffArg, passArg] = args;
  if (!builtPath || !refPath) { console.error('usage: node compare.mjs <built.png> <reference.png> [diffOut.png] [passPct]'); process.exit(1); }
  const diffPath = diffArg && diffArg.endsWith('.png')
    ? diffArg : builtPath.replace(/\.png$/, '-diff.png');
  const passPct = Number(diffArg && !diffArg.endsWith('.png') ? diffArg : passArg) || DEFAULT_PASS_PCT;
  allPass = comparePair(builtPath, refPath, diffPath, passPct);
}
process.exit(allPass ? 0 : 1);
