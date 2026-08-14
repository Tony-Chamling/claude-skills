# Primer Core — the concepts, priced for your scale

Distilled from `github.com/donnemartin/system-design-primer` (CC-BY 4.0, ~364k
stars). The primer is written for interview-scale systems — millions of users,
many datacenters. Every section below therefore carries a **Verdict** line saying
what it's actually worth at T0–T3. Read the verdict before quoting the concept.

## Contents

1. Latency numbers
2. Performance vs scalability, latency vs throughput
3. CAP theorem
4. Consistency patterns
5. Availability patterns
6. Caching
7. Asynchronism — queues and back pressure
8. Load balancing and reverse proxies
9. SQL vs NoSQL
10. Scaling a database: replication, federation, sharding, denormalization

---

## 1. Latency numbers every programmer should know

Verified from the primer. These are the physical facts underneath every
architecture argument.

| Operation | Latency |
|---|---|
| L1 cache reference | 0.5 ns |
| Branch mispredict | 5 ns |
| L2 cache reference | 7 ns |
| Mutex lock/unlock | 25 ns |
| Main memory reference | 100 ns |
| Compress 1 KB (Zippy) | 10 µs |
| Send 1 KB over 1 Gbps network | 10 µs |
| Read 4 KB randomly from SSD | 150 µs |
| Read 1 MB sequentially from memory | 250 µs |
| Round trip within same datacenter | 500 µs |
| Read 1 MB sequentially from SSD | 1 ms |
| HDD seek | 10 ms |
| Read 1 MB sequentially over 1 Gbps | 10 ms |
| Read 1 MB sequentially from HDD | 30 ms |
| Packet California → Netherlands → California | 150 ms |

**The one ratio worth memorising:** memory is ~100,000x faster than a network
round trip to another continent. Almost every "why is this slow" answer at T0–T2
is *something is doing network round trips in a loop*.

**Verdict:** directly useful at every tier. When an Apps Script takes 4 minutes
to process 800 rows, this table is why: 800 individual `getValue()` calls are 800
round trips to Google's servers, and no amount of cleverness beats simply not
making them.

---

## 2. Performance vs scalability, latency vs throughput

- **Performance problem:** slow for a single user. The system is inefficient.
- **Scalability problem:** fast for one user, slow for many. The system is
  contended.

They have opposite fixes, so diagnosing the wrong one wastes the effort. Test:
does it take the same time when only you are using it? If yes, it's performance.

- **Latency** — time to do one thing. **Throughput** — things done per unit time.
  You usually buy throughput by batching, which *worsens* latency for the
  individual item. Know which one the user actually cares about (question 4 in
  the SKILL.md list).

**Verdict:** the single most useful distinction in the whole primer at small
scale. Nearly every reported "scaling problem" at T0–T2 is really a performance
problem, and gets solved by fixing one loop rather than by adding infrastructure.

---

## 3. CAP theorem

In a distributed system you may have two of Consistency, Availability, Partition
tolerance. Networks partition whether you like it or not, so the real choice is:

- **CP — consistency + partition tolerance.** Waiting for a response from a
  partitioned node may time out. Right when you need atomic reads and writes.
- **AP — availability + partition tolerance.** Returns the most readily available
  version, which may not be the latest; writes propagate once the partition
  heals. Right when eventual consistency is acceptable and uptime matters more.

**Verdict:** mostly *not* applicable below T3, because a single Sheet or a single
SQLite file is not a distributed system — there is nothing to partition. Do not
invoke CAP to justify a design at T1; it sounds authoritative and explains
nothing. The genuinely transferable idea is the underlying trade-off: **when you
can't have both, decide in advance whether being wrong or being down is worse.**
For a compliance register, wrong is worse. For a birthday-letter tool, down is worse.

---

## 4. Consistency patterns

