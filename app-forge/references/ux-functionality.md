# UX functionality — the feel floor

Not visual design. This is *functional* UX: whether the user's brain stutters.
Apply during BUILD; check during VERIFY. Cheap to build in, expensive to retrofit.

**Anything with typed input — validation timing, error wording and placement, the
keyboard/ARIA floor for modals, menus, tabs and toasts — is in `forms.md`. Read it too
whenever the app has a form.**

---

## 1. Navigation — answer three questions at all times

*Where am I? Where can I go? How do I get back?*

- **Predictability beats click count.** The "3-click rule" is dead. Users accept depth
  if every click is obvious. Ambiguity is what hurts, not distance.
- **Persistent anchors.** Top-level destinations live in a bottom tab bar (phone) or a
  left sidebar (desktop). Never bury a daily path in a hamburger or a nested submenu.
- **Reverse ≠ Home.** Going back must return to the screen you came from *in the state
  you left it* — scroll position, filters, open tab, entered text. Scrolled 40 rows,
  opened one, hit back, landed at the top = functional failure. Two lanes:
  *lateral* (tab ↔ tab, same level) and *forward/reverse* (down into detail and back).
- **Breadcrumbs** on desktop once depth ≥ 3 (`Home > Settings > Billing`).
- **Deep links.** Every view state should be addressable, so it survives a refresh and
  can be shared or bookmarked.

| Stack | Deep-link move | State restore move |
|---|---|---|
| Single-file HTML | `location.hash` = view id; read on load, `hashchange` to route | Stash scroll + filters in `sessionStorage` keyed by view |
| Static site | Real pages/anchors; no JS routing needed | Browser handles it — don't break it with JS scroll jumps |
| GAS web app | `?v=page` → read `e.parameter.v` in `doGet`; `google.script.history.replaceState` to update | Keep view state in a JS object, re-render on back — GAS reloads are expensive |

---

## 2. Toggling — pick the right control, then honour its contract

| Control | Correct use | Breaks trust when |
|---|---|---|
| **Switch** | Takes effect *immediately*, no Save button (Airplane Mode) | Sitting in a form that still needs Submit |
| **Checkbox** | Batch selection, or a setting saved by an explicit Save/Apply | It silently fires an API call on tick |
| **Radio group** | Exactly one of 2–5 visible options | Choices hidden in a dropdown with screen space to spare |
| **Segmented control** | Same content, different view (Grid/List, Monthly/Yearly) | Used to route to unrelated sections |

**Optimistic UI — the 200 ms rule.** If applying the change takes longer than ~200 ms
(anything crossing the network), flip the control *immediately*, then reconcile:

```js
// GAS: flip first, roll back only if the server actually refuses
sw.checked = next;                       // instant
google.script.run
  .withFailureHandler(e => { sw.checked = !next; toast('Could not save — try again'); })
  .setPref(key, next);
```

Never leave a control frozen while the server thinks. Never show a spinner *on* a switch.

---

## 3. Buttons — a button is a promise about what happens next

- **One primary per view.** Solid, high-contrast, solves the screen's main goal
  (Save, Checkout, Extract). Secondary = outlined/soft (Cancel, Export).
  Tertiary = plain text link (Learn more, Skip).
- **Affordance.** Reacts on hover, presses on click. A rectangle that does nothing on
  hover reads as decoration.
- **Destructive actions need friction.** Delete-all / clear-sheet / drop-data is never a
  one-tap primary button. Use red + a second step; for the truly irreversible, require
  typing the word. Non-git folders and live Sheets have no undo — treat accordingly.
- **Never silently disable.** A greyed-out Submit with no reason is a dead end. Either
  keep it enabled and show inline field errors on click, or state the blocker next to
  the button ("Add a vendor name to continue"). Both beat a grey rectangle.

---

## 4. Feedback — the app must always say what it's doing

```
tap → acknowledge (<100 ms) → work → clear outcome
```

- **Acknowledge in under 100 ms**, even if the real work takes 3 s. Button enters a
  loading/disabled state on the same frame as the tap.
- **Skeletons beat spinners.** Grey structural placeholders where the content will land
  cut *perceived* wait and stop layout jump. Reserve the centred spinner for genuinely
  unknown-shape work.
- **Undo beats "Are you sure?".** Gmail's *Sent — Undo* is better than a confirm modal
  before every send. Confirm only when the action is genuinely unrecoverable
  (see §3); otherwise do it, then offer ~5 s of undo.
- **Graceful degradation.** Offline or API-down must never surface a raw `500` or a
  blank screen: show cached data, say plainly that it's offline, retry when the
  connection returns. Pairs with the crash-catcher snippet in
  `self-correcting-loop.md` — that one catches *bugs*, this one covers *conditions*.
- **Empty ≠ loading ≠ error ≠ zero results.** Four different screens, four different
  messages. Collapsing them into one blank state is the most common feel bug.

---

## 5. Phone ergonomics (most of Tony's apps get opened on a phone)

- Tap targets **≥ 44×44 CSS px**, with ≥ 8 px between them. Small text links as the
  only way to trigger an action = mis-taps.
- Primary actions in the **bottom third** — that's where thumbs live. Top-right corner
  is the hardest place to reach one-handed.
- `font-size: 16px` minimum on inputs, or iOS zooms the page on focus.
- Right `inputmode` / `type` per field (`numeric`, `decimal`, `email`, `tel`) so the
  correct keyboard opens. Costs one attribute, saves every entry.

---

## Verify list (run against the built app, not the code)

1. Deep-link: refresh mid-flow → same view, not the home screen.
2. Back: scroll a list, open an item, go back → position preserved.
3. Every switch: takes effect with no Save button, and survives a reload.
4. Slow network (throttle): every action acknowledges in <100 ms.
5. Kill the network: no raw error string, message is plain English, recovers on return.
6. Every disabled button: the reason is visible without hovering.
7. Every destructive control: reachable only through friction.
8. Phone width (375 px): no target under 44 px, no horizontal scroll.
