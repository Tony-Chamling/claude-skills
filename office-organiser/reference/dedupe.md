# Duplicate detection

## The funnel

Hashing every file is the naive approach and it is what makes organisers slow. The
method below is how `fclones` — the fastest open-source duplicate finder — does it, and
it works because **two files of different sizes cannot be identical**, so size is a free
first pass.

```
all files
  └─ group by SIZE                  ~free, metadata only
       └─ groups of 2+ only          typically 5-20% of files survive
            └─ group by PARTIAL HASH  first 4 KB — kills near-misses cheaply
                 └─ group by FULL HASH  only the genuine candidates get read fully
                      └─ duplicates
```

Each stage only ever receives files that survived the previous one. On a document
archive this usually means hashing under a tenth of the collection.

Never do byte-by-byte comparison. A 128-bit-or-wider hash is faster and the collision
risk is not a real risk at office scale.

## On Google Drive, the funnel is already done for you

`Drive.Files.list` returns `size` and `md5Checksum` in the same response that lists a
folder's children. One API call per folder gives you the complete hash set. So:

```javascript
Drive.Files.list({
  q: "'" + folderId + "' in parents and trashed = false",
  fields: "nextPageToken, files(id,name,mimeType,size,md5Checksum," +
          "createdTime,modifiedTime,fileExtension,owners(emailAddress))",
  pageSize: 1000
})
```

The anti-pattern that kills naive Drive scripts is looping `file.getSize()` or
`file.getBlob()` per file — each one is a network round trip, and a few hundred of them
exhausts the 6-minute execution limit. One list call per *folder*, not per file.

**Google-native files return no `md5Checksum`.** Docs, Sheets, Slides and Forms cannot
be content-hashed. Group them by name and hand them to a human. Never claim two Google
Docs are identical — you cannot know that from metadata.

## Locally (PowerShell)

Same funnel. `Get-FileHash` is the expensive step, so gate it behind a size grouping:

```powershell
Get-ChildItem -Recurse -File |
  Group-Object Length |
  Where-Object Count -gt 1 |
  ForEach-Object { $_.Group | Get-FileHash -Algorithm SHA256 }
```

SHA256 rather than MD5 locally: on modern CPUs it is not meaningfully slower, and it
avoids anyone having to think about whether MD5 is acceptable. On Drive we take MD5
because that is what the API gives us, and for detecting accidental duplicates that is
entirely sufficient.

## The three verdicts

Once files are grouped by content hash, every group falls into one of three buckets —
and conflating them is where organisers do damage:

**Identical content, multiple copies** → true duplicate. Keep the one with the earliest
creation date (it is the original; the others are copies of it) and propose the rest as
`REVIEW`. State the keeper explicitly in the plan so the human can disagree.

**Same name, different content** → *versions*, not duplicates. This is the dangerous
one. Two files called `Balances Recon1.xlsx` at 17,320 and 20,589 bytes are two drafts
of the same document, and a name+size deduplicator will either miss them or quarantine
both. Always surface these to a human with both paths and both modified dates. Never
auto-resolve.

**Different name, identical content** → the same document filed twice under different
names, or a deliberate copy. Usually a real duplicate, but the differing names may
themselves be meaningful (`AR_2024_final.pdf` vs `AR_2024_signed.pdf` with identical
bytes means someone renamed rather than re-signed). Propose `REVIEW`, not `MOVE`.

## Structural duplicates the hash won't catch

Content hashing finds identical files. These pathologies need their own checks:

**Archive beside its extraction.** A `MDPL.zip` sitting next to a folder called `MDPL`.
Match by normalised base name. Likely redundant — but verify the folder actually
contains the archive's contents before proposing anything; a partial extraction that
gets tidied away is real data loss.

**Near-duplicate folders across periods.** The same entity spelled differently in
different year folders (`Cocetra Tradelink Pvt. Ltd` / `CTPL`, `Darjeeling Public
School` / `DJPS`, `HEMPL` / `hempl`). Normalise by lowercasing, stripping punctuation
and dropping corporate suffixes (`pvt`, `ltd`, `private`, `limited`, `llp`) to *suggest*
groupings — then have a human confirm every one. Abbreviations like CTPL will never
match by string similarity and initials-matching produces false pairs. This is a
suggestion engine, not a decision engine.

**Junk.** `Thumbs.db`, `desktop.ini`, `.DS_Store`, `~$*.docx` lock files. Safe to
propose for `REVIEW` in bulk; still not safe to delete.

## Choosing which copy survives

Default: **earliest `createdTime`**, because that is the original and later copies
descend from it. Override when the inventory shows a better signal — a copy in a
correctly-named folder beats an identical copy loose at the root, regardless of date.
Whatever you choose, put it in the plan's reason column so it can be overruled.