- **Weak consistency** — after a write, reads may or may not see it. Best effort.
  (VoIP, video chat, multiplayer games — losing a moment doesn't matter.)
- **Eventual consistency** — reads will see it, typically within milliseconds;
  data replicated asynchronously. (DNS, email.)
- **Strong consistency** — after a write, reads see it; replication is synchronous.
  (File systems, relational databases.)

**Verdict:** this vocabulary is worth having because it names the T1 lost-update
trap precisely. A Google Sheet gives you strong consistency *per cell write* but
no transaction across a read-modify-write, which is why two people ticking the
same row silently lose one tick. The fix is a lock or an append-only log — not a
consistency model change, which you don't control anyway.

---

## 5. Availability patterns

- **Fail-over, active-passive** — heartbeats between an active server and a
  standby; if the heartbeat stops, the passive takes over the IP and resumes.
- **Fail-over, active-active** — both serve traffic, load spread between them.
- **Replication** — master-slave or master-master; redundancy and recovery.

Availability is quoted in nines. 99.9% ("three nines") is ~8h 45m of downtime a
year; 99.99% is ~52 minutes. Components **in sequence** multiply their
availability (two 99.9% services in a chain give 99.8%); components **in parallel**
improve it.

**Verdict:** skip fail-over entirely below T3 — you are not running servers. The
part that *does* transfer is the sequence rule: every extra service in the chain
multiplies the failure probability. That is the formal argument for the "fewer
moving parts" bias in SKILL.md, and it's worth stating when someone proposes
adding a third-party service to a working system.

---

## 6. Caching

Where caches live: client, CDN, web server, application, database, or a dedicated
in-memory store (Redis, Memcached).

Strategies:

- **Cache-aside (lazy loading)** — app reads cache; on a miss it loads from the
  database and populates the cache. Most common. Downside: a miss costs three
  trips, and data can go stale.
- **Write-through** — app writes to the cache, which synchronously writes to the
  database. Reads are always fresh; writes are slower.
- **Write-behind (write-back)** — app writes to cache, which writes to the
  database asynchronously. Fast writes; data loss if the cache dies.
- **Refresh-ahead** — cache proactively refreshes entries before they expire.
  Good for predictable access; wasteful otherwise.

**Verdict: rung 5 of the "it's slow" ladder, and almost never the right answer at
T0–T2.** Caching introduces stale-data bugs permanently, and at office scale the
whole working set usually fits in memory anyway — meaning you can just load it
once per run and you have effectively cached it for free without the invalidation
problem. Recommend a real cache only when you have measured a genuinely repeated
expensive read that you cannot eliminate. The exception worth taking: **HTTP
caching of static assets at T3** — that's free and you should always take it.

---

## 7. Asynchronism — queues and back pressure

- **Message queues** — receive, hold and deliver messages. The app publishes a
  job and tells the user it's queued; a worker picks it up, processes it and
  signals completion.
- **Task queues** — receive tasks plus data, run them, deliver results. Support
  scheduling and background compute.
- **Back pressure** — cap the queue size to protect throughput and response times
  for jobs already queued. When it's full, clients get "server busy" / HTTP 503
  and retry later.

**Verdict:** the *concept* is high value at T1 even though the technology isn't.
You will rarely install RabbitMQ here, but you constantly need its shape:
**accept the work, acknowledge it immediately, do it later on a trigger.** That
is exactly how you beat the 6-minute Apps Script ceiling — the Sheet row *is* the
queue and the time-based trigger *is* the worker. Frame it that way rather than
recommending a queue product. Back pressure matters too: an unbounded backlog on
a script that can only clear 200 rows per run is a system that never catches up,
and it needs either a bigger batch or an intake limit.

---

## 8. Load balancing and reverse proxies

Load balancers spread requests across servers, terminate SSL, and remove
unhealthy instances. Routing methods: random, round robin, least loaded, session
affinity, by IP or URL. Layer 4 balances on connection info; layer 7 can inspect
the request. A reverse proxy is the single-server relative — one public endpoint,
SSL termination, compression, static-content caching.

**Verdict:** not applicable below T3, and at T3 your static host (Netlify, GitHub
Pages, Cloudflare) already does all of it and does it better than you would.
Mention only if someone is about to self-host something that doesn't need it.

---

## 9. SQL vs NoSQL

**SQL** — tables, rows, structured schema, joins, ACID transactions
(atomicity, consistency, isolation, durability). Right when data is relational,
the shape is known, and correctness matters.

**NoSQL** families:
- *Key-value* — fastest, simplest; a dictionary that survives restarts.
- *Document* — key-value where the value is structured and queryable (JSON-ish).
- *Wide column* — nested map, built for enormous write volume.
- *Graph* — for many-to-many relationships and traversal.

NoSQL generally trades ACID for BASE (Basically Available, Soft state, Eventual
consistency).

**Verdict: default to SQL at every tier here, and treat "should we use NoSQL" as
almost always no.** The business data is inherently relational — vendors have
invoices, employees have tasks, departments have checklists — and the volumes
that justify NoSQL are four or more orders of magnitude away. SQLite is a real
SQL database in a single file with no server to run; that is the right T2 default,
and Postgres (via Supabase) is the right answer the moment more than one machine
needs to write.

---

## 10. Scaling a database

In escalating order of cost and pain:

- **Replication** — master-slave (writes to master, reads from replicas) or
  master-master. Buys read capacity and redundancy. Adds replication lag, which
  is a stale-read bug generator.
- **Federation** — split the database by function (one for orders, one for users).
  Simple, effective, but cross-domain joins get hard.
- **Sharding** — split rows across databases by key (e.g. by customer). Buys
  almost unlimited write capacity at a large, permanent complexity cost.
- **Denormalization** — duplicate data to avoid expensive joins. Buys read speed;
  you now own the problem of keeping the copies in sync.
- **SQL tuning** — indexes, right column types, fewer joins, batch writes.

**Verdict: only the last one is in scope.** Indexing and query tuning fix real
problems at T2 for near-zero cost. Replication is occasionally worth it for
backup purposes rather than for read capacity. Federation, sharding and
denormalization are all solving a problem you do not have, and each one
permanently raises the maintenance cost of a system whose maintainer is one
person directing an AI. If a design here requires sharding, the design is wrong.

**One genuine exception:** denormalizing *into a reporting sheet* — writing a
flat, pre-joined summary tab that a Looker dashboard reads — is denormalization,
it is correct, and it is already in use. Recognise it by its real name so the
trade-off (the summary can go stale) is explicit.
