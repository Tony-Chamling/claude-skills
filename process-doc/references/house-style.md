# House style & spec format

## Spec skeleton

```json
{
  "output": "D:/Download/My-Doc.docx",
  "title": "Master Checklist — Recurring Tasks",
  "subtitle": "Weekly · Monthly · Quarterly · Annual  |  VK Shah Group",
  "creator": "VK Shah Group",
  "sections": [ ...blocks... ]
}
```

`style.accent` optionally overrides the navy (`1F3864`) — rarely needed; a
consistent look across the set is worth more than per-doc colour.

## Blocks

| type | fields | notes |
|---|---|---|
| `heading` | `text` | Navy, bold, 13pt. Section titles |
| `body` | `text`, `after?`, `italics?` | Normal 11pt paragraph |
| `bullets` | `items[]` | Each item `{lead, rest}` renders **Lead** — rest. Plain strings also work |
| `table` | `columns[]`, `rows[][]`, `widths?` | Navy header row, white bold text |
| `flow` | `text`, `size?` | Centred navy one-liner. Use `→` between stages |
| `keyvalue` | `key`, `value`, `after?` | **Key:**  value on one line |
| `note` | `text`, `after?` | Italic closing line |
| `spacer` | `after?` | Blank gap |
| `pagebreak` | — | Next block starts a new page. Only for a deliberate second (technical) page — the explainer itself stays one page |

## Fixed metrics

- **Page**: A4, 1″ (1440 twip) margins → usable width **9026 twips**
- **Font**: Calibri throughout
- **Navy** `1F3864` (headings, rules, table header, flow line)
- **Grey** `595959` (subtitle), **border grey** `AAAAAA`
- Title 20pt (auto-drops to 18pt if longer than 34 chars), heading 13pt,
  body 11pt, table text 10.5pt, subtitle 10pt

## Table widths

Pass `widths` in twips summing to **9026**. The builder rescales automatically if
they don't, so approximate values are safe — but getting them right avoids a
column squeezing text onto two lines.

Working splits used before:
- Step / What happens / Owner → `[1800, 5026, 2200]`
- Short first column → `[1550, 5476, 2000]`

Two things the library gets wrong if you deviate, both silent:

- **Widths must be `WidthType.DXA` on the table *and* every cell.** `PERCENTAGE`
  renders fine in Word but collapses in Google Docs
  ([docx#1457](https://github.com/dolanmiu/docx/issues/1457),
  [#349](https://github.com/dolanmiu/docx/issues/349)). These docs usually end up
  in Google Workspace, so DXA is the only safe choice. The builder handles this.
- **Shading must be `ShadingType.CLEAR`.** `SOLID` renders as a solid black cell.

## Other docx gotchas

- Never put `\n` in text — use separate blocks.
- Never type `•` literally; bullets come from the numbering config.
- Don't use a one-row table as a horizontal rule — use a paragraph bottom border
  (that's how the title rule is done).

## Library

[`dolanmiu/docx`](https://github.com/dolanmiu/docx) — the standard JS/TS
declarative docx generator, and what the Anthropic docx skill uses. Install into
the working directory (`npm install docx --silent`); it is not global here.

For a *template*-driven job instead (filling a pre-approved company letterhead
.docx with data rather than composing a new document),
[docxtemplater](https://docxtemplater.com/) or
[docx-templates](https://github.com/guigrpa/docx-templates) are the right tools —
this skill deliberately composes from scratch so the layout stays consistent
across the whole set of explainers.
