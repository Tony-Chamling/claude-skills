---
name: gas-dashboard-builder
description: >
  Build a fully working interactive Google Apps Script (GAS) Web App dashboard
  bound to a Google Sheet. Use this skill whenever the user wants to visualize
  Google Sheets data as an interactive web dashboard, mentions Apps Script,
  asks for a "bound script dashboard", wants Google Charts + Bootstrap in GAS,
  or asks to turn a spreadsheet into a web app. Generates all four required
  files — Code.gs, Index.html, JavaScript.html, css.html — with server-side
  include(), data normalization, Google Charts visualizations, Bootstrap 5 UI,
  filter dropdowns, sortable tables, KPI cards, and step-by-step deployment
  instructions. Always trigger this skill for any Google Apps Script dashboard
  or Sheets-to-web-app request, even if the user only says "make a dashboard
  from my sheet."
---

# Google Apps Script Dashboard Builder

Generates a production-ready, interactive sales (or general) dashboard as a
GAS bound-script Web App. Output is four files ready to paste into the Apps
Script editor.

## Not this skill

Scope is the **read-only dashboard layer**. If the Sheet itself needs building
or maintaining, that's a different skill.

| The job | Use instead |
|---|---|
| A Sheet that *tracks* recurring tasks — checklists, registers, auto-reset tabs | `google-sheets-ops-tracker` |
| Click-by-click FMS build via the BMP Formulas menu | `fms-walkthrough` |
| A Word explainer about the process for staff or an auditor | `process-doc` |

---

## Key Design Decisions

| Concern | Choice |
|---|---|
| Charting library | **Google Charts** (`corechart` + `bar` packages) — no CDN auth needed inside GAS |
| UI framework | **Bootstrap 5** via CDN |
| Script binding | **Bound script** (File → Script editor from the Sheet) |
| Data flow | All aggregation server-side in `Code.gs`; client receives small JSON |
| File split | `Code.gs` · `Index.html` · `JavaScript.html` · `css.html` |
| Partial includes | `<?!= include('filename'); ?>` via `HtmlService` |

---

## Workflow

### Step 1 – Understand the Dataset

Before writing any code:

1. Ask for (or fetch) the spreadsheet. Look at column names, types, and row count.
2. Identify:
   - **Date column** – for trend chart x-axis
   - **Numeric columns** – revenue, units, cost, etc.
   - **Categorical columns** – region, rep, product, status, etc.
3. Choose charts based on data shape (see Chart Selection below).
4. Decide which categoricals become filter dropdowns.

If the sheet is not accessible, use the standard Google Sample – Sales Data
schema (`OrderDate | Region | Rep | Item | Units | UnitCost | Total`) and note
this in the output.

---

### Step 2 – Plan the Dashboard Layout

```
┌────────────────────────────────────────────────────┐
│  Navbar: title + "data as of" timestamp            │
├────────────────────────────────────────────────────┤
│  Filter bar: dropdowns + date range + Apply/Reset  │
├──────────┬──────────┬──────────┬───────────────────┤
│ KPI Card │ KPI Card │ KPI Card │ KPI Card          │
├──────────┴──────────┼──────────┴───────────────────┤
│  Combo/Line Chart   │  Pie / Donut Chart           │
│  (trend, 2/3 width) │  (composition, 1/3 width)   │
├─────────────────────┴──────────┬──────────────────┤
│  Horizontal Bar (top items)    │  Column (by rep) │
├────────────────────────────────┴──────────────────┤
│  Sortable + paginated detail table                │
└────────────────────────────────────────────────────┘
```

Adapt this grid to the actual columns present.

---

### Step 3 – Chart Selection Guide

| Data pattern | Chart type | Google Charts class |
|---|---|---|
| Metric over time | Combo (bars + line) | `ComboChart` |
| Part-of-whole (≤8 cats) | 3D Pie | `PieChart` |
| Ranked categories | Horizontal Bar | `BarChart` |
| Compare discrete groups | Column | `ColumnChart` |
| Two numeric dimensions | Scatter | `ScatterChart` |
| Cumulative over time | Stepped Area | `SteppedAreaChart` |

---

### Step 4 – Code.gs Requirements

Every `Code.gs` must include:

```javascript
// Entry point
function doGet() {
  return HtmlService
    .createTemplateFromFile('Index')
    .evaluate()
    .setTitle('Dashboard Title')
    .addMetaTag('viewport', 'width=device-width, initial-scale=1')
    .setXFrameOptionsMode(HtmlService.XFrameOptionsMode.ALLOWALL);
}

// Partial include helper
function include(filename) {
  return HtmlService.createHtmlOutputFromFile(filename).getContent();
}
```

**Data functions:**
- `getSalesData()` — reads raw sheet, returns `{ headers, rows, asOf }`
- `normalizeRow(obj)` — converts Sheets Date serials, numeric strings, booleans
- `getChartData()` — pre-aggregates everything; returns `{ kpis, charts…, rawRows, filters }`
- `getFilteredData(params)` — re-aggregates after applying filter params

**Normalization rules:**
- `instanceof Date` → `toISOString().split('T')[0]` (YYYY-MM-DD)
- `typeof 'number'` → keep as-is
- Numeric string (strip `$`, `,`, `%`, spaces) → `parseFloat`
- `'true'`/`'false'` strings → boolean
- Fallback → `String(val).trim()`

---

### Step 5 – Index.html Requirements

