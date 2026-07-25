# Evals — proving website-studio behaves

6 scenarios. Each file has **## Given** (what to feed a fresh session with
the skill installed) and **## Expect** (checkable bullets — tick by hand).

How to run one: open a NEW Claude Code session, paste the Given, watch what
the skill does, tick the Expect bullets. A scenario passes only if every
bullet ticks. Failures are journal-worthy (see `learnings/README.md`).

These evals are also the Learning Engine's promotion gate: a `candidate`
lesson that a passing eval depended on may be promoted to `proven`.

Status: all 6 evals **run and PASSED 2026-07-11** (33/33 bullets) via
fresh-session agents graded against on-disk artifacts; result footer in
each file. (Eval 1's copy stopped at the 3-round cap ~one 20px fix short of
the 2% target — process followed correctly, which is what the eval tests.)
