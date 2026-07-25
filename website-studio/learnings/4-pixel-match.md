# Lessons — Stage 4 (Pixel-Match)

- [candidate, hits:0, harm:0, last:2026-07-10] Screenshot deps live in scripts/node_modules (NOT tools/) — Node resolves upward from the script, so tools/ is invisible (evidence: build self-test failed then passed).
- [candidate, hits:1, harm:0, last:2026-07-10] Use puppeteer-core + system Edge/Chrome, never full puppeteer — ~5 MB vs ~170 MB, same result (evidence: self-test + real-template run).
- [candidate, hits:1, harm:0, last:2026-07-10] screenshot.mjs accepts http(s) URLs + a waitMs arg — reference a live site directly; use waitMs ~5000 for canvas/WebGL pages that render after load (evidence: eidolon reference capture when Chrome ext was down).
- [proven, hits:2, harm:0, last:2026-07-10] screenshot.mjs auto-scrolls (desktop AND mobile pass) before fullPage capture, then returns to top — required or reveal-on-scroll sections shoot blank; dwell ~700ms at the bottom so the last observers fire (evidence: VKSG build, blank halls until fixed).

<!-- Rule format (see README.md), one line each, cap 40 lines:
- [candidate, hits:0, harm:0, last:2026-07-10] Always X because Y (evidence: job/eval).
-->