```html
<!DOCTYPE html>
<html>
<head>
  <!-- Bootstrap 5 CDN -->
  <!-- Bootstrap Icons CDN -->
  <!-- Google Charts loader -->
  <?!= include('css'); ?>
</head>
<body>
  <!-- Navbar -->
  <!-- Filter bar (dropdowns, date pickers, Apply/Reset) -->
  <!-- Loading overlay -->
  <!-- KPI cards row -->
  <!-- Chart rows -->
  <!-- Data table + pagination -->

  <!-- Bootstrap JS CDN -->
  <?!= include('JavaScript'); ?>
</body>
</html>
```

- Use `<?!= include('css'); ?>` and `<?!= include('JavaScript'); ?>` — NOT
  `<?= ?>` (force-prints output without escaping).
- The loading overlay must cover the full viewport until `getChartData()`
  resolves.

---

### Step 6 – JavaScript.html Requirements

Structure around a module pattern with these responsibilities:

| Function | Purpose |
|---|---|
| `google.charts.setOnLoadCallback` | Boot sequence — call `loadDashboard()` |
| `loadDashboard()` | `google.script.run.getChartData()` → `onDataLoaded()` |
| `onDataLoaded(data)` | Populate filters, render KPIs + all charts + table |
| `applyFilters()` | Read filter DOM → `google.script.run.getFilteredData(params)` |
| `resetFilters()` | Clear DOM → call `loadDashboard()` |
| `renderChart*()` | One function per chart; rebuild from `google.visualization.arrayToDataTable` |
| `renderTable(rows)` | Build thead from column list, tbody with paged rows |
| `sortTable(colIdx)` | In-memory sort of `AllRows`; re-render page |
| `changePage(dir)` | Increment `CurrentPg`; re-render page |
| `window resize` | Debounced re-draw of all charts |

**google.script.run pattern (always use both handlers):**

```javascript
google.script.run
  .withSuccessHandler(onSuccess)
  .withFailureHandler(onError)
  .serverFunctionName(args);
```

**Chart render pattern:**

```javascript
function renderChartX(chartData) {
  var container = document.getElementById('chartX');
  if (!chartData || !chartData.labels.length) {
    container.innerHTML = '<p class="text-muted small m-auto">No data</p>';
    return;
  }
  var dt = google.visualization.arrayToDataTable([...]);
  if (Charts.x) Charts.x.clearChart();
  Charts.x = new google.visualization.SomeChart(container);
  Charts.x.draw(dt, options);
}
```

Always call `clearChart()` before redrawing to prevent canvas stacking.

---

### Step 7 – css.html Requirements

- Use CSS custom properties (`--sd-brand`, `--sd-bg`, etc.) for easy theming.
- Fixed navbar + fixed filter bar → `body { padding-top: calc(navH + filterH); }`.
- `.sd-loading-overlay` covers viewport with `position:fixed; inset:0; z-index:2000`.
- Responsive: at `<768px` reduce KPI font sizes, stack charts to single column.
- Add `@media print` rules to hide filters and fix `position:static` on navbar.
- KPI cards get hover lift: `transform: translateY(-2px)`.

---

### Step 8 – Output Format

Deliver:

1. **Chart explanation** — bullet list of each chart and why it was chosen.
2. **Code files** — clearly labelled sections for each of the four files.
3. **Deployment steps** — non-technical, numbered, with screenshots hints.

---

## Deployment Steps (Template — always include these)

```
── DEPLOYMENT STEPS ──────────────────────────────────────────

1. Open your Google Sheet.
2. Click Extensions → Apps Script.
3. Delete any default code in Code.gs, then paste the Code.gs content.
4. Click the ＋ next to "Files" and choose HTML. Name it exactly: Index
   Paste the Index.html content (without the .html extension in the name).
5. Repeat step 4 for:   JavaScript   and   css
6. Click 💾 Save all (Ctrl+S / Cmd+S).
7. Click Deploy → New deployment.
8. Click the gear ⚙ next to "Select type" and choose Web app.
9. Set:
     Description      : Sales Dashboard v1
     Execute as       : Me
     Who has access   : Anyone  (or "Anyone within [org]" for private)
10. Click Deploy → Authorise access → Allow.
11. Copy the Web app URL and open it in your browser.
12. Bookmark the URL — it stays the same for future redeployments.

To update after editing code:
  Deploy → Manage deployments → Edit (pencil) → New version → Deploy.
```

---

## Common Pitfalls & Fixes

| Problem | Cause | Fix |
|---|---|---|
| Charts don't render | Wrong file name in `include()` | Names are case-sensitive: `css`, `JavaScript` |
| "Script error" on load | `google.script.run` not called after Charts loaded | Always call inside `setOnLoadCallback` |
| Blank chart on filter | Old chart instance not cleared | Always call `chart.clearChart()` before `.draw()` |
| Dates wrong (off by 1 day) | Sheets date serial timezone issue | Normalize to ISO string server-side |
| "Permission denied" | Web app not redeployed after auth change | Manage deployments → new version |
| Filter dropdowns empty | `getChartData()` not returning `filters` key | Add `filters: { regions, reps, items }` to return object |

---

## Colour Palette Reference

```javascript
var PALETTE = [
  '#1a73e8', // Google Blue
  '#34a853', // Google Green
  '#fbbc04', // Google Yellow
  '#ea4335', // Google Red
  '#46bdc6', // Teal
  '#ff6d00', // Deep Orange
  '#9c27b0', // Purple
  '#0097a7'  // Cyan
];
```

---

## File Size Budget

| File | Ideal size |
|---|---|
| Code.gs | 150 – 300 lines |
| Index.html | 80 – 150 lines |
| css.html | 100 – 200 lines |
| JavaScript.html | 200 – 400 lines |

Stay within these limits. If logic grows, move helper functions into a second
`.gs` file (e.g., `Helpers.gs`).
