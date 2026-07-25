---
title: "The Four Solutions — TOC Applied to Operations, Distribution, Projects, Finance"
description: "The four domain solutions of Theory of Constraints, each with the recurring problem, the cost-world trap, the TOC mechanism, the signature story, and decision rules. Grounded in a Theory of Constraints lecture-notes corpus."
type: skill-reference
source: "Eliyahu Goldratt TOC lecture-notes corpus (operations, distribution, projects, finance); Projects subsection (g), on services and knowledge work, additionally draws on the broader Theory of Constraints literature (Cox & Schleier, eds., Theory of Constraints Handbook, 2010)"
tags: [goldratt, toc, dbr, ccpm, distribution, throughput-accounting, services]
---

# The Four Solutions

(The "Sources:" filenames below are provenance labels from the original lecture corpus. They are not files in this skill — do not try to open them.)

One method, four costumes. The engine (constraint, five steps, T/I/OE, local-vs-global) lives in `method.md`. Each section below is that engine pointed at one domain. The structure is identical every time: a recurring problem, a wrong cost-world instinct, the TOC mechanism, the signature story, and rules you can apply on the spot.

---

## 1. Operations: Drum-Buffer-Rope (DBR)

Sources: `TOC-Manufacturing-1.md`, `TOC-Manufacturing-2.md`, `TOC-Manufacturing-3.md`, `MASTER-Goldratt-BCI.md`, `MASTER-Goldratt-BCI-plain-english.md`

**(a) The recurring problem.** Work flows through a chain of steps. The slowest step sets the speed of the whole thing, no matter how fast the others run. Yet the system simultaneously carries too much of the wrong work-in-progress and starves on the right work. The steel-industry opening: mills carry ~250,000 tons of finished steel (mostly the wrong mix, rusting) while delivering only 60% of orders on time.

**(b) The wrong cost-world instinct.** Keep every machine and every person busy (high utilization looks efficient). Use the most efficient resource for every task. Batch work to amortize setups. All three are locally rational and globally destructive: they flood the floor, lengthen lead time, and starve the constraint.

