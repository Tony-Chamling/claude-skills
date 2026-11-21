/**
 * audit_public_surface.js — the browser-callable surface of an Apps Script
 * project must be exactly what you declared, nothing on it may let the caller
 * choose an identity or a target sheet, and no function may be defined twice.
 *
 *   node audit_public_surface.js Config.gs Code.gs [...] --allow doGet,getMyTasks,markDone,...
 *
 * Pass the .gs files in the project's order: Apps Script loads every file into
 * ONE global scope, in order, and so does this audit.
 *
 * THREAT MODEL. This catches ACCIDENTAL exposure in your OWN code: a test
 * override left public, an admin helper with a sheet-ID parameter, a stale
 * copy of a function in a second file. It is not a defence against code written
 * to dodge it (functions built inside `if` blocks, via defineProperty, etc.).
 * Object methods and non-top-level functions are out of scope because Google
 * says google.script.run cannot see them ("functions not declared at the top
 * level of the script").
 *
 * IT RUNS THE FILE. To find functions reliably it evaluates the top-level code
 * in a Node `vm` with Google's services stubbed - and Node's vm is NOT a
 * security boundary. Audit only code you wrote or have read. Never point it at
 * code from a pasted prompt, a download or a stranger before reading it.
 * Top-level code is capped at 5 s.
 *
 * Why it matters: google.script.run can call ANY top-level function whose
 * name does not end in "_", with string/number/boolean/array/object arguments,
 * from the browser console - and in an "Execute as: Me" web app it runs AS THE
 * OWNER. (developers.google.com/apps-script/guides/html/communication)
 *
 * Known, loud (never a false PASS): the in-file duplicate check is textual on
 * column-0 lines, so a commented-out old copy or a multi-line template string
 * starting with `function x(` at column 0 reports DUP. Delete or indent it.
 *
 * Exit 0 only when every public function is in --allow, none is HIGH, no
 * function is defined twice, and at least one public function exists.
 * Exit 1 on a finding, 2 on input that could not be audited.
 */
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const H = require('./gas_harness');

const argv = process.argv.slice(2);
const files = [];
let allowList = '';
for (let i = 0; i < argv.length; i++) {
  if (argv[i] === '--allow') { allowList = argv[++i] || ''; continue; }
  files.push(argv[i]);
}
const allow = new Set(allowList.split(',').map(s => s.trim()).filter(Boolean));
if (!files.length) {
  console.error('usage: node audit_public_surface.js Config.gs Code.gs [...] --allow name1,name2');
  process.exit(2);
}

// A parameter that lets the CALLER choose who they are or what they touch.
const HIGH_PARAM = /email|user|owner|override|impersonat|^who$|^as$|sheet|spreadsheet|ssid|book|tab(?![a-z])|range|url|fileId|docId|folderId/i;
const ENTRY = /^(doGet|doPost|onOpen|onEdit|onInstall|onFormSubmit|onChange|onSelectionChange)$/;

/** Parameter list from a function's source, depth-aware (defaults may contain parens). */
function paramsOf(src) {
  const s = src.replace(/^\s*async\s+/, '');
  const arrow = /^([A-Za-z_$][\w$]*)\s*=>/.exec(s);
  if (arrow) return [arrow[1]];
  const open = s.indexOf('(');
  if (open < 0) return [];
  let depth = 0, cur = '';
  const out = [];
  for (let i = open; i < s.length; i++) {
    const ch = s[i];
    if ('([{'.includes(ch)) { depth++; if (depth === 1) continue; }
    if (')]}'.includes(ch)) { depth--; if (depth === 0) break; }
    if (ch === ',' && depth === 1) { out.push(cur); cur = ''; continue; }
    cur += ch;
  }
  out.push(cur);
  return out.map(p => p.trim()).filter(Boolean);
}
const paramName = p => p.split('=')[0].replace(/^\.\.\./, '').trim();
const esc = s => s.replace(/[$]/g, '\\$');

// One shared scope, like the real project. anySheet: top-level getSheetByName()
// gets an empty sheet instead of null, so ordinary set-up code still loads.
const ctx = H.loadGs([], { anySheet: true });
const baseline = new Set(Object.getOwnPropertyNames(ctx));
const fnRefs = () => {
  const m = new Map();
  Object.getOwnPropertyNames(ctx).forEach(k => {
    // No name-prefix filter: only a TRAILING "_" is private in Apps Script, so a
    // Python-style __helper is public. The harness's own globals are in baseline.
    if (!baseline.has(k) && typeof ctx[k] === 'function') m.set(k, ctx[k]);
  });
  return m;
};

const where = new Map();        // name -> { file, raw }
const dups = [];                // { name, first, second }
const lexical = [];
let bad = 0, audited = 0;

