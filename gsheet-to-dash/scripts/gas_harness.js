/**
 * gas_harness.js — run real Apps Script source (.gs) in Node with Google's
 * services mocked. No deploy, no network. Generalised from the VKSG Checklist
 * build, where it caught every server defect before a real sheet was touched.
 *
 *   const H = require('./gas_harness');
 *   const ctx = H.loadGs(['path/to/Code.gs'], {
 *     now:   [2026, 8, 7, 9, 30],          // pinned clock, LOCAL parts (month 0-based)
 *     email: 'asha@example.com',           // Session.getActiveUser().getEmail()
 *     tz:    'Asia/Kolkata',               // Session.getScriptTimeZone()
 *     lockOkFor: undefined,                // N => lock grants N times, then refuses (busy)
 *     sheets: D => ({ Master: [[...header], [..row]], 'Doer List': [...] }),
 *     pad:   { Master: 5000 },             // formatted-but-empty rows inflating getLastRow()
 *     transform: src => src                // mutate the source (negative controls)
 *   });
 *   ctx.getMyTasks();  ctx.__sheets.Master.data;  new ctx.__Date(2026, 8, 7)
 *
 * The six things a naive mock gets wrong — each one hid a real bug once:
 *   1. Dates must come from the SANDBOX realm, or `x instanceof Date` is false
 *      inside the .gs code and every date gate silently skips.  -> sheets(D)
 *   2. Format dates from LOCAL parts. toISOString() is UTC and turns IST
 *      midnight into the previous day — every date assertion off by one.
 *   3. A lock that never refuses is decorative: the `busy` branch never runs.
 *   4. A sheet's GRID is not its content. New tabs are 1000 rows tall and
 *      writing past the grid throws; getLastRow() is inflated by stray
 *      formatting (50,500 reported vs 12,266 real on the VKSG live sheet).
 *   5. openById(null) must THROW, as real Apps Script does — a mock that
 *      shrugs hides default-parameter bugs.
 *   6. Arrays/objects returned from the sandbox have the SANDBOX's prototypes,
 *      so assert.deepStrictEqual(vmArray, ['a']) fails on identical contents.
 *      Wrap with Array.from(...) or compare JSON.stringify(...).
 *
 * Stricter than a naive mock, on purpose (a forgiving mock gives false PASSes):
 *   - setValues() throws when the data's shape differs from the range's.
 *   - getRange() throws on a row/column count below 1 or a non-integer.
 *   - waitLock() throws without a numeric timeout.
 *   - formatDate() throws on any pattern letter it does not implement
 *     (implemented: yyyy yy MMM MM M dd d EEE HH H hh h mm ss a, 'literal').
 *   - toClient(x) mimics google.script.run: a Date or function inside a
 *     payload throws, because the real call fails on them.
 *   - CacheService / PropertiesService really store values, with Google's
 *     size limits (cache 100 KB/value, properties 9 KB/value).
 * Still NOT modelled - prove these on real Apps Script (L4):
 *   - Cache expiry (TTL) - a cached value never expires here.
 *   - formatDate ignores its tz argument and uses this machine's zone.
 *   - Single-threaded: a lock taken AFTER a read can't be caught here.
 *   - Real Sheets strips a leading ' on read and auto-parses date strings.
 */
'use strict';
const fs = require('fs');
const vm = require('vm');

const pad2 = n => (n < 10 ? '0' : '') + n;
const MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

const DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const TOKENS = {
  yyyy: d => String(d.getFullYear()), yy: d => String(d.getFullYear()).slice(-2),
  MMM: d => MON[d.getMonth()], MM: d => pad2(d.getMonth() + 1), M: d => String(d.getMonth() + 1),
  dd: d => pad2(d.getDate()), d: d => String(d.getDate()), EEE: d => DAY[d.getDay()],
  HH: d => pad2(d.getHours()), H: d => String(d.getHours()),
  hh: d => pad2(d.getHours() % 12 || 12), h: d => String(d.getHours() % 12 || 12),
  mm: d => pad2(d.getMinutes()), ss: d => pad2(d.getSeconds()), a: d => (d.getHours() < 12 ? 'AM' : 'PM')
};
// A whole run of one letter is one token ("MMMM" is NOT "MMM"+"M"), so an
// unimplemented length throws instead of silently mis-formatting.
const TOKEN_RE = /'[^']*'|([A-Za-z])\1*/g;

/** Utilities.formatDate stand-in: local parts only (see rule 2). 'quoted' text is literal. */
function formatDate(d, tz, fmt) {
  if (!(d && typeof d.getFullYear === 'function')) {
    throw new Error('formatDate: not a Date (' + typeof d + ') - real Apps Script throws too');
  }
  return String(fmt).replace(TOKEN_RE, t => {
    if (t[0] === "'") return t.length === 2 ? "'" : t.slice(1, -1);
    if (TOKENS[t]) return TOKENS[t](d);
    throw new Error('harness formatDate: pattern letter "' + t + '" in "' + fmt + '" is not implemented - extend TOKENS');
  });
}

