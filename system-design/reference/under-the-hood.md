# Under the Hood — how the things you use actually work

Curated from `build-your-own-x` (CC0, ~540k stars) and `project-based-learning`
(MIT, ~279k stars). Both are enormous link indexes organised by *language*. This
file reorganises the useful parts by **mechanism**, because the question here is
never "teach me Rust" — it's "what is actually happening when I do this thing."

## Why this file exists

There's a lazy assumption that someone who directs an AI rather than writing code
doesn't need to know internals. It's backwards. **The quality of direction is
capped by the quality of the mental model.** Someone who knows what an index
physically is asks "is that column indexed?" — someone who doesn't asks "can you
make it faster?" and accepts whatever comes back. The first question saves a day.

So each entry below has: the mechanism in plain terms, **what it changes about
how you direct work**, and a link if the reader wants to go all the way down.
Read the plain-terms part; follow the link only when genuinely curious. Links rot
— if one 404s, note it in `issues-log.md`.

---

## 1. How a database finds a row (indexes and B-trees)

Without an index, finding one row in 100,000 means reading all 100,000 and
checking each — a *table scan*. An index is a separate, pre-sorted structure
(usually a **B+tree**) that maps a column's values to row locations. Because it's
sorted and shallow-but-wide, finding a value takes a handful of jumps instead of
100,000 comparisons. That's the entire trick, and it's why the same query can go
from 8 seconds to 8 milliseconds with no change to the query itself.

The cost: every index must be updated on every write, and it occupies disk. So
indexes make reads fast and writes slightly slower — which is why you index the
columns you *search by*, not every column.

**Changes how you direct:** you can now say "this lookup is by voucher number on
every run, so index that column" instead of "make it faster." You can also spot
the anti-pattern where someone indexes everything and wonders why inserts crawl.