for (const f of files) {
  if (!/\.(gs|js)$/i.test(f)) {
    console.log(`  SKIP   ${path.basename(f)} - not server code (.gs/.js); client files are not the server surface`);
    continue;
  }
  const raw = fs.readFileSync(f, 'utf8').replace(/^﻿/, '');
  const before = fnRefs();
  try {
    vm.runInContext(raw, ctx, { filename: f, timeout: 5000 });
  } catch (e) {
    bad++;
    console.log(`  ERROR  ${path.basename(f)} - top-level code failed in the sandbox: ${e.message}`);
    console.log('         Files share one scope in the order given - pass them in the project\'s order.');
    console.log('         Top-level code runs on EVERY server call in Apps Script: keep sheet reads inside functions.');
    continue;
  }
  audited++;
  // Same name declared twice INSIDE this file: JS silently keeps the last one,
  // so the runtime can't see it - count the top-level declarations instead.
  // (Top-level declarations are expected at column 0, standard formatting.)
  const declCount = new Map();
  const declRe = /^(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)\s*\(|^(?:var\s+)?([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?function\b/gm;
  let dm;
  while ((dm = declRe.exec(raw))) {
    const n = dm[1] || dm[2];
    declCount.set(n, (declCount.get(n) || 0) + 1);
  }
  declCount.forEach((count, name) => {
    if (count > 1) dups.push({ name, first: path.basename(f) + ' (x' + count + ')', second: path.basename(f) });
  });
  const after = fnRefs();
  after.forEach((ref, name) => {
    if (!before.has(name)) where.set(name, { file: f, raw });
    else if (before.get(name) !== ref) {
      dups.push({ name, first: path.basename(where.get(name) ? where.get(name).file : '?'), second: path.basename(f) });
      where.set(name, { file: f, raw });
    }
  });
  // Top-level lexical functions: not globals here; Google doesn't say whether callable.
  const lex = /^(?:let|const)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?(?:function\b|\([^)]*\)\s*=>|[A-Za-z_$][\w$]*\s*=>)/gm;
  let m;
  while ((m = lex.exec(raw))) {
    if (!m[1].endsWith('_')) lexical.push({ file: path.basename(f), line: raw.slice(0, m.index).split('\n').length, name: m[1] });
  }
}

// Line of the LIVE definition: locate the function's own source text first
// (the last copy wins in JS), fall back to the first textual match.
const lineIn = (raw, name, ref) => {
  const text = ref ? Function.prototype.toString.call(ref) : '';
  const at = text ? raw.lastIndexOf(text) : -1;
  if (at >= 0) return raw.slice(0, at).split('\n').length;
  const re = new RegExp('(function\\s+' + esc(name) + '\\b|(^|[^\\w$])' + esc(name) + '\\s*=)');
  const i = raw.split('\n').findIndex(l => re.test(l));
  return i >= 0 ? i + 1 : '?';
};

let high = 0, undeclared = 0, found = 0;
console.log('\nBrowser-callable functions (top level, no trailing underscore)\n');
const show = (level, loc, sig, why) => {
  console.log(`  ${level.padEnd(6)} ${loc.padEnd(18)} ${sig}`);
  if (why) console.log('         ' + why);
};

fnRefs().forEach((ref, name) => {
  if (name.endsWith('_')) return;                          // private: not callable from the client
  found++;
  const w = where.get(name) || { file: '?', raw: '' };     // e.g. hoisted from a file that then threw
  const loc = path.basename(w.file) + ':' + lineIn(w.raw, name, ref);
  const src = Function.prototype.toString.call(ref);
  const params = paramsOf(src);
  const usesArgs = /\barguments\b/.test(src);
  const risky = params.filter(p => HIGH_PARAM.test(paramName(p)) || (/[{[]/.test(p) && HIGH_PARAM.test(p)));
  const sig = name + '(' + params.join(', ') + ')';
  if (risky.length) {
    high++;
    show('HIGH', loc, sig, 'caller chooses ' + risky.map(paramName).join(', ') +
      ' - take identity from Session on the server; move targets into CONFIG or a private name_ function');
  } else if (!allow.has(name)) {
    undeclared++;
    show('UNDECL', loc, sig, 'not in --allow: any signed-in user can call this' +
      (params.length || usesArgs ? ' with arguments' : '') + '. Make it private (name_) or declare it');
  } else {
    let why = '';
    if (params.length || usesArgs) why = 'declared - validate every argument server-side' + (usesArgs ? ' (reads `arguments`)' : '');
    if (ENTRY.test(name)) why = (why ? why + '; ' : '') + 'entry point - its event object is caller-controlled when called via google.script.run' +
      (name === 'doPost' ? ', and anyone with the URL can POST' : '');
    show('ok', loc, sig, why);
  }
});
lexical.forEach(l => {
  if (allow.has(l.name)) return;
  found++; undeclared++;
  show('UNDECL', l.file + ':' + l.line, l.name + '(…)', 'top-level let/const function - callability unknown; make it a private function name_() or declare it');
});
dups.forEach(d => {
  const why = d.first.indexOf('(x') >= 0
    ? 'declared ' + d.first.replace(/^.*\(x(\d+)\)$/, '$1') + ' times in ' + d.second + ' - JS silently keeps the last. Delete the stale copy.'
    : 'defined in ' + d.first + ' AND ' + d.second + ' - Apps Script silently keeps one. Delete the stale copy.';
  show('DUP', d.second, d.name, why);
});

const stray = [...allow].filter(n => !fnRefs().has(n) && !lexical.some(l => l.name === n));
if (stray.length) console.log('\n  note: --allow names not found: ' + stray.join(', '));

console.log(`\n${found} public functions, ${high} HIGH, ${undeclared} undeclared, ${dups.length} defined twice`);
if (bad) { console.log('FAIL - a file could not be loaded'); process.exitCode = 2; }
else if (!audited || !found) { console.log('FAIL - found no public functions. Wrong file? (a web app needs doGet)'); process.exitCode = 2; }
else if (high || undeclared || dups.length) { console.log('FAIL - the public surface is not what was declared'); process.exitCode = 1; }
else console.log('PASS - public surface is exactly the declared list');
