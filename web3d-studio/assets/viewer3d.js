/*
 * viewer3d.js — drop-in helper for <model-viewer> (web3d-studio skill)
 * No dependencies, no build step. Include AFTER the model-viewer module script.
 * It adds three things model-viewer leaves to you:
 *   1) named "looks" (presets)  2) swatch → material-variant wiring
 *   3) a graceful photo fallback when 3D can't run.
 *
 * Usage:
 *   Viewer3D.preset(el, 'studio-soft');
 *   Viewer3D.variants(el, {swatches: '#swatches', map: {Black:'Midnight', Bone:'Beach'}});
 *   Viewer3D.hotspot(el, {position:'0 0.05 0.05', normal:'0 1 0', text:'480 GSM fleece'});
 *   Viewer3D.fallback(el);   // reveal data-fallback / poster image if WebGL/model fails
 *   Viewer3D.auto();         // do all of the above from data-* attributes (see demo.html)
 */
(function (global) {
  'use strict';

  // ---- preset "looks": bundles of model-viewer attributes -----------------
  // All offline-safe: they use model-viewer's built-in neutral lighting (no HDR
  // file needed). presets.md documents the studio-HDR upgrade.
  var PRESETS = {
    'studio-soft': {           // clean product-photography look, gentle spin off
      'camera-controls': '', 'touch-action': 'pan-y',
      'shadow-intensity': '1', 'shadow-softness': '1',
      'tone-mapping': 'neutral', 'exposure': '1',
      'interaction-prompt': 'auto', 'min-field-of-view': '20deg'
    },
    'hero-turntable': {        // auto-spinning showcase for a hero section
      'camera-controls': '', 'touch-action': 'pan-y',
      'shadow-intensity': '1', 'shadow-softness': '1',
      'tone-mapping': 'neutral', 'exposure': '1.05',
      'auto-rotate': '', 'rotation-per-second': '22deg', 'auto-rotate-delay': '0',
      'interaction-prompt': 'none'
    },
    'flat-catalog': {          // fast, framed, no spin — for a product grid tile
      'camera-controls': '', 'disable-zoom': '', 'touch-action': 'pan-y',
      'shadow-intensity': '0.6', 'shadow-softness': '1',
      'tone-mapping': 'neutral', 'exposure': '1',
      'interaction-prompt': 'none'
    }
  };

  // every attribute any preset touches — cleared before applying so preset
  // swaps are clean (e.g. turntable → studio-soft removes auto-rotate).
  var MANAGED = ['camera-controls', 'touch-action', 'shadow-intensity', 'shadow-softness',
    'tone-mapping', 'exposure', 'interaction-prompt', 'min-field-of-view',
    'auto-rotate', 'rotation-per-second', 'auto-rotate-delay', 'disable-zoom'];

  function preset(el, name) {
    var p = PRESETS[name];
    if (!el || !p) { return; }
    MANAGED.forEach(function (k) { el.removeAttribute(k); });
    Object.keys(p).forEach(function (k) { el.setAttribute(k, p[k]); });
    return el;
  }

  // ---- swatch → material-variant wiring -----------------------------------
  // Works with any model carrying KHR_materials_variants. `map` translates your
  // label (e.g. "Black") to the model's variant name (e.g. "Midnight"); omit it
  // to use the model's own variant names directly.
  function variants(el, opts) {
    opts = opts || {};
    var map = opts.map || null;
    function toVariant(label) { return map && map[label] ? map[label] : label; }
    // model variant names can differ in case from your labels — match case-insensitively
    function resolve(want) {
      var avail = el.availableVariants || [];
      if (avail.indexOf(want) !== -1) { return want; }
      for (var i = 0; i < avail.length; i++) {
        if (String(avail[i]).toLowerCase() === String(want).toLowerCase()) { return avail[i]; }
      }
      return null;
    }

    // wire the swatch clicks IMMEDIATELY — clicking before the model is ready is
    // harmless (resolve() finds no variants yet), and waiting for the 'load' event
    // races a cache-fast load. Swatch elements must exist in the DOM at call time.
    var swatches = [];
    if (opts.swatches) {
      var root = typeof opts.swatches === 'string' ? document.querySelector(opts.swatches) : opts.swatches;
      if (root) { swatches = Array.prototype.slice.call(root.querySelectorAll('[data-variant]')); }
    }
    swatches.forEach(function (btn) {
      btn.addEventListener('click', function () {
        var match = resolve(toVariant(btn.getAttribute('data-variant')));
        if (match) { el.variantName = match; }
        swatches.forEach(function (b) { b.setAttribute('aria-pressed', b === btn ? 'true' : 'false'); });
        if (typeof opts.onchange === 'function') { opts.onchange(match || toVariant(btn.getAttribute('data-variant'))); }
      });
    });

    // announce readiness once, from whichever signal lands first: the 'load'
    // event OR polling el.loaded (survives event/listener races either way).
    var announced = false;
    function announce() {
      if (announced) { return; }
      announced = true;
      if (typeof opts.onready === 'function') { opts.onready(el.availableVariants || []); }
    }
    el.addEventListener('load', announce);
    (function poll(left) {
      if (announced) { return; }
      if (el.loaded) { announce(); return; }
      if (left > 0) { setTimeout(function () { poll(left - 1); }, 500); }
    })(40);
    return el;
  }

  // ---- hotspot / annotation -----------------------------------------------
  function hotspot(el, o) {
    if (!el || !o) { return; }
    var b = document.createElement('button');
    b.className = 'v3d-hotspot';
    b.setAttribute('slot', 'hotspot-' + (o.id || Math.random().toString(36).slice(2, 8)));
    b.setAttribute('data-position', o.position || '0 0 0');
    if (o.normal) { b.setAttribute('data-normal', o.normal); }
    b.setAttribute('data-visibility-attribute', 'visible');
    if (o.text) {
      var label = document.createElement('span');
      label.className = 'v3d-hotspot-label';
      label.textContent = o.text;              // textContent: never inject HTML from data
      b.appendChild(label);
    }
    el.appendChild(b);
    return b;
  }

  // ---- graceful fallback to a photo ---------------------------------------
  function hasWebGL() {
    try {
      var c = document.createElement('canvas');
      return !!(window.WebGLRenderingContext && (c.getContext('webgl') || c.getContext('experimental-webgl')));
    } catch (e) { return false; }
  }

  function showFallback(el, why) {
    var src = el.getAttribute('data-fallback') || el.getAttribute('poster');
    var wrap = document.createElement('div');
    wrap.className = 'v3d-fallback';
    if (src) {
      var img = document.createElement('img');
      img.alt = el.getAttribute('alt') || 'Product photo';
      img.src = src;
      wrap.appendChild(img);
    }
    var note = document.createElement('span');
    note.className = 'v3d-fallback-note';
    note.textContent = why || '3D view unavailable — showing the photo.';
    wrap.appendChild(note);
    el.parentNode.insertBefore(wrap, el);
    el.style.display = 'none';
  }

  function fallback(el, opts) {
    if (!el) { return; }
    opts = opts || {};
    var maxRetries = opts.retries == null ? 2 : opts.retries;   // transient blips (AV scan, flaky net) shouldn't kill the viewer
    var tries = 0;
    if (!hasWebGL()) { showFallback(el, '3D needs WebGL, which is off in this browser — showing the photo.'); return; }
    el.addEventListener('error', function () {
      if (tries < maxRetries) {
        tries++;
        var base = (el.getAttribute('src') || '').split('?')[0];
        setTimeout(function () { el.setAttribute('src', base + '?retry=' + Date.now()); }, 500 * tries);
        return;
      }
      showFallback(el, 'The 3D model could not load — showing the photo.');
    });
    return el;
  }

  // ---- auto-wire everything from data-* attributes ------------------------
  // <model-viewer data-preset="studio-soft" data-variants="#swatches" data-fallback="x.jpg">
  function auto(rootSel) {
    var root = rootSel ? document.querySelector(rootSel) : document;
    var els = root.querySelectorAll('model-viewer[data-preset], model-viewer[data-variants], model-viewer[data-fallback]');
    Array.prototype.forEach.call(els, function (el) {
      if (el.getAttribute('data-preset')) { preset(el, el.getAttribute('data-preset')); }
      if (el.getAttribute('data-variants')) {
        var m = null, raw = el.getAttribute('data-variant-map');
        if (raw) { try { m = JSON.parse(raw); } catch (e) { m = null; } }
        variants(el, {swatches: el.getAttribute('data-variants'), map: m});
      }
      fallback(el);
    });
  }

  global.Viewer3D = {preset: preset, variants: variants, hotspot: hotspot, fallback: fallback, showPhoto: showFallback, auto: auto, PRESETS: PRESETS};
})(window);