- [Build Your Own Database from Scratch: From B+Tree to SQL in 3000 Lines](https://build-your-own.org/database/) — the serious one
- [Let's Build a Simple Database](https://cstack.github.io/db_tutorial/) — SQLite clone, C, very readable
- [Write your own miniature Redis with Python](http://charlesleifer.com/blog/building-a-simple-redis-server-with-python/) — key-value store, short

## 2. How a server handles two requests at once

A server is a loop: listen on a port, accept a connection, read the request
bytes, decide what they mean, write bytes back, close. The interesting question
is what happens when request B arrives while A is still running. Three answers:
run them one after another (simple, and one slow request blocks everyone), spawn
a thread or process per request (the classic approach, costs memory), or use an
event loop that switches whenever something is waiting on I/O (how Node.js works
— one thread, but never idle while waiting).

**Changes how you direct:** it explains why a Node app can serve many users on
one small machine, and why one CPU-heavy task (image processing, a big PDF) can
freeze the entire thing — because on an event loop, blocking work blocks
*everyone*. That's a real failure mode for anything doing image or PDF work
in-process, and knowing it means you ask for that work to be moved off the
request path before it bites.

- [Build Your Own Web Server From Scratch In JavaScript](https://build-your-own.org/webserver/)
- [Let's Build A Web Server](https://ruslanspivak.com/lsbaws-part1/) — Python, three parts, excellent
- [A Simple Web Server](http://aosabook.org/en/500L/a-simple-web-server.html) — from *500 Lines or Less*

## 3. How git actually stores your work

Git is not storing diffs. It stores **snapshots**, content-addressed: every file's
contents get hashed (SHA-1), and that hash *is* the filename in `.git/objects`.
Identical content is automatically stored once. A commit is a small object
pointing to a tree (the folder structure), pointing to blobs (file contents),
plus a pointer to its parent commit. A branch is nothing but a 41-byte file
containing a commit hash — which is why branching is instant and why deleting a
branch deletes almost nothing.

**Changes how you direct:** it demystifies the operations that feel dangerous.
"Detached HEAD" stops being scary once you know HEAD is a pointer. It also
explains why committing a secret is serious — the blob stays in the object store
even after you delete the line, which is directly relevant to the xtract-upload
repo where `Code.gs` holds a live key.

- [Write yourself a Git!](https://wyag.thb.lt/) — Python, thorough
- [Just enough of a Git client to create a repo, commit, and push itself to GitHub](https://benhoyt.com/writings/pygit/) — ~500 lines, Python, brilliant
- [Gitlet](http://gitlet.maryrosecook.com/docs/gitlet.html) — JavaScript, heavily annotated

## 4. How search finds the right document (inverted index + TF-IDF)

A search engine doesn't scan documents at query time. It builds an **inverted
index** ahead of time: for every word, the list of documents containing it.
Searching "GST invoice" becomes an intersection of two pre-computed lists.

Ranking is the second half. **TF-IDF** scores a word by how often it appears in
*this* document (term frequency) against how rare it is across *all* documents
(inverse document frequency). Rare words carry signal; words appearing everywhere
carry none. This is why searching "the" is useless and why "Vaibhav" finds the
right invoice instantly.

**Changes how you direct:** it's the mental model behind every search box you'll
ever ask for, and behind the retrieval half of any RAG system. It also explains
why fuzzy matching vendor names is genuinely hard — the index is exact-match by
nature; everything approximate is bolted on top.

- [Building a Vector Space Indexing Engine in Python](https://boyter.org/2010/08/build-vector-space-search-engine-python/)
- [Finding Important Words in Text Using TF-IDF](https://stevenloria.com/tf-idf/)
- [Building a search engine using Redis and redis-py](http://www.dr-josiah.com/2010/07/building-search-engine-using-redis-and.html)

## 5. How code becomes behaviour (parsers and interpreters)

Every language runs the same pipeline: **tokenise** (split text into words and
symbols), **parse** (build a tree showing structure — this expression is inside
that function), then either walk the tree executing as you go (interpreter) or
emit another language (compiler). That's it. The famous complexity is in the
optimisation stages, not the core idea.

**Changes how you direct:** this is the single best payoff-per-hour item on the
list for you, because it generalises far beyond programming languages. Every time
you've extracted structured fields from a messy invoice, you built a parser. The
tokenise → parse → evaluate shape is the correct architecture for *any* "turn
messy text into structured data" problem, which is a large share of your work.
Knowing the shape lets you ask for it directly instead of accepting a pile of
regexes that breaks on the next vendor.

- [Let's Build A Simple Interpreter](https://ruslanspivak.com/lsbasi-part1/) — Python, long series, outstanding
- [The Super Tiny Compiler](https://github.com/jamiebuilds/the-super-tiny-compiler) — ~200 lines, comments outnumber code
- [Build Your Own Lisp](http://www.buildyourownlisp.com/) — C, if you want the deep end

## 6. How a neural network learns

A network is layers of numbers (weights). Input goes in, gets multiplied and
summed through the layers, a prediction comes out. Compare the prediction to the
truth, get an error, then push that error backwards through the layers adjusting
every weight slightly in the direction that reduces it (**backpropagation** and
**gradient descent**). Repeat millions of times. There is no reasoning step —
it is curve-fitting at scale.

**Changes how you direct:** it grounds your expectations of the AI tools you use
daily. It explains why models are confidently wrong (they produce the most
probable continuation, not the true one), why they can't reliably do arithmetic,
and why grounding output in retrieved source text — the rule already enforced in
the Xtract Gemini fallback — is the right architecture rather than a workaround.

- [A Neural Network in 11 lines of Python](https://iamtrask.github.io/2015/07/12/basic-python-network/)
- [Implement a Neural Network from Scratch](https://victorzhou.com/blog/intro-to-neural-networks/) — clearest of the three

## 7. How containers actually work (Docker)

A container is not a small virtual machine. It's an ordinary Linux process that
has been lied to. Three kernel features do all the work: **namespaces** (the
process sees its own filesystem, network and process list), **cgroups** (limit
its CPU and memory), and a **layered filesystem** (stack read-only image layers
with one writable layer on top). Docker is orchestration around those three
primitives — which is why "Docker in 100 lines of bash" is a real thing.

**Changes how you direct:** it explains why containers start in milliseconds
while VMs take a minute, and why "works in Docker, fails on Windows" happens —
those kernel features are Linux's, so on Windows there's a Linux VM underneath
doing the real work. Useful the day a tool ships Docker-only, which on this
machine is a genuine blocker rather than an inconvenience.

- [Docker implemented in around 100 lines of bash](https://github.com/p8952/bocker)
- [Build Your Own Container Using Less than 100 Lines of Go](https://www.infoq.com/articles/build-a-container-golang)

---

## A suggested order

If working through these deliberately rather than on demand, this order builds on
itself and front-loads the payoff:

1. **Interpreters** (#5) — best return per hour; changes how you think about
   every extraction problem you already own.
2. **Databases/indexes** (#1) — turns storage decisions from guesses into calls.
3. **Git** (#3) — removes the fear from the tool you touch most.
4. **Web servers** (#2) — explains concurrency, which is where T1 systems break.
5. **Search** (#4) — the foundation under RAG and every search box.
6. **Neural networks** (#6) — calibrates expectations of your daily tools.
7. **Containers** (#7) — read when something ships Docker-only.

None of this requires writing the code yourself. Reading the tutorial and being
able to explain the mechanism back is the whole benefit — the code is the
author's demonstration, not the deliverable.
