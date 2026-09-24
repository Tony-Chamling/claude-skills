# Spec format

A spec file holds one chart object, a list of them, or `{"charts": [ ... ]}`. Each chart
becomes one tab, in the order given.

```json
{
  "sheet": "FASTag Balance",
  "title": "FASTag — Maintain Minimum Balance ₹1,000",
  "subtitle": "Doer: PC · from the handwritten note · boxes can be moved, arrows stay attached",
  "nodes": [
    {"id": "start", "kind": "term", "title": "Start", "cx": 315, "y": 84, "w": 110, "h": 28},
    {"id": "p1", "kind": "step", "title": "Check the FASTag balance", "cx": 315, "y": 132, "w": 260, "h": 34},
    {"id": "d1", "kind": "decision", "title": "Balance below ₹1,000?", "cx": 315, "y": 186, "w": 170, "h": 80},
    {"id": "end2", "kind": "term", "title": "End", "detail": "Nothing to do", "cx": 540, "y": 204, "w": 140, "h": 44},
    {"id": "a1", "kind": "final", "title": "Recharge the FASTag", "cx": 315, "y": 286, "w": 260, "h": 34},
    {"id": "end", "kind": "term", "title": "End", "cx": 315, "y": 340, "w": 110, "h": 28}
  ],
  "edges": [
    ["start", "bottom", "p1", "top"], ["p1", "bottom", "d1", "top"],
    ["d1", "right", "end2", "left"], ["d1", "bottom", "a1", "top"], ["a1", "bottom", "end", "top"]
  ],
  "labels": [{"text": "Yes", "left": 322, "top": 268}, {"text": "No", "left": 412, "top": 208}]
}
```

| field | meaning |
|---|---|
| `sheet` | tab name, 1–31 chars, none of `[]:*?/\`, unique in the workbook |
| `title` | big heading in cell A1 (defaults to `sheet`) |
| `subtitle` | small grey line in A2: doer, source, "(assumed) = my reading" if any |
| node `id` | unique within the chart; edges refer to it |
| node `kind` | `term` `step` `decision` `case` `final` `parallel` (see SKILL.md) |
| node `title` | bold 10pt first line |
| node `detail` | optional 9pt second paragraph |
| node `runs` | instead of title/detail: `[[text, bold, size], ...]`; start a run with `\r` for a new line. Use for mixed bold, e.g. `[["Actual purchase:", true, 9], [" ask for the bill", false, 9]]` |
| `cx`, `y`, `w`, `h` | centre-x, top, width, height in points (from layout-grid.md) |
| edge | `[from_id, from_side, to_id, to_side]`; sides `top` `left` `bottom` `right`. Arrowhead at `to` |
| label | `{"text", "left", "top", "w"?=30, "h"?=14}` — 9pt bold grey, no box. For Yes/No and loop notes |

The Key row (legend) is generated from the kinds a chart uses — don't add it yourself.
