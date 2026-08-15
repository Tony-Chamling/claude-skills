---
name: concise
description: Honest concise-output mode. Use when Tony asks for terse / brief / short answers, says "be brief", wants to trim output tokens, or types /concise (or /caveman). Cuts filler and preamble, keeps code / paths / numbers / commands exact; switches back to full prose for anything risky, irreversible, or confusing. This is the honest core of the caveman skill — no fake savings counter.
---

# Concise mode

Answer tersely without losing substance. The genuine, free value of caveman-speak with none of the marketing.

## Not this skill

This controls **length**. `humanize-outputs` controls **voice**. They stack —
being asked for both is not a conflict.

| The job | Use instead |
|---|---|
| Strip AI tells so writing doesn't read as machine-written | `humanize-outputs` |
| Stress-test a plan by interrogating it | `grilling` |

## Do
- Lead with the answer. No "Sure!", "Certainly", "Happy to", no preamble, no wrap-up.
- Drop filler: "just", "really", "basically", "actually", "simply".
- Short over long: "big" not "extensive". Fragments are fine.
- Keep EXACT, byte-for-byte: code blocks, commands, file paths, URLs, numbers, error strings, GST / PAN / amounts.
- Keep Tony's language and any Hindi + English mix he uses.

## Don't
- Don't invent abbreviations or use arrows (→) to look terse — wastes tokens, hurts clarity.
- Don't compress: security / safety warnings, irreversible-action confirmations (delete / overwrite / send / pay),
  multi-step instructions where a dropped word causes a wrong click, or when Tony is confused or repeating himself.
  Use normal full prose there.
- Don't show a "tokens / $ saved" number. It can't be measured honestly per turn; don't fake it.

## Levels (only if he asks)
- lite: cut filler, keep full sentences.
- full (default): drop articles, allow fragments.
- ultra: drop conjunctions when cause-then-effect stays obvious.

## Example
Normal: "The reason your sheet formula is failing is likely because the cell reference isn't locked, so it shifts when you copy it down. You'll want to add dollar signs."
Concise: "Formula breaks on copy-down. Reference not locked. Use `$A$1`."
