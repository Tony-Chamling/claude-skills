# Forms — schema-first, blur-timed, accessible

Companion to `ux-functionality.md`. Applies to every screen where someone types or
picks something. Vanilla JS and GAS — no React, no npm, no dependency.

Distilled from the ideas worth keeping in Zod (schema-first), React Hook Form
(validation timing), and Radix/shadcn (keyboard + ARIA floor). None of those run in
Tony's stacks; the principles below do.

---

## 1. Write the field rules exactly once

The rules for a field — label, required, format, limits, the hint shown when it's
wrong — live in **one object**, and everything else is derived from it. Never restate a
rule in the HTML, in the client check, and again on the server: they drift, and the
drift is silent.

```js
// The ONLY place field rules are written.
// In GAS put this in a .gs file so the server can read it too (see §6).
const FIELDS = {
  invoiceNo: { label: 'Invoice no',   required: true,  max: 32 },
  invoiceDt: { label: 'Invoice date', required: true,  kind: 'date' },
  gstin:     { label: 'GSTIN',        required: false,
               pattern: '^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$',
               hint: '15 characters, like 27AAAPA1234A1Z5' },
  total:     { label: 'Grand total',  required: true,  kind: 'number', min: 0 }
};

// Returns { ok, errors: { fieldName: 'message' } }. Pure — no DOM, no network.
function validate(data, fields) {
  const errors = {};
  for (const [name, f] of Object.entries(fields)) {
    const v = (data[name] ?? '').toString().trim();
    if (!v) { if (f.required) errors[name] = `${f.label} is required`; continue; }
    if (f.max && v.length > f.max)
      errors[name] = `${f.label} must be ${f.max} characters or fewer`;
    else if (f.kind === 'number' && isNaN(Number(v)))
      errors[name] = `${f.label} must be a number`;
    else if (f.kind === 'number' && f.min != null && Number(v) < f.min)
      errors[name] = `${f.label} cannot be below ${f.min}`;
    else if (f.kind === 'date' && isNaN(Date.parse(v)))
      errors[name] = `${f.label} must be a real date`;
    else if (f.pattern && !new RegExp(f.pattern).test(v))
      errors[name] = `${f.label} doesn't look right — ${f.hint}`;
  }
  return { ok: Object.keys(errors).length === 0, errors };
}
```

**Patterns are stored as strings, not `RegExp` literals.** A schema that must survive
`JSON.stringify` (§6) cannot hold functions or regex objects. Build with `new RegExp()`
at the point of use.

---

## 2. Validation timing — the single rule that decides how a form feels

**Check a field when the user leaves it. After it has failed once, re-check on every
keystroke so the error clears the moment they fix it. Never check while they are typing
something for the first time.**

Validating on first keystroke means "Email is invalid" appears at `t`, `to`, `ton`. It
reads as nagging and it trains people to ignore the error area.

```js
function wireField(input) {
  const paint = () => showError(input, validate(readForm(), FIELDS).errors[input.name]);
  input.addEventListener('blur',  () => { input.dataset.touched = '1'; paint(); });
  input.addEventListener('input', () => { if (input.dataset.touched) paint(); });
}
```

| State | Meaning | Show errors? |
|---|---|---|
| pristine | never focused | No |
| touched | has been left once | Yes |
| submitted | Submit was pressed | Yes — all fields at once |

Server-side checks (is this invoice number already used?) are the exception: debounce
~400 ms after typing stops, and never block typing while one is in flight.

---

## 3. Where the error goes, and how it is worded

Error text sits **directly below its own field**. Not in an `alert()`, not a red banner
at the top of the page, not a toast. The user's eye is already at the field.

```html
<label for="gstin">GSTIN</label>
<input id="gstin" name="gstin" aria-describedby="gstin-hint gstin-error">
<p id="gstin-hint"  class="hint">15 characters, like 27AAAPA1234A1Z5</p>
<p id="gstin-error" class="error" role="alert"></p>
```

```js
function showError(input, msg) {
  input.setAttribute('aria-invalid', msg ? 'true' : 'false');
  document.getElementById(input.id + '-error').textContent = msg || '';  // textContent — security floor
}
```

`role="alert"` makes a screen reader announce the message when it appears.
`aria-describedby` ties both the hint and the error to the input so they are read as
part of the field, not as loose text.

**Wording.** Say what is wrong *and* what good looks like. Use the field's own label —
never "this field".

| Never | Instead |
|---|---|
| Invalid input | Invoice no is required |
| Error | GSTIN doesn't look right — 15 characters, like 27AAAPA1234A1Z5 |
| Please fill all required fields | 2 fields need fixing — the first is highlighted below |
| Wrong format | Invoice date must be a real date, like 23-07-2026 |

---

## 4. Submit

- **Never grey out Submit silently** (`ux-functionality.md` §3). Leave it enabled. On
  click, validate everything, paint every error, then **move focus to the first invalid
  field** — otherwise on a long form the user is staring at a screen with the problem
  scrolled off it.
- **Disable only while the request is actually in flight**, and restore on failure —
  otherwise one network blip leaves a permanently dead button.
- Never let a double-tap send twice. On a slow GAS round trip this is the single most
  common real-world bug.

```js
form.addEventListener('submit', e => {
  e.preventDefault();
  const { ok, errors } = validate(readForm(), FIELDS);
  Object.keys(FIELDS).forEach(n => showError(form[n], errors[n]));
  if (!ok) { form[Object.keys(errors)[0]].focus(); return; }

  if (btn.disabled) return;                       // double-submit guard
  btn.disabled = true; btn.textContent = 'Saving…';
  const done = ok => { btn.disabled = false; btn.textContent = 'Save'; if (ok) form.reset(); };

  google.script.run
    .withSuccessHandler(() => { clearDraft(); done(true);  toast('Saved'); })
    .withFailureHandler(err => { done(false); toast('Could not save — nothing was lost, try again'); })
    .saveInvoice(readForm());
});
```

---

## 5. Never lose what they typed

A phone form on a site connection is the worst place to lose ten fields of typing.
For any form with more than ~4 fields, autosave a draft on `input` (throttled), restore
it on load, clear it only after a confirmed success.

```js
const KEY = 'draft:invoice';
const saveDraft    = () => localStorage.setItem(KEY, JSON.stringify(readForm()));
const restoreDraft = () => Object.entries(JSON.parse(localStorage.getItem(KEY) || '{}'))
                             .forEach(([k, v]) => { if (form[k]) form[k].value = v; });
