# Oracles — how you know it is actually a bug

An **oracle** is the principle by which you recognise a problem. It is the answer
to the question a developer will ask you within ten seconds of reading your
report: *"says who?"*

Without one you are asserting taste. With one you are reporting a defect, and the
argument moves from your credibility to the product's behaviour — which is where
it belongs.

## FEW HICCUPPS

The canonical set, from James Bach and Michael Bolton. Quoted from Bolton's own
write-up at <https://developsense.com/blog/2012/07/few-hiccupps>.

Each is a **consistency** we expect the product to hold. A violation is a bug.

| | Guideword | We expect the system to be… |
|---|---|---|
| **F** | Familiarity | *inconsistent* with patterns of familiar problems — if it resembles a bug you have seen before, look harder |
| **E** | Explainability | understandable enough that you can articulately explain its behaviour to yourself and others |
| **W** | World | consistent with things we know about or can observe in the world |
| **H** | History | consistent with past versions of itself |
| **I** | Image | consistent with the image the organisation wants to project — its brand, its reputation |
| **C** | Comparable products | consistent with systems that are in some way comparable |
| **C** | Claims | consistent with what important people say about it, in writing or conversation |
| **U** | User desires | consistent with what a reasonable user might want |
| **P** | Product | each element consistent with comparable elements *inside the same system* |
| **P** | Purpose | consistent with the explicit and implicit uses people will put it to |
| **S** | Statutes and standards | consistent with relevant laws, regulations and standards |

### The caveat that makes it usable

Bolton's own warning, and it is load-bearing: **all oracles are heuristic. They
may give inconsistent indications, and they contradict each other.** They are
fallible and context-dependent.

So an oracle does not prove a bug — it gives you a defensible reason to raise
one. When two oracles disagree (users want X, the spec claims Y), that conflict
*is* the finding. Report the conflict rather than picking a side silently.

Never lean on a single oracle for an important call.

## Turning a reaction into a finding

The move is always the same: you noticed something, now name which consistency
broke.

**"The dashboard feels slow."**
→ *World*: a human perceives delay above ~100ms and abandons above ~3s. Measured
cold: 4.2s to first paint on 500 rows.
→ Now it is a finding with a number.

**"This error message is bad."**
→ *Explainability*: the message is `Error: undefined`, from which neither the
user nor the developer can explain what happened or what to do next.

**"I'd have built this differently."**
→ No oracle. **Drop it**, or find the real one — does it violate *Product*
(inconsistent with how the rest of this codebase does the same job)? If yes, that
is a genuine finding. If you only prefer your way, it does not go in the report.

**"The totals look off."**
→ *Claims*: the README says totals include GST; row 14 excludes it.
→ Or *Product*: the summary tab and the detail tab disagree by ₹1,240 on the same
data. Internal inconsistency is one of the strongest oracles available, because
the product is convicting itself — no external standard needed.

**"It broke after the update."**
→ *History*: v1.2 accepted `.xlsm`; v1.3 silently skips those files with no
message. Regression, and a silent one.

## The oracle you will need most often here

For this user's work — invoice extraction, sheet automation, single-file tools —
**Product** (internal consistency) and **Claims** (does it do what it says) catch
the majority of real defects, because there is rarely an external spec to compare
against. Two views of the same number that disagree is nearly always a bug, and
never requires anyone's permission to be one.

## Choosing an oracle you cannot check is worse than none

If you cite *Comparable products* but have not looked at the comparable product,
you have invented authority. Either check it, or use an oracle you can actually
evidence. Reporting "most tools do X" from memory is exactly the failure mode
this user has been burned by before — see `failure-atlas.md`, Class F.
