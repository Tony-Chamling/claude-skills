#!/usr/bin/env node
/*
 * build_doc.js — JSON spec -> house-style .docx
 *
 * Usage:  node build_doc.js spec.json
 *
 * Everything about the look (navy headings, rules, table shading, A4 metrics)
 * lives here so a spec only has to describe CONTENT. See references/house-style.md
 * for the block types and assets/example-spec.json for a full worked example.
 */
const fs = require("fs");
const path = require("path");

// Resolve `docx` from the skill folder first, then from wherever this was run.
// Node resolves requires relative to THIS file, so a copy installed in the
// user's working directory would otherwise be invisible.
function loadDocx() {
  for (const base of [__dirname, path.join(__dirname, ".."), process.cwd()]) {
    try {
      return require(require.resolve("docx", { paths: [base] }));
    } catch (e) { /* try next */ }
  }
  console.error(
    "Could not find the 'docx' package.\n" +
    "Install it once into the skill so every run works:\n" +
    '  npm install --prefix "' + path.join(__dirname, "..") + '" docx'
  );
  process.exit(1);
}

const {
  Document, Packer, Paragraph, TextRun, AlignmentType,
  Table, TableRow, TableCell, WidthType, BorderStyle, ShadingType, LevelFormat, PageBreak,
} = loadDocx();

// ---- house style -----------------------------------------------------------
const NAVY = "1F3864";
const GREY = "595959";
const LINE = "AAAAAA";
const FONT = "Calibri";
// A4 with 1" margins => 12240-ish twips wide page is Letter; A4 = 11906 twips.
// Usable width = 11906 - 1440 - 1440 = 9026 twips. Table widths must sum to this.
const USABLE = 9026;

const spec = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));

const S = spec.style || {};
const accent = S.accent || NAVY;

function heading(text) {
  return new Paragraph({
    spacing: { before: 260, after: 100 },
    children: [new TextRun({ text, bold: true, size: 26, color: accent })],
  });
}

function body(text, opts = {}) {
  return new Paragraph({
    spacing: { after: opts.after ?? 120 },
    alignment: opts.align,
    children: [new TextRun({ text, size: 22, italics: !!opts.italics })],
  });
}

function bulletItem(it) {
  // Accepts {lead, rest} for the bold-lead style, or a plain string.
  if (typeof it === "string") {
    return new Paragraph({
      numbering: { reference: "bullets", level: 0 },
      spacing: { after: 60 },
      children: [new TextRun({ text: it, size: 22 })],
    });
  }
  return new Paragraph({
    numbering: { reference: "bullets", level: 0 },
    spacing: { after: 60 },
    children: [
      new TextRun({ text: it.lead, bold: true, size: 22 }),
      new TextRun({ text: " — " + it.rest, size: 22 }),
    ],
  });
}

// Tables: widths MUST be DXA on both the table and every cell, and must sum to
// the table width. PERCENTAGE silently breaks in Google Docs (docx issue #1457),
// which matters because these docs usually end up in Google Workspace.
function resolveWidths(columns, widths) {
  if (widths && widths.length === columns.length) {
    const sum = widths.reduce((a, b) => a + b, 0);
    if (sum !== USABLE) {
      // Rescale so it always fits the page rather than silently overflowing.
      const scaled = widths.map((w) => Math.round((w / sum) * USABLE));
      scaled[scaled.length - 1] += USABLE - scaled.reduce((a, b) => a + b, 0);
      return scaled;
    }
    return widths;
  }
  const even = Math.floor(USABLE / columns.length);
  const out = new Array(columns.length).fill(even);
  out[out.length - 1] += USABLE - even * columns.length;
  return out;
}