/** "A1" / "B2:D9" -> [row, col, nRows, nCols]. */
function a1(ref) {
  const m = /^([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$/i.exec(String(ref).trim());
  if (!m) throw new Error('getRange: A1 notation "' + ref + '" not understood by the harness');
  const col = s => s.toUpperCase().split('').reduce((n, c) => n * 26 + c.charCodeAt(0) - 64, 0);
  const r1 = +m[2], c1 = col(m[1]);
  const r2 = m[4] ? +m[4] : r1, c2 = m[3] ? col(m[3]) : c1;
  return [Math.min(r1, r2), Math.min(c1, c2), Math.abs(r2 - r1) + 1, Math.abs(c2 - c1) + 1];
}

function makeSheet(name, rows, padRows) {
  const data = (rows || []).map(r => r.slice());
  const pad = padRows || 0;
  let maxRows = Math.max(1000, data.length + pad);
  const sheet = {
    name, data, writes: [], reads: [],
    getName: () => name,
    getMaxRows: () => maxRows,
    insertRowsAfter: (after, n) => { maxRows += n; return sheet; },
    // Inflated exactly like a real sheet with formatting below the data.
    getLastRow: () => (data.length ? data.length + pad : 0),
    getLastColumn: () => data.reduce((m, r) => Math.max(m, r.length), 0),
    setFrozenRows: () => sheet,
    clear: () => { data.length = 0; return sheet; },
    getDataRange: () => sheet.getRange(1, 1, Math.max(1, data.length), Math.max(1, sheet.getLastColumn())),
    appendRow(r) { data.push(r.slice()); return sheet; },
    deleteRow(n) { data.splice(n - 1, 1); return sheet; },
    deleteRows(n, count) { data.splice(n - 1, count); return sheet; },
    insertRowAfter(n) { data.splice(n, 0, []); maxRows += 1; return sheet; },
    insertRowBefore(n) { data.splice(n - 1, 0, []); maxRows += 1; return sheet; },
    getRange(row, col, nRows = 1, nCols = 1) {
      if (typeof row === 'string' && col === undefined) { [row, col, nRows, nCols] = a1(row); }
      [['row', row], ['column', col]].forEach(([k, v]) => {
        if (typeof v !== 'number' || v < 1 || Math.floor(v) !== v) {
          throw new Error('getRange: bad ' + k + ' ' + JSON.stringify(v));
        }
      });
      if (!(Number.isInteger(nRows) && nRows >= 1)) throw new Error('The number of rows in the range must be at least 1.');
      if (!(Number.isInteger(nCols) && nCols >= 1)) throw new Error('The number of columns in the range must be at least 1.');
      return {
        getValues() {
          sheet.reads.push({ row, col, nRows, nCols });
          const out = [];
          for (let i = 0; i < nRows; i++) {
            const src = data[row - 1 + i] || [];
            const line = [];
            for (let j = 0; j < nCols; j++) {
              const v = src[col - 1 + j];
              line.push(v === undefined || v === null ? '' : v);
            }
            out.push(line);
          }
          return out;
        },
        getValue() { return this.getValues()[0][0]; },
        setValues(vals) {
          if (!Array.isArray(vals) || vals.length !== nRows || vals.some(r => !Array.isArray(r) || r.length !== nCols)) {
            const got = Array.isArray(vals) ? vals.length + 'x' + (Array.isArray(vals[0]) ? vals[0].length : '?') : typeof vals;
            throw new Error('The data does not match the range: data is ' + got + ', range is ' + nRows + 'x' + nCols + '.');
          }
          if (row + vals.length - 1 > maxRows) {
            throw new Error('Range exceeds grid: grid is ' + maxRows +
                            ' rows, tried to write to row ' + (row + vals.length - 1));
          }
          for (let i = 0; i < vals.length; i++) {
            const r = row - 1 + i;
            while (data.length <= r) data.push([]);
            for (let j = 0; j < vals[i].length; j++) data[r][col - 1 + j] = vals[i][j];
          }
          sheet.writes.push({ row, col, vals });
          return this;
        },
        setValue(v) { return this.setValues([[v]]); },
        clearContent() {
          for (let i = 0; i < nRows; i++) {
            const r = data[row - 1 + i];
            if (r) for (let j = 0; j < nCols; j++) r[col - 1 + j] = '';
          }
          sheet.writes.push({ row, col, vals: 'clearContent' });
          return this;
        },
        setNumberFormat() { return this; },
        setFontWeight() { return this; },
        setBackground() { return this; },
        getRow: () => row, getColumn: () => col,
        getNumRows: () => nRows, getNumColumns: () => nCols
      };
    }
  };
  return sheet;
}

function loadGs(files, opts = {}) {
  const ctx = { console };
  vm.createContext(ctx);
  const RealDate = vm.runInContext('Date', ctx);

  // Pin the clock. Fake.prototype === Real.prototype keeps instanceof working.
  if (opts.now) {
    const fixed = new RealDate(...opts.now).getTime();
    vm.runInContext(`(function () {
      var Real = Date, FIXED = ${fixed};
      function Fake(a, b, c, d, e, f, g) {
        switch (arguments.length) {
          case 0: return new Real(FIXED);
          case 1: return new Real(a);
          case 2: return new Real(a, b);
          case 3: return new Real(a, b, c);
          case 4: return new Real(a, b, c, d);
          case 5: return new Real(a, b, c, d, e);
          case 6: return new Real(a, b, c, d, e, f);
          default: return new Real(a, b, c, d, e, f, g);
        }
      }
      Fake.prototype = Real.prototype;
      Fake.now = function () { return FIXED; };
      Fake.parse = Real.parse; Fake.UTC = Real.UTC;
      Date = Fake;
    })();`, ctx);
  }

  const built = opts.sheets ? opts.sheets(RealDate) : {};
  const pads = opts.pad || {};
  const sheets = {};
  Object.keys(built).forEach(n => { sheets[n] = makeSheet(n, built[n], pads[n]); });

  const book = {
    // anySheet: an unknown tab comes back empty instead of null (the audit uses
    // this so ordinary top-level set-up code loads).
    getSheetByName: n => sheets[n] || (opts.anySheet ? (sheets[n] = makeSheet(n, [])) : null),
    getUrl: () => 'https://docs.google.com/spreadsheets/d/MOCK_SHEET/edit',
    insertSheet(n) { sheets[n] = makeSheet(n, []); return sheets[n]; },
    getSheets: () => Object.values(sheets),
    getId: () => 'MOCK_SHEET'
  };

  const sent = [];
  const logs = [];
  Object.assign(ctx, {
    Session: {
      getActiveUser: () => ({ getEmail: () => (opts.email === undefined ? '' : opts.email) }),
      getEffectiveUser: () => ({ getEmail: () => opts.owner || 'owner@example.com' }),
      getScriptTimeZone: () => opts.tz || 'Asia/Kolkata'
    },
    Logger: { log(m) { logs.push(String(m)); } },
    SpreadsheetApp: {
      openById(id) {
        if (!id || typeof id !== 'string') {
          throw new Error('Invalid argument: id (got ' + JSON.stringify(id) + ')');
        }
        return book;
      },
      getActiveSpreadsheet: () => book,
      getActive: () => book,
      flush() {}
    },
    LockService: {
      getDocumentLock: () => ctx.LockService.getScriptLock(),
      getUserLock: () => ctx.LockService.getScriptLock(),
      getScriptLock: () => ({
        waitLock(ms) {
          if (typeof ms !== 'number') throw new Error('waitLock(timeoutInMillis): timeout is required');
          if (opts.lockOkFor === undefined) return;
          ctx.__lockCalls = (ctx.__lockCalls || 0);
          if (ctx.__lockCalls++ >= opts.lockOkFor) {
            throw new Error('Could not obtain lock after 20000ms.');
          }
        },
        tryLock(ms) {
          try { this.waitLock(typeof ms === 'number' ? ms : 0); return true; } catch (e) { return false; }
        },
        releaseLock() { ctx.__released = (ctx.__released || 0) + 1; }
      })
    },
    Utilities: {
      formatDate, sleep() {},
      getUuid: () => 'uuid-' + (ctx.__uuid = (ctx.__uuid || 0) + 1)
    },
    // Real, in-memory stores - a stub that never holds a value hides the
    // stale-cache bug (write path forgets cache.remove, test still passes).
    // Limits as documented by Google: cache 100 KB per value, key <= 250
    // chars; properties 9 KB per value. Expiry (TTL) is NOT modelled.
    CacheService: (() => {
      const store = () => {
        const m = new Map();
        const put = (k, v) => {
          const s = String(v);
          if (String(k).length > 250) throw new Error('Cache key longer than 250 characters');
          if (Buffer.byteLength(s, 'utf8') > 100 * 1024) throw new Error('Argument too large: value (cache values max 100 KB)');
          m.set(String(k), s);
        };
        return {
          get: k => (m.has(String(k)) ? m.get(String(k)) : null),
          getAll: ks => { const o = {}; ks.forEach(k => { if (m.has(String(k))) o[k] = m.get(String(k)); }); return o; },
          put, putAll: o => Object.keys(o).forEach(k => put(k, o[k])),
          remove: k => { m.delete(String(k)); }, removeAll: ks => ks.forEach(k => m.delete(String(k)))
        };
      };
      const script = store(), doc = store(), users = new Map();
      return {
        getScriptCache: () => script, getDocumentCache: () => doc,
        getUserCache: () => { const u = String(opts.email || ''); if (!users.has(u)) users.set(u, store()); return users.get(u); }
      };
    })(),
    PropertiesService: (() => {
      const store = () => {
        const m = new Map();
        const set = (k, v) => {
          const s = String(v);
          if (Buffer.byteLength(s, 'utf8') > 9 * 1024) throw new Error('Argument too large: value (property values max 9 KB)');
          m.set(String(k), s);
        };
        const api = {
          getProperty: k => (m.has(String(k)) ? m.get(String(k)) : null),
          setProperty: (k, v) => { set(k, v); return api; },
          getProperties: () => Object.fromEntries(m),
          setProperties: o => { Object.keys(o).forEach(k => set(k, o[k])); return api; },
          deleteProperty: k => { m.delete(String(k)); return api; },
          getKeys: () => Array.from(m.keys())
        };
        return api;
      };
      const script = store(), doc = store(), users = new Map();
      return {
        getScriptProperties: () => script, getDocumentProperties: () => doc,
        getUserProperties: () => { const u = String(opts.email || ''); if (!users.has(u)) users.set(u, store()); return users.get(u); }
      };
    })(),
    // Any notification in a test is recorded, never sent.
    MailApp: { sendEmail() { sent.push(Array.from(arguments)); } },
    GmailApp: { sendEmail() { sent.push(Array.from(arguments)); } },
    UrlFetchApp: { fetch() { throw new Error('UrlFetchApp called in a test - no network here'); } },
    ScriptApp: { getProjectTriggers: () => [], newTrigger: () => ({}), deleteTrigger() {} },
    HtmlService: (() => {
      const out = () => {
        const o = {
          evaluate: () => o, setTitle: () => o, addMetaTag: () => o, setXFrameOptionsMode: () => o,
          setSandboxMode: () => o, getContent: () => '', append: () => o
        };
        return o;
      };
      return {
        createTemplateFromFile: out, createHtmlOutputFromFile: out, createHtmlOutput: out,
        XFrameOptionsMode: { ALLOWALL: 'ALLOWALL', DEFAULT: 'DEFAULT' },
        SandboxMode: { IFRAME: 'IFRAME' }
      };
    })()
  });

  const list = Array.isArray(files) ? files : [files];
  list.forEach(f => {
    let src = fs.readFileSync(f, 'utf8').replace(/^﻿/, '');
    if (opts.transform) src = opts.transform(src, f);
    vm.runInContext(src, ctx, { filename: f });
  });

  ctx.__sheets = sheets;
  ctx.__Date = RealDate;
  ctx.__sent = sent;
  ctx.__logs = logs;
  return ctx;
}

/**
 * What google.script.run would deliver to the page. Legal: primitives, null,
 * and arrays/plain objects made of them. A Date or function inside the payload
 * makes the real call fail, so this throws - format dates as strings on the
 * server. undefined is not fatal: in arrays it arrives as null, as an object
 * field it is dropped, as the whole return it arrives as null.
 * Returns a plain Node-realm copy.
 */
function toClient(value, where) {
  const at = where || 'payload';
  const walk = (v, p) => {
    if (v === null || v === undefined) return null;
    const t = typeof v;
    if (t === 'string' || t === 'number' || t === 'boolean') return v;
    if (t === 'function') throw new Error('function at ' + p + ' - google.script.run cannot carry it');
    if (Object.prototype.toString.call(v) === '[object Date]') {
      throw new Error('Date at ' + p + ' - google.script.run fails on Dates; return a formatted string');
    }
    if (Array.isArray(v)) return Array.from(v, (x, i) => walk(x, p + '[' + i + ']'));
    const out = {};
    Object.keys(v).forEach(k => { if (v[k] !== undefined) out[k] = walk(v[k], p + '.' + k); });
    return out;
  };
  return walk(value, at);
}

/** Minimal check runner. summary() exits 1 on any failure. */
function runner(title) {
  let pass = 0, fail = 0;
  const failed = [];
  if (title) console.log('\n' + title + '\n');
  return {
    check(id, what, fn) {
      try { fn(); pass++; console.log('  PASS  ' + id + '  ' + what); }
      catch (e) {
        fail++; failed.push(id);
        console.log('  FAIL  ' + id + '  ' + what + '\n        ' + String(e.message).split('\n')[0]);
      }
    },
    results: () => ({ pass, fail, failed }),
    summary() {
      console.log('\n' + pass + ' passed, ' + fail + ' failed');
      if (fail) process.exitCode = 1;
      return { pass, fail, failed };
    }
  };
}

module.exports = { loadGs, makeSheet, formatDate, toClient, runner };
