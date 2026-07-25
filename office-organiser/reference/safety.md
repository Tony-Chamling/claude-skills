# Safety — the short list

Read every run. Each line here is something that actually went wrong, or would have.

## Never

**Never delete, trash, or empty anything.** The strongest action available is moving a
file into a `Review` folder. Deletion is the owner's decision, made after looking, in
their own file manager. This holds even when the user says "just delete the
duplicates" — move them to `Review`, tell them it's done and reversible, and let them
empty it themselves. They almost always find something in there.

**Never copy a whole tree to make it "safe".** Copying feels cautious and isn't. On
Google Drive, `makeCopy` makes *the person running the script* the owner of the new
copy. Run that on your employer's archive and you have silently created a personal
copy of company records under your own account, with different sharing, that will
drift out of date and that nobody knows exists. Reorganise in place, or don't
reorganise. Safety comes from the undo log, not from duplication.

**Never move a file whose destination you inferred from a rule you can't state in a
sentence.** If the reason column would read "matched pattern 7", the row belongs in
`REVIEW`, not `MOVE`.

**Never trust `modifiedTime` / `LastWriteTime` on an archive** until you've checked the
distribution. See below.

**Never write secrets into the playbook or the report** — no keys, passwords, account
numbers. If a file called `Password.xlsx` or similar turns up in a shared folder, that
is worth telling the owner about as a security matter, separately from the tidying job.
Mention it once, plainly, and don't quote its contents.

## Check before every plan

**Bulk-upload date collapse.** Look at the spread of `created` dates. If most files
share one or two dates, the whole tree was uploaded or migrated on that day and the
file dates say nothing about the documents. Sorting by date will fold a decade into one
folder while looking completely successful. Derive the year from the containing folder
or from a date inside the filename instead, and state which you used.

**Ownership.** On Drive, files owned by other people usually cannot be moved by you at
all — `moveTo` throws. If the inventory shows a mix of owners, say so before proposing
moves, because most of the plan may be unexecutable. This is a conversation to have
with the owner, not an error to catch and log.

**Shared drives and shortcuts.** Moving between My Drive and a shared drive changes
permissions. A Drive shortcut (`application/vnd.google-apps.shortcut`) is a pointer,
not a file — moving it doesn't move the target, and hashing it is meaningless. Skip
shortcuts and list them separately.

**Google-native files have no MD5.** Docs, Sheets, Slides return no checksum and often
no meaningful size. They cannot be content-deduplicated. Group them by name for a human
to look at, and never assert two Google Docs are identical.

**Open files, locked files (local).** On Windows, a file open in Excel or Word can't be
moved and leaves a `~$` lock file beside it. Skip `~$*` files entirely and report
anything that fails with a sharing violation rather than retrying.

**Paths over 260 characters (local).** Windows still trips on these depending on the
API. Deepening a tree can push files over the limit. Prefer flatter structures, and
check the longest proposed path before applying.

## Structure that already exists

The most damaging failure mode isn't a wrong move — it's a *thorough* wrong move. A
script that flattens a working folder tree and re-sorts it by a rule the user didn't
ask for destroys real organisational knowledge: which company a document belonged to,
which audit year it was filed under, what someone deliberately grouped together.

Before proposing any restructuring, state what structure you found. If the folder is
already organised on the axis the user asked for, the answer is "this is already sorted
by year — here's what's actually messy instead", not a rebuild.

## Things that look like duplicates and aren't

- **Same name, different content** — versions of a document. `Recon1.xlsx` at 17 KB and
  `Recon1.xlsx` at 20 KB are two drafts, not a duplicate. Flag for a human; never merge.
- **A zip and its extracted folder** — likely redundant, but verify the folder is
  complete first. Contents can differ from the archive.
- **Templates** — `Audit_report_format.xlsx` copied into every client folder is
  intentional, not sloppy.
- **Deliberate archive copies** — a `2023 Final` alongside `2023 Working` is a decision
  someone made.

## Tone when reporting

Say what didn't work. "142 moved, 31 failed — those 31 are owned by
ca@vkshahgroup.com and Drive won't let us move them" is a useful report. A summary that
only counts successes teaches the user to distrust the next one.