function buildTable(block) {
  const cols = resolveWidths(block.columns, block.widths);
  const mkCell = (text, i, header) =>
    new TableCell({
      width: { size: cols[i], type: WidthType.DXA },
      // ShadingType.CLEAR — SOLID renders as a black block in Word.
      shading: header
        ? { type: ShadingType.CLEAR, color: "auto", fill: accent }
        : undefined,
      margins: { top: 70, bottom: 70, left: 110, right: 110 },
      children: [
        new Paragraph({
          children: [
            new TextRun({
              text: String(text ?? ""),
              bold: header,
              size: 21,
              color: header ? "FFFFFF" : undefined,
            }),
          ],
        }),
      ],
    });

  const b = { style: BorderStyle.SINGLE, size: 4, color: LINE };
  return new Table({
    columnWidths: cols,
    width: { size: USABLE, type: WidthType.DXA },
    borders: { top: b, bottom: b, left: b, right: b, insideHorizontal: b, insideVertical: b },
    rows: [
      new TableRow({
        tableHeader: true,
        children: block.columns.map((c, i) => mkCell(c, i, true)),
      }),
      ...block.rows.map(
        (r) => new TableRow({ children: r.map((c, i) => mkCell(c, i, false)) })
      ),
    ],
  });
}

// ---- block dispatch --------------------------------------------------------
const children = [];

// Title + subtitle with the navy rule under it.
children.push(
  new Paragraph({
    spacing: { after: 20 },
    children: [
      new TextRun({ text: spec.title, bold: true, size: spec.title.length > 34 ? 36 : 40, color: accent }),
    ],
  })
);
if (spec.subtitle) {
  children.push(
    new Paragraph({
      spacing: { after: 60 },
      border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: accent, space: 6 } },
      children: [new TextRun({ text: spec.subtitle, size: 20, color: GREY })],
    })
  );
}

for (const blk of spec.sections || []) {
  switch (blk.type) {
    case "heading":
      children.push(heading(blk.text));
      break;
    case "body":
      children.push(body(blk.text, blk));
      break;
    case "bullets":
      for (const it of blk.items) children.push(bulletItem(it));
      break;
    case "table":
      children.push(buildTable(blk));
      break;
    case "flow":
      // The one-line "A -> B -> C" summary, centered and accented.
      children.push(
        new Paragraph({
          spacing: { before: 160, after: 160 },
          alignment: AlignmentType.CENTER,
          children: [new TextRun({ text: blk.text, bold: true, size: blk.size || 20, color: accent })],
        })
      );
      break;
    case "keyvalue":
      children.push(
        new Paragraph({
          spacing: { after: blk.after ?? 60 },
          children: [
            new TextRun({ text: blk.key + "  ", bold: true, size: 22 }),
            new TextRun({ text: blk.value, size: 22 }),
          ],
        })
      );
      break;
    case "note":
      children.push(body(blk.text, { italics: true, after: blk.after ?? 0 }));
      break;
    case "spacer":
      children.push(new Paragraph({ spacing: { after: blk.after ?? 120 }, children: [] }));
      break;
    case "pagebreak":
      // Starts the next block on a new page - for a one-page explainer that
      // carries a second, technical page (e.g. an architecture sheet).
      children.push(new Paragraph({ children: [new PageBreak()] }));
      break;
    default:
      throw new Error("Unknown block type: " + blk.type);
  }
}

const doc = new Document({
  creator: spec.creator || "VK Shah Group",
  title: spec.title,
  styles: { default: { document: { run: { font: FONT } } } },
  numbering: {
    config: [
      {
        reference: "bullets",
        levels: [
          {
            level: 0,
            format: LevelFormat.BULLET,
            text: "•",
            alignment: AlignmentType.LEFT,
            style: { paragraph: { indent: { left: 360, hanging: 260 } } },
          },
        ],
      },
    ],
  },
  sections: [
    {
      properties: { page: { margin: { top: 1440, bottom: 1440, left: 1440, right: 1440 } } },
      children,
    },
  ],
});

Packer.toBuffer(doc).then((buf) => {
  const out = spec.output;
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, buf);
  console.log("wrote " + out + " (" + buf.length + " bytes)");
});
