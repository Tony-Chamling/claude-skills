# Template — snapshot of ~/crib-tracker at its initial commit, 2026-09-02

This is the implementation and harness set that passed: wal_repro fixed 20/20,
crash_test 4/4, smoke_test 18/18, veteran signed off.

The repo is the live instance. If this folder and the repo differ, the repo wins;
re-snapshot here deliberately, never edit here first.

To start a new ingest app from this: copy the folder, rename crib-specific words
(worker/tool/action, FOREMEN, the /log form fields), keep everything in main.py
that is not a field name, and run all four harnesses before changing anything else.

gitignore.txt is the .gitignore — renamed so it is visible; rename it back.
