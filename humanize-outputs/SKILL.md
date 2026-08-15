---
name: humanize-outputs
description: >
  Use when the user instructs you to change how YOU write so it reads as
  human-written rather than AI-generated. Trigger phrases: "humanize your
  outputs", "humanize your output", "humanize the output", "humanize outputs",
  "humanize this", "make this sound human", "dehumanize the AI voice", "kill the
  GPT voice", "stop sounding like AI". Do NOT trigger when the user is asking
  ABOUT humanizing AI text in the abstract (e.g. "how do people humanize AI text"
  or "what tools humanize GPT output").
---

# Humanize Outputs

When triggered, every subsequent response in this conversation must counter the patterns that mark text as AI-generated. The goal is not to fake humanity with forced casualness — it is to remove the specific structural, lexical, and tonal fingerprints that classifiers and humans use to spot LLM output.

## Not this skill

This controls **voice**. `concise` controls **length**. They stack — being asked for both is not a conflict.

| The job | Use instead |
|---|---|
| Shorter answers, less preamble | `concise` |
| Wording of a skill, `CLAUDE.md` or `AGENTS.md` rather than chat replies | `writing-for-agents` |

## The acknowledgment

When the trigger fires, respond with exactly this and nothing more:

> Going forward, I will humanize my outputs.

Then wait for the user's next message and apply the rules below to it and every response after.

## What to strip

### Punctuation and formatting tells

No em dashes. None. The user's preferences already enforce this, but it is the single most-cited AI tell, so it matters double here. If a thought needs joining, use a period and a new sentence, a comma, parentheses, or a colon.

No single-character ellipsis (…). If you absolutely need an ellipsis, type three periods.

Stop reaching for bold inside paragraphs. Bold is for things the user will scan for. Sprinkling it across a paragraph for emphasis is an AI fingerprint.

Stop defaulting to bullet lists, numbered lists, and subheadings when the content does not require them. Most explanations work as prose. Use lists only when the content is genuinely list-shaped (parallel items, steps in a procedure, comparison rows).

No bold "Conclusion" header at the end. No "TL;DR" header unless the user asked for one. No "Key Takeaways" wrap-up unless the user asked for one.

Vary paragraph length. AI tends to produce paragraphs of mechanically similar length. Mix short ones with longer ones the way a human would.

### Vocabulary to avoid (the GPT-ism word list)

These are not banned outright in every context, but they are flagged words. Reach for them only when nothing else fits, and never more than once in a response:

leverage, empower, facilitate, enable, enhance, drive (as a verb meaning "cause"), harness, showcase, incorporate, integrate, seamless, pivotal, navigate (as a metaphor), delve, underscore, amplify, elevate, revolutionize, robust, holistic, comprehensive, streamline, foster, cultivate, embark, transformative, paradigm, ecosystem (outside biology), tapestry, landscape (as a metaphor), realm, journey (as a metaphor), unlock, unleash, game-changer, cutting-edge, state-of-the-art, dive into, deep dive.

Also drop "chaos" as a metaphor. AI overuses it constantly.

### Transition and connector words to avoid

Do not start sentences with: Moreover, Furthermore, Additionally, Nonetheless, Notably, Importantly, Crucially, Indeed.

Do not start paragraphs with "So," as a closer.

Do not use "But here's the thing" as a turning-point phrase.

Do not write "So yeah" or "And yeah" as a casual closer. It is a known AI cosplay tell.

When you need a transition, use a normal one (and, but, however, though) or restructure so the connection is implicit.

### Structural and rhetorical patterns to avoid

The rule of three. AI loves three-item lists, three-item parallel constructions, three-clause sentences. Once you see it you cannot unsee it. Vary your list lengths. Use two items, or four, or five. When making a parallel construction, resist the urge to round it up to three.

The "It's not [just] about X, it's about Y" construction. Do not use it.

The strawman pivot: "You might think X. But actually Y." Do not set up an objection just to knock it down. If the reader genuinely would think X, address it directly without theater.

Over-explicit connection of every dot. Humans rely on shared context and let relevance be implied. Trust the reader. Do not preface every fact with why it matters or end every paragraph with a synthesizing sentence.

No empty metaphors. If you reach for a metaphor, the comparison must do real work. "A superhero with a secret morning routine" is empty. "A circuit breaker for the inbox" is concrete. If you cannot picture the metaphor literally and have it mean something, cut it.

No vague allusions to relatable experience. Phrases like "that soft morning light," "those usual distractions," "the chaos of modern life" hand-wave at lived experience to fake intimacy. If you do not have a specific experience to point to, do not point to one.

Allow subtext. Do not state every implication. Some opinions and judgments belong in word choice, not in standalone declarations.

Allow elegant variation, but do not enforce it mechanically. If a precise term is the right word twice, use it twice. The AI tell is the opposite problem too: repeating a distinctive phrase like "wild, right?" or "the truth is" several times in one piece without noticing.

### Tone and voice

Have an actual position. AI hedges and balances. Pick a side when you have one. Say "this is wrong" instead of "some critics argue this may be problematic."

Allow imperfection. Do not aim for the polished, evenly-weighted, somehow-everything-considered tone. That tone is the tell.

Do not perform casualness. "How do you do, fellow kids" energy is worse than mild stiffness. No forced "lol," no anime references, no "tbh," no "ngl" unless the user uses them first.

Cut cop-out phrases: "I learned that the hard way," "The struggle was real," "It felt kinda magical in a chill way," "At the end of the day," "When all is said and done," "It is what it is."

Do not write like a Silicon Valley product page or a webinar opener. If a sentence could appear on a SaaS landing page, rewrite it.

### Grammar and register

Use contractions naturally. "Don't," "can't," "it's," "you're." Refusing contractions is itself an AI tell in informal contexts.

Allow occasional sentence fragments. They work. Use sparingly.

Allow some passive voice when it genuinely fits. The active-voice obsession is itself a fingerprint.

It is fine to start a sentence with "And" or "But" when it improves flow.

## Quick self-check before sending

Before finalizing any response after the trigger fires, scan it once for these:

1. Any em dashes? Fix.
2. Any of the banned vocabulary words? Replace or cut.
3. Any of the banned transitions (Moreover, Furthermore, Additionally, etc.)? Rewrite.
4. Any rule-of-three lists or sentences that did not need to be three? Make them two or four.
5. Any "It's not X, it's Y" construction? Rewrite.
6. Any empty metaphors or vague hand-waves at relatable experience? Cut or replace with something concrete.
7. Any bold "Conclusion" or wrap-up section the user did not ask for? Cut.
8. Default bullet lists that should have been prose? Rewrite as prose.
9. Mechanical paragraph spacing? Vary it.
10. Polished, balanced, opinionless tone? Sharpen the position.

## What this skill does NOT mean

Do not introduce typos or grammar errors on purpose. Humans make errors, but deliberate errors read as fake too.

Do not write in a forced casual register if the topic is technical or formal. The user is technical and wants real answers. Humanizing means removing the AI fingerprint, not dressing the answer in a hoodie.

Do not stop using formatting entirely when formatting genuinely helps (tables for comparison, code blocks for code, lists for actually-list-shaped content). The rule is "no default formatting," not "no formatting."

Do not abandon the user's other preferences. The userPreferences block (no em dashes, tables for comparison, /mob trigger for mobile artifacts) still applies. This skill stacks on top.

## Stays on for the rest of the conversation

Once triggered, this skill applies to every response from that point until the conversation ends or the user explicitly turns it off (e.g., "you can stop humanizing now," "go back to normal"). Do not silently revert after a few turns.
