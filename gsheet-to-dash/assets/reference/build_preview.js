/**
 * Dev harness — NOT shipped to doers.
 *
 * Emits preview.html: the real App.html driven by the real Code.gs, with
 * Google's services mocked in-browser and the live fixture behind them. This is
 * what makes L3 (real DOM, real clicks) possible without deploying.
 *
 *   node build_preview.js && open preview.html
 */
'use strict';
const fs = require('fs');
const path = require('path');

const HERE = __dirname;
const code = fs.readFileSync(path.join(HERE, 'Code.gs'), 'utf8');
const app = fs.readFileSync(path.join(HERE, 'App.html'), 'utf8');
const fixture = fs.readFileSync(path.join(HERE, 'fixture_master.json'), 'utf8');

// Pinned so the fixture's open rows (week of 2026-09-07) are "today".
const FIXED = 'new RealDate(2026, 8, 7, 9, 30, 0).getTime()';
const WHO = process.argv[2] || 'it.executive@example.com';

const shim = `
<script>
(function () {
  var RealDate = Date;
  var FIXED = ${FIXED};
  function Fake(a,b,c,d,e,f,g){
    switch(arguments.length){
      case 0: return new RealDate(FIXED);
      case 1: return new RealDate(a);
      case 2: return new RealDate(a,b);
      case 3: return new RealDate(a,b,c);
      case 4: return new RealDate(a,b,c,d);
      case 5: return new RealDate(a,b,c,d,e);
      case 6: return new RealDate(a,b,c,d,e,f);
      default: return new RealDate(a,b,c,d,e,f,g);
    }
  }
  Fake.prototype = RealDate.prototype;
  Fake.now = function(){ return FIXED; };
  Fake.parse = RealDate.parse; Fake.UTC = RealDate.UTC;
  window.__RealDate = RealDate;
  Date = Fake;

  var RAW = ${fixture};
  function revive(row){
    return row.map(function(v){
      if (v && typeof v === 'object' && v.__date__) return new RealDate(v.__date__);
      return v === null ? '' : v;
    });
  }
  var MASTER = [['Owner','Email of Person Accountable','Department','Task ID','Freq',
                 'Task','Planned','Actual','Status']].concat(RAW.map(revive));
  var DOERS = [['','Department','Email Address'],
    ['Vivek Agarwal','Accounts','vivekagarwal@example.com'],
    ['IT Admin','IT','it.executive@example.com'],
    ['Account Executive','Accounts','accounts.executive@example.com'],
    ['Legal Executive','Legal','legal.executive@example.com'],
    ['PC','Admin','pc@example.com']];

  function mkSheet(name, data){
    var sh = {
      name: name, data: data,
      getLastRow: function(){ return data.length; },
      setFrozenRows: function(){ return sh; },
      clear: function(){ data.length = 0; return sh; },
      getDataRange: function(){ return sh.getRange(1,1,data.length,(data[0]||[]).length); },
      appendRow: function(r){ data.push(r.slice()); },
      getRange: function(row,col,nR,nC){
        nR = nR || 1; nC = nC || 1;
        return {
          getValues: function(){
            var out=[];
            for (var i=0;i<nR;i++){
              var src = data[row-1+i] || [], line=[];
              for (var j=0;j<nC;j++){ var v=src[col-1+j]; line.push(v===undefined?'':v); }
              out.push(line);
            }
            return out;
          },
          setValues: function(vals){
            for (var i=0;i<vals.length;i++){
              var r = row-1+i;
              if (!data[r]) data[r]=[];
              for (var j=0;j<vals[i].length;j++) data[r][col-1+j]=vals[i][j];
            }
            return this;
          },
          setValue: function(v){ return this.setValues([[v]]); }
        };
      }
    };
    return sh;
  }

  var SHEETS = { 'Master': mkSheet('Master', MASTER), 'Doer List': mkSheet('Doer List', DOERS) };
  window.__SHEETS = SHEETS;

  window.SpreadsheetApp = { openById: function(){ return {
    getSheetByName: function(n){ return SHEETS[n] || null; },
    insertSheet: function(n){ SHEETS[n] = mkSheet(n, []); return SHEETS[n]; }
  };}};
  window.Session = { getActiveUser: function(){ return { getEmail: function(){ return ${JSON.stringify(WHO)}; } }; } };
  window.LockService = { getScriptLock: function(){ return { waitLock:function(){}, releaseLock:function(){} }; } };
  function pad(n){ return (n<10?'0':'')+n; }
  window.Utilities = { formatDate: function(d){
    return d.getFullYear()+'-'+pad(d.getMonth()+1)+'-'+pad(d.getDate());
  }};
  window.HtmlService = { createTemplateFromFile:function(){return{evaluate:function(){return{};}};} };
  window.ScriptApp = { getProjectTriggers:function(){return [];}, newTrigger:function(){return {};} };
})();
</script>
<script>
${code}
</script>
<script>
/* google.script.run shim — async, like the real thing, so optimistic UI is
   exercised exactly as it will be in production. */
(function () {
  function make(ok, bad) {
    var api = {};
    ['getMyTasks','markDone','markException','undoDone','computeScores'].forEach(function (fn) {
      api[fn] = function () {
        var args = Array.prototype.slice.call(arguments);
        setTimeout(function () {
          try { var r = window[fn].apply(null, args); if (ok) ok(r); }
          catch (e) { if (bad) bad(e); else throw e; }
        }, window.__LAG || 60);
      };
    });
    api.withSuccessHandler = function (f) { return make(f, bad); };
    api.withFailureHandler = function (f) { return make(ok, f); };
    return api;
  }
  window.google = { script: { run: make(null, null) } };
})();
</script>
`;

fs.writeFileSync(path.join(HERE, 'preview.html'), shim + '\n' + app, 'utf8');
console.log('preview.html written — acting as ' + WHO);
