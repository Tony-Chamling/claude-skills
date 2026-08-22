# Getting leverage out of AI in operations

Read this for tool choice, budget, practical use cases, prompting, and the privacy
settings that matter when business data is involved.

## Contents
- [The AI Impact Equation](#the-ai-impact-equation)
- [Operating system vs product](#operating-system-vs-product)
- [Tool choice and budget](#tool-choice-and-budget)
- [Working in parallel — the 5x mindset](#working-in-parallel--the-5x-mindset)
- [Proven use cases](#proven-use-cases)
- [Skills vs memories](#skills-vs-memories)
- [Prompting and troubleshooting](#prompting-and-troubleshooting)
- [Capturing lost intelligence](#capturing-lost-intelligence)
- [Privacy and brand](#privacy-and-brand)
- [Decision rules](#decision-rules)

---

## The AI Impact Equation

The 2026 framing: AI is a **10x to 100x multiplier of skills you already have**, and
the multiplier is set by three inputs.

> **AI Impact = Time × Domain Knowledge × Money**

- **Time** — time given to AI, or time saved by consuming distilled information
  instead of raw material.
- **Money** — the budget tier unlocks capability. Do not agonise over token limits;
  top up, because the return shows up as productivity.
- **Domain Knowledge — the most critical factor.** You do not need "prompt
  engineering". A pilot using aviation terminology gets a better result than a
  layperson asking the same question, because the vocabulary carries the precision.

It is a product, not a sum: a large budget with no domain knowledge multiplies by
something close to zero. That is why the advice is to deepen the domain, not to
collect prompt tricks.

---

## Operating system vs product

ChatGPT, Gemini and Claude are **products**. The AI itself is the underlying
**operating system**. As of 2026-05-02 the shift described was from "a head in a box"
to an **agent with hands and legs** — able to use WhatsApp, spreadsheets and ERPs
rather than only talk about them.

**Hiring frame:** treat a subscription like hiring staff. A Pro plan (~₹2,000/month)
is a part-time intelligent worker. **Do not upgrade to the top tier until you have
actually hit the limits of the one below.**

**The real value** is doing things that were previously unaffordable — the equivalent
of an in-house lawyer, content creator and market-intelligence function, past a
barrier the source puts at ₹50 lakh.

---

## Tool choice and budget

**Invest in the foundational companies; don't get distracted by wrapper tools.** The
three named:

1. **Google** — NotebookLM
2. **OpenAI**
3. **Anthropic** — Claude

The reasoning behind avoiding wrappers is that a wrapper's capability is bounded by
the model underneath it, while its price and its data handling are not.

---

## Working in parallel — the 5x mindset

**Stop doing one thing at a time.** Delegate to several tools simultaneously —
NotebookLM researching while Claude codes while you present. The framing is
distillation: you consume the concentrated output of larger models rather than
sitting through the raw material.

The practical version of this: when one tool is working, open another window and
start the next thing. Waiting is the waste.

---

## Proven use cases

Demonstrated live in the workshops, so these are evidenced rather than speculative:

- **NotebookLM for deep research.** Upload large volumes — 20 books at a time — to
  expand domain knowledge fast. A generated podcast on wasted marketing spend was
  interrogated live to surface a specific copywriting system.
- **Claude Artifacts for instant tools.** A guided reading-pacer tool was built on
  the spot to hold 300 WPM and suppress subvocalisation. The point is the latency:
  idea to working tool inside a session.
- **AI agents for procurement.** The Vendor Quotation Analyser took a two-day manual
  task to minutes: fed two portable-cabin quotations, it checked the vendors against
  websites, Justdial and IndiaMart for red flags, compared the quotes, surfaced
  hidden costs (50% balance before delivery, missing workstation chairs), and drafted
  a negotiation email asking for specific upgrades.
- **SOP training videos.** Upload SOPs to AI video generators to produce training
  material; Loom for screen/camera capture, Zoom as the zero-learning-curve fallback.
- **System visibility dashboards.** Real-time operational dashboards — the example
  given was live monitoring of a Vietnamese dam's water levels and brownout risk —
  applied to supply chains to make operations predictable.
- **Retail NLP bots.** A jewellery-store WhatsApp bot where the customer types "I'm
  looking for a gold necklace with square gemstones" instead of pressing 1. It
  searches backend inventory (S3 or Google Sheets) and replies with images, pricing,
  links and automated voice notes.
- **Google Forms generation.** Use Chrome extensions or Google's built-in AI to
  generate forms rather than building them by hand.

---

## Skills vs memories

**Automatic memories cause unintentional bias** — mention a colour once and the model
starts favouring it. Dedicated **Skills** are cleaner because their content is
explicit and inspectable.

**Use a manual trigger** — something like `/update` — so the assistant only revises a
skill when explicitly told to, rather than silently accumulating drift.

**Downloading skills instead of learning them:** rather than spending years acquiring
a capability, have the AI define the internal language of the domain first — ask it
to write out the vocabulary of accounting, say — then instruct it to use that
document to act as the expert. The definition step is what raises the Domain
Knowledge term in the impact equation.

---

## Prompting and troubleshooting

**When a model fails your prompt** — you asked for a strategy and got research — do
not assume you need to chain models together. Paste the failing prompt into a
*different* LLM and ask:

> "I asked for this specific result but got this instead. Where is the gap in my
> prompt?"

This works because the second model reads your prompt as a reader rather than as an
executor, and prompt failures are usually ambiguity you cannot see.

**Humanising outputs:** always prompt so generated text reads naturally rather than
in the default register.

---

## Capturing lost intelligence

When you speak or give instructions, that intelligence vanishes unless it is
recorded. The workshop's example is a dedicated capture device (PLAUD) clipped to a
phone: one button records a conversation, a doctor's visit, or instructions to an EA,
then feeds it to AI for transcription and fact-checking.

**Software equivalent:** voice-to-text tools such as SuperWhisper or Whisperflow for
quick capture.

---

## Privacy and brand

- **Disable "Help improve Claude"** (and the equivalent setting elsewhere) so
  proprietary business and sales data is not used for training.
- **Use per-tool email aliases.** Proton Mail can generate a unique alias for every
  AI tool, all funnelling to one inbox — so a leak or a sale of a list is traceable
  to its source and revocable individually.
- **Audit vendor privacy settings quarterly.** From the blueprint; settings change
  under you.
- **Avoid the monoculture.** AI tools train on overlapping data, so default output
  converges on the same voice. Consistently produce original written material — blog
  posts, internal notes — so the model has your specific narrative to draw on.
  Seed the engine with human-authored content to keep a distinct brand voice.

---

## Decision rules

- **If output quality is the problem** → raise Domain Knowledge, not budget. Define
  the domain's vocabulary first, then ask the question.
- **If you are hitting limits on a Pro plan** → then upgrade. Not before.
- **If a tool is a wrapper around a model you could use directly** → use the model.
- **If you are waiting for one tool to finish** → start the next task in parallel.
  Sequential use is the single biggest waste of the multiplier.
- **If a prompt failed** → ask a different model to find the gap in the prompt.
  Don't chain models to work around it.
- **If the data is proprietary** → training opt-out off, alias email, and check the
  setting again next quarter.
- **If automatic memory is on for business work** → prefer an explicit skill with a
  manual update trigger, so what the model "knows" stays inspectable.
- **Threshold: ~₹2,000/month Pro plan** ≈ one part-time intelligent worker. Budget
  against that comparison, not against software pricing.
- **Tell:** output that sounds like everyone else's means you are drawing from the
  monoculture and have not fed it anything of your own.
- **Tell:** an AI task that still takes two days was scoped as assistance when it
  should have been scoped as an agent.