**(c) The TOC mechanism, step by step.**
1. **Find the constraint (the drum).** The one work centre where demand exceeds the hours available. Do not trust computer reports or surveys (the data lies). Ask the expediter (the person who chases late jobs): which department are you afraid to walk into because the person there wants to kill you, yet you must visit twice a day? That is the constraint.
2. **Exploit it.** Put the priority list directly on the constraint; it beats the tempo for the whole plant. Resolve every priority fight here and only here, because this is the only place the trade-off is real (everywhere else there is spare capacity).
3. **Buffer it.** Put a cushion of **time** (not stock) in front of the constraint so Murphy never starves it. Buffer size = (how active Murphy is) x (type/length of operation): minutes for a dental chair, up to a year for a 747.
4. **Rope.** Release new raw material only as fast as the constraint can consume it, shifted back by the buffer time. One job clears the drum, one new job is let in. If a non-constraint runs out of work because the rope says "not yet," it stays idle, and that is correct (the Road Runner Rule: work full speed when you have work, stop dead when you don't).
5. **Manage the buffer.** Monitor consumption in three zones: green (>2/3 left, watch), yellow (1/3 to 2/3, prepare), red (<1/3 left, expedite now). Information lives in only two places: the shipping dock and the queue in front of the constraint. Everything else is noise.

**(d) The signature stories.**
- **Herbie / the boy-scout hike** (the canonical image of the slowest walker setting the troop's pace; in this corpus the same logic appears as the roped relay team and the soldier-troop-with-a-rope). The line spreads out, the fast hikers race ahead and open gaps, but the troop only arrives as fast as the slowest walker. Tie a rope from the front to the slowest and the troop compresses.
- **The Israeli defence "cab" story.** The bottleneck machine lost a full hour every shift change because operators arrived by bus and had to shower and change. Give the two bottleneck operators a taxi home so the departing pair leaves only when the arriving pair is ready. Management: "Do you know how much a cab costs?" Goldratt: "Do you know how much NOT having a cab costs? Each day, you could have bought the cab. Each day."
- **The hospital operating room** standing idle (the real bottleneck, under 60% utilized) because porters batched patients into ambulances for their own efficiency, while the hospital was about to spend on more OR capacity it did not need.
- **The 200-plate bridge fabricator.** At 60% on-time per plate, the chance of getting all 200 plates on time is 0.6^200, effectively zero. Dependent-event reliability is the product of individual reliabilities, not the average.

**(e) Decision rules.**
- An hour lost on the bottleneck is an hour lost for the whole system (50x-100x the local cost). Protect constraint time like the most expensive machine in the plant.
- If the perceived bottleneck wanders day to day, you almost certainly have NO real bottleneck, just hidden excess capacity and a prioritization-policy problem.
- Calibrate the buffer by expediting rate: ~5% of tasks is healthy; ~10% means the buffer is too small (enlarge it); ~2% means it is too large (shrink it, offer shorter lead times, free WIP). Buffer consumption is a leading indicator; by the time a delivery is missed, the buffer was already screaming.

---

## 2. Distribution & Retail: Replenishment / Pull

Sources: `Distribution-1.md`, `Distribution-2.md`, `Distribution-3.md`, `MASTER-Goldratt-BCI.md`, `MASTER-Goldratt-BCI-plain-english.md`

**(a) The recurring problem.** Conventional distribution pushes stock as close to the consumer as possible, replenishes on local forecasts, and batches at every level. The result is excess inventory AND stockouts at the same time: the shelves are full of the wrong items while the ordered item is absent. Across whole supply chains, inventory turns are sometimes less than one. "The right amount in the wrong place is the same as the wrong amount."

**(b) The wrong cost-world instinct.** Hold high inventory to protect service. Let the regional warehouse manager (who "knows the market") decide what to order. Batch orders weekly/monthly, fill every truck, run long production lots, to save cost. Buy better forecasting software when accuracy is poor.

**(c) The TOC mechanism, step by step.**
1. **Identify the constraint:** the customer who walks in to buy (external, you cannot manufacture more customers).
2. **Exploit:** never send a customer away empty-handed (have the right item in the right place).
3. **Subordinate (this is where it all breaks):** hold inventory centrally at the most aggregation-accurate point (the plant / central warehouse), then pull downstream by actual consumption.
   - Shop sells X today, reports exact consumption upstream.
   - Regional warehouse ships exactly X immediately. No order, no forecast, no batch.
   - Regional reports to plant; plant replenishes exactly what was consumed.
   - Plant warehouse signals production by buffer depletion (green/yellow/red, expedite below one-third).
4. **Change the measurement at the same time** (otherwise it reverts). Replace "ship from plant = sale" accounting and replace percentage-on-time with dollar-days. The regional manager stops being a "king" who decides orders and becomes a logistics operator.

**(d) The signature stories.**
- **Aggregation / noise-cancellation (the square-root law).** Forecast accuracy improves by the square root of the number of entities consolidated. A regional warehouse serving 100 shops forecasts √100 = 10x more accurately than any single shop. The shelf is the least accurate point (it can sell nothing one week and four times the average the next); the plant is the most accurate. Conventional push puts maximum inventory at the least accurate point. Buying better forecast software is "exactly like going and finding a better astrologer with a nice crystal ball. Same thing. Impossibility."
- **The bullwhip ("vibration"), Nestle data.** Actual end-market consumption was a near-straight line; combined warehouse orders already oscillated; plant orders oscillated more; the production schedule looked like a highly seasonal product. A stable market produces a wildly unstable plant schedule purely from push/batch architecture.
- **Cadillac / GM.** 7.5M valid configurations; dealers held ~200 cars (40 real configs); 70-75 day lead time; 40% of custom orders delivered the wrong car. Fix: plant warehouse + regional hubs + 100 "popular configurations" guaranteed in 24 hours; any config in 11-19 days; 98% on-time sustained 3 years; full change in under 6 months.
- **McDonald's** (190 inventory turns/year, the perishables benchmark: a burger you buy today was probably moving yesterday) and **milk** ("they've been doing it for generations; I reinvented the wheel here").

**(e) Decision rules.**
- Never ask "how much inventory?" Ask "where is the inventory?" Location decides whether the same quantity yields 85% or 99% service.
- To tell push from pull, ask: "How do you decide how much to send each dealer, their forecast or what they actually sold last week?" Forecast = push. Last week's actuals = pull. Most are push.
- Make-to-stock applies only when replenishment lead time exceeds the market's tolerance time; if production lead time is at or below tolerance time, you are already make-to-order. (Shrinking production lead time via DBR can move a product off distribution entirely; "zero tolerance time" is usually an artifact of long historical lead times, not a real preference.)
- Real, repeated result to anchor any pitch: 85% to 99% service with one-third of the pipeline inventory. New-product launch needs about one-fifth the conventional inventory (held centrally), so the risk of a wrong forecast is one-fifth, which means launch MORE aggressively, not less.
- Warning: "Improve production, don't touch distribution, and in one year you are bankrupt." Faster production with an unchanged push system just fills the channel until dealers stop ordering.

---

## 3. Projects: Critical Chain (CCPM)

Sources: `Project-Mgmt-1.md`, `Project-Mgmt-2.md`, `Project-Mgmt-3.md`, `CCPM-GST.md`, `MASTER-Goldratt-BCI.md`, `MASTER-Goldratt-BCI-plain-english.md`, and the novel *Critical Chain* (Goldratt, 1997) for subsection (f) and the labelled novel quotes in `voice.md`.

**(a) The recurring problem.** Every project, in every industry, produces the same undesirable effects: missed deadlines, scope/content changes, and rework. Projects run late even when everyone works hard and every task estimate is padded with safety. The three commitments (time, content, budget) are a triangle: any fix for one threatens the other two.

**(b) The wrong cost-world instinct.** Pad safety into every individual task estimate. Hold each person to their task due date and manage task-level on-time performance. Start every project as early as possible ("the earlier you start, the earlier you finish"). Assign every problem to a resource immediately. Add people and overtime when late. In a multi-project shop, launch everything at once.

**(c) The TOC mechanism, step by step.**
1. **Reframe the conflict.** The tempting escape is to declare "the deadline was unrealistic." That makes you right and dead (you do not win the next bid; the deadline is a market constraint). The assumption to attack instead: "the safety in the plan is insufficient." It is not. The safety in projects is enormous; the way we manage them wastes all of it. Proof: the project with no deadline has unlimited safety and still never finishes.
2. **Strip task-level safety, aggregate it into buffers.** Estimate each task at ~50% confidence (not 90% padded). Pool the removed safety into a **project buffer** at the end of the critical chain, **feeding buffers** where non-critical chains join the critical chain, and **resource buffers** (advance alerts to a shared resource).
3. **Plan on the Critical Chain, not the Critical Path.** The critical chain is the longest chain of dependent steps accounting for **resource contention** too (two tasks needing the same person cannot run in parallel even if logically independent). The critical path ignores resource contention.
4. **Run a relay race.** Full focus on a task until handoff, then sprint to the next. Report and pass on early finishes.
5. **Kill bad multitasking with a WIP limit.** In a multi-project shop, stagger project launches against the most-loaded resource (the drum / integration point). The Freeze/Defrost sequence: freeze the lowest-priority ~25% of workload, immediately re-man under-staffed open projects (never send freed people to vacation/training), make the integration point the virtual drum and cap it at ~75%, defrost one frozen project each time integration completes one ("one in, one out"), and use the freeze window to complete the Full Kit. When the drum is a person's expertise or judgment rather than a machine, buffer consumption is usually driven by rework and second-look demand, not by a task simply running long, so protecting the buffer means catching rework causes early, not just watching the clock. Anchor multi-project staggering on the single most-loaded shared person deliberately, even if it leaves other resources idle waiting on them; spreading that person thin across every open project at once is the same mistake as running every machine at 100% utilization, just wearing a person's face instead of a machine's.
6. **Manage by buffer consumption** (green/yellow/red), online and real-time, not by task due dates.

**(d) The signature stories.**
- **Student Syndrome.** Because the deadline looks far away, you start late, burning the safety before any work begins.
- **Parkinson's Law.** Work expands to fill the time available, so an early finish is never reported and the safety is absorbed.
- **Bad multitasking.** A resource juggling many open tasks, switching when blocked, loses setup time at every switch and is never forced to unblock the dependency, so lead time balloons far beyond actual work content. "The lead time is unrelated to the actual time working on the task if we have bad multitasking."
- **The F-16 depot (the anchor case).** Desert Storm flooded the Israeli Air Force depot. Each defect was assigned to an engineer immediately; blocked engineers switched tasks; each ended up with 50+ open problems; average lead time hit 135 days, and aircraft could not fly because 1-2 problems per craft stayed perpetually open. Unlimited overtime and permission to hire did nothing (the constraint was WIP, not capacity). Fix: a hard cap of 3 open problems per engineer, with new problems queued at the department and assigned only when one closed. Result: 135 days to under 30 in five months, zero new engineers, overtime near zero. Idle time was the mechanism, not waste: with nothing to switch to, the engineer waited near the blocked station, converting a month-long queue into an hour-long wait.
- **The elephants / the narrow door.** Three elephants shoved through one door at once all take longer, including the first. Queue them in procession and even the last finishes sooner.

**(e) Decision rules.**
- The constraint in projects is WIP level, not capacity. Limit open tasks per resource before you add people or overtime.
- Never strip the completion buffer to win a bid. "You are exposing everything. You will collapse our system." Quote honest CCPM-style timelines (halved tasks + a buffer of ~1/3 of the chain) as a differentiator; you win on shortest lead time because rivals' estimates are bloated with task-level safety.
- Full Kit before start: all prep (specs, authorizations, client inputs) complete before execution resources begin. Missing prep is the structural cause of rework. Never describe a project by more than 400 activities; below a point you are managing noise, not signal.
- Honest gap: Goldratt admitted he had no answer for measuring individual performance under CCPM (it must capture creativity, imagination, initiative, responsibility). Do not invent one.

**(f) What the novel *Critical Chain* (1997) adds.** The lecture notes above compress the method. The novel dramatizes four points worth keeping, each usable as its own move.
- **Safety compounds up the hierarchy, then is cut blind from the top.** Padding is not added once. Each level stacks its own safety onto the numbers handed up from below ("five plus five equals thirteen"), and when top management then lops an arbitrary percentage off the total, everyone learns to pre-inflate to survive the next cut. The estimate stops being a forecast and becomes a move in a negotiation nobody believes. This is why the safety in a plan is enormous and invisible at the same time.
- **Adding safety is self-defeating (the self-fulfilling prophecy).** More safety per task lengthens every project. Longer projects mean more of them run at once. More concurrency means more bad multitasking, which lengthens lead times again. You claim it will take longer, and it does, exactly as long as you claimed. The prudent-feeling instinct (add a cushion) feeds the very mechanism that eats the cushion, so working harder inside the old rule makes you later.
- **Never give the person doing the work a completion date.** A promised date to the worker forces the student syndrome, so lead times cannot be shortened. Strip the local due dates entirely. Give a lean ~50% estimate, ask only for honest daily remaining-time, and let the buffer, not a milestone, carry the deadline. A local milestone does worse than fail to catch lateness: it trains good people to hide early finishes, because reporting one gets their time cut next round. Buffer management removes the reason to hide, so early finishes finally travel forward.
- **A project is to make money, not to save money.** Trimming a development budget a few percent to look thrifty can push the payback out by months, because the value is in finishing and earning sooner, not in spending less. The intent of a project is to make money, not to save it. And investment is measured in dollar-days, not just money: the moment payback arrives and everyone says be satisfied, you are actually deepest in the hole (money back, still twenty-five dollar-days down). Speed is the value; every day of delay is a deeper hole no P&L shows.

**(g) Services and knowledge work: the invisible queue.** Sources: Theory of Constraints Handbook (Cox & Schleier, eds., 2010). Everything above still holds in a services or knowledge-work business (an agency, a firm of experts, any operation whose product is judgment rather than a physical unit), but four things behave differently enough to trip up a straight copy-paste of the factory version.

- **The queue is invisible.** A factory floor shows its work-in-progress as a physical pile in front of the slow machine; nobody needs a report to see it. In knowledge work, the equivalent pile is emails unanswered, files not yet reviewed, decisions not yet made, and it does not visibly stack up anywhere. The result: the constraint can run at genuine overload for months with no dashboard or hallway conversation ever surfacing it, because there is nothing to trip over.
- **The constraint floats.** In a plant the physical bottleneck tends to stay put for a long stretch. In services the bottleneck moves between specialties and even between people month to month, following whatever kind of work the market is currently sending in. Treating last quarter's bottleneck finding as this quarter's fact is a live risk here in a way it rarely is on a factory floor.
- **The customer or counterpart is often a coproducer, not just a buyer.** A factory can finish a unit without the customer doing anything. In services, the client, patient, or counterpart frequently has to supply information, a decision, or a document before work can continue, so part of the real delay sits outside the business entirely. Do not load 100% of a slow turnaround onto the internal team without first checking how much of the clock was actually the other side's.
- **Nothing can be pre-built ahead of demand.** A factory can build finished-goods inventory during a quiet week and sell it later. Judgment cannot be produced in advance and banked; it is consumed the moment it is delivered. This removes an entire category of factory-world fix (build ahead during slack time) and makes protecting the constraint's calendar, not its output, the whole game.
- **Run a garbage-time audit before hiring or elevating anything.** A meaningful share of a knowledge-work bottleneck's day, commonly cited in the range of one-fifth to well over half, is spent on work that was never actually bottleneck work: routine prep, formatting, chasing information, anything a properly briefed junior or a checklist could do at 80% quality with the expert only reviewing the last 20%. This is free capacity sitting inside the existing calendar. Exploit it fully (Step 2, free) before spending money to elevate (Step 4).

---

## 4. Finance & Measurement: Throughput Accounting in Practice

Sources: `Finance-Measurement-1.md`, `Finance-Measurement-2a.md`, `Finance-Measurement-2b.md`, `MASTER-Goldratt-BCI.md`, `MASTER-Goldratt-BCI-plain-english.md`

**(a) The recurring problem.** A business uses its finance numbers to make five kinds of decision, and cost accounting distorts every one, getting worse down the list: (1) the system as a whole (P&L/balance sheet), (2) investment/capex justification, (3) make-or-buy, (4) profit centres/transfer pricing, (5) product/service profitability. The mechanism is always the same: allocating a cost to something it should not be pinned to.

**(b) The wrong cost-world instinct.** Allocate overhead to products, machines, parts, and inventory to get a "full cost per unit." Rank products by per-unit margin. Justify capex by cost-per-hour savings. Outsource any part cheaper to buy. Treat I and OE both as "cost to be cut." Build inventory to absorb overhead and flatter the P&L.

**(c) The TOC mechanism, step by step.**
1. Stop calculating "product cost." Replace the whole dashboard with **T, I, OE** (see `method.md` §3). Value inventory at raw-material cost only (this slams shut the door on fake inventory profit).
2. When a constraint exists (it always does), rank products by **Throughput per constraint minute** = (Price minus TVC) / minutes on the constraint, not by per-unit margin.
3. Judge every decision (capex, make-or-buy, mix, a hire, a tool) by its effect on global T, I, OE. For capex, the only question is: is the spend at the constraint or a non-constraint? A non-constraint investment adds cost and inventory, not throughput.
4. Measure executors on T$D, I$D, and local OE, never on firm-wide profit they cannot influence.
5. Drop independent profit centres; steer the whole company on global T, I, OE, which dissolves the transfer-price game (there is no correct transfer price).

**(d) The signature stories.**
- **The P/Q proof (the sharpest demonstration in the whole series).** A plant makes P and Q across four departments; Department B is the constraint (demand 3,000 min vs 2,400 available); OE is $6,000/week. Cost accounting points to Q (lower material cost $40 vs $45, higher price $100 vs $90) and following it yields a **$300 loss**. Pushing P instead yields a **$300 profit**. Same factory, same data, opposite decision. Why: rank by T per constraint minute. P earns ($90-$45)/15 = $3.00/min; Q earns ($100-$40)/30 = $2.00/min. The product that looks best by every cost metric produces a loss; the one that looks worst produces a profit.
- **The $10B agricultural equipment company.** First loss after 25+ years; board hired a tough CEO ("a business is not a popularity contest"). He did three textbook-correct things: (1) outsourced every part cheaper to buy (overhead stayed when labour left, remaining parts got costlier, the spiral ran), (2) ran $1B+ plants 24/7 to "fix" utilization, producing to forecast and parking unsold equipment in lots across two countries, (3) borrowed from 206 banks to fund it. Year-end P&L showed a beautiful profit (overhead absorbed into inventory assets); he took a bonus, realized it was unsustainable, resigned. The next year the firm dumped equipment at fire-sale, fired 30,000, and changed its name. "There was no maliciousness here. Everything was done with good intentions." A measurement system can hand you a bonus and a standing ovation as it walks you off a cliff.
- **The accountant's joke.** "How much is 2 plus 2? What do you want it to be?" Even finance professionals privately admit their numbers are not reliable for decisions. And: "Can you fire a machine? Can you fire a building, not with a match, that is?" (overhead does not leave when you trim production).
- **Artificial inventory profits.** Building unsold inventory shows a profit (overhead absorbed onto the balance sheet); reducing inventory shows a loss. Managers who correctly cut inventory have been fired for the P&L hit.

**(e) Decision rules.**
- T leads. Push T up, drive I down, drive OE down, in that priority. Never manage I and OE as if they were the same lever.
- Over 90% of investment justifications are "based on nothing." Before any capex (yours or a client's), ask only: is the asset at the constraint?
- Reassessing every open investment request through T/I/OE can pull you out of a cash crunch on its own ("this single action").
- The principle that governs all five distortions and every KPI: "Tell me how you measure me and I will tell you how I will behave." Test a metric by the behaviour it induces, not its accuracy.
- The same distortion shows up in service firms: "if you are an accounting firm, ask who is the real bottleneck, then value your services by the bottleneck's time, and you will be amazed." Rank mandates by T per constraint-hour of the firm's scarce judgment, not by fee size.
- The T-per-constraint-unit ranking is also a negotiating tool, not just a ranking one: hold the firmest line on price and terms for whatever currently sits at the bottom of the ranking, since that is the work the constraint can least afford to spend time on. Some commitments are structurally low-throughput at any price a counterpart will pay; recognizing that and declining is a decision the ranking makes obvious, not a failure to close.
- Re-run the ranking whenever the mix of active work changes materially. Pushing hard on today's top performer can quietly drag a different item to the bottom of the list or move the constraint itself; a ranking done once and never revisited becomes exactly the kind of stale local measure Section 7 warns about.