const clearDraft   = () => localStorage.removeItem(KEY);
```

Tell them it happened — a quiet "Draft restored" beats silently pre-filled fields they
don't remember typing.

---

## 6. GAS — one schema, validated on both sides

The client check is for speed and courtesy. **The server check is the real one** — a
client check is trivially bypassed and GAS endpoints are reachable directly.

Define `FIELDS` in a `.gs` file, then inject it into the page at serve time so both
sides run the *same* object:

```js
// Code.gs
function doGet() {
  return HtmlService.createTemplateFromFile('Index').evaluate();   // must be a template
}
function saveInvoice(data) {
  const { ok, errors } = validate(data, FIELDS);                   // same FIELDS, same validate
  if (!ok) throw new Error(Object.values(errors)[0]);              // reaches withFailureHandler
  SpreadsheetApp.getActive().getSheetByName('Invoices').appendRow([...]);
}
```

```html
<!-- Index.html -->
<script>
  const FIELDS = <?!= JSON.stringify(FIELDS) ?>;   // server object → client, one definition
</script>
```

Put `validate()` in a shared `.html` partial pulled into both via `include()`, or accept
the one duplication and keep the two copies byte-identical. `<?!= ?>` runs server-side
during `evaluate()`, which is why the schema must be plain JSON-safe data (§1).

---

## 7. Input plumbing — cheap attributes, large payoff

| Want | Attribute |
|---|---|
| Right phone keyboard | `type="tel" inputmode="numeric"` |
| Amounts with a decimal point | `inputmode="decimal"` |
| No iOS zoom on focus | `font-size: 16px` on the input |
| Browser autofill actually works | `autocomplete="name" \| "email" \| "tel" \| "street-address" \| "one-time-code"` |
| A real date picker on phones | `type="date"` — never hand-roll one |
| Paste a long invoice number cleanly | don't strip characters on `input`; normalise on `blur` |

---

## 8. Keyboard + ARIA floor for the six components you keep rebuilding

This is what shadcn/ui actually buys people, written out.

| Component | Must do |
|---|---|
| **Modal** | Focus moves inside on open; Tab cycles within it only; Escape closes; focus returns to the element that opened it; `role="dialog" aria-modal="true"` |
| **Dropdown / menu** | ↑ ↓ move, Enter selects, Escape closes and returns focus; `aria-expanded` on the trigger |
| **Toast** | `role="status"` — announces without stealing focus; stays ≥ 5 s if it carries an Undo |
| **Tabs** | ← → move between tabs; `role="tablist"`, `aria-selected`; only the active tab is in the tab order |
| **Accordion** | The header is a real `<button>` with `aria-expanded`; Enter and Space both toggle |
| **Date** | Use native `type="date"`. A hand-rolled picker is worse on a phone and unusable by keyboard |

Every interactive thing must be a real `<button>` or `<a>`. A `<div onclick>` cannot be
reached by keyboard and is invisible to screen readers.

---

## Mistakes → fixes

| Mistake | Fix |
|---|---|
| Rules written in HTML, client JS, and server | One `FIELDS` object, derive the rest (§1) |
| Errors shown on the first keystroke | Blur first, then live once touched (§2) |
| `alert('Invalid input')` | Message under the field, naming the field (§3) |
| Greyed-out Submit with no reason | Enabled; validate on click, focus first bad field (§4) |
| Submit disabled forever after a failed save | Restore in the failure handler too (§4) |
| Client-side validation only, on a GAS endpoint | Server check is the real one (§6) |
| Hand-rolled date picker | `type="date"` (§7) |
| `<div>` acting as a button | Real `<button>` (§8) |

---

## Verify list (run against the built form)

1. Type one character in an empty required field → **no** error appears yet.
2. Leave it empty and click away → error appears under that field, naming it.
3. Fix the field while it's errored → error clears as you type, without leaving.
4. Press Submit on an invalid form → every error painted, focus jumps to the first one.
5. Double-tap Submit on a valid form → exactly one row is written.
6. Kill the network, press Submit → button comes back, message says nothing was lost.
7. Fill half the form, reload → the entry is still there.
8. Tab through the whole form with the mouse untouched → every control reachable, focus
   always visible; Escape closes any modal.
9. Phone width (375 px) → correct keyboard per field, no zoom on focus.
