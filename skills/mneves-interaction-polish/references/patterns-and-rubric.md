# Interaction polish patterns and rubric

On-demand companion to `mneves-interaction-polish`. Pick only the platform recipes matching the
target repository's detected stack. Numeric durations, scales, and distances are calibrated
starting points—adapt them to the product's tone and existing design tokens.

## 1. Concentric corner radii

Equal corner radii on nested rounded containers create pinched, uneven spacing at the corners.
For uniform circular corners, derive the inner radius from the actual rendered inset between the
outer and inner boundaries:

```text
innerRadius = max(0, outerRadius - inset)
```

where `inset` equals padding plus the border width **only when that border occupies layout
space** (non-zero rendered border style on web; non-overlay stroke on native).

### Edge cases

| Case | Rule |
|---|---|
| `outerRadius = 24`, `padding = 8`, no border | `innerRadius = 16` |
| `outerRadius = 24`, `padding = 8`, `1px solid` border | `innerRadius = 15` |
| `border-width: 1px` with `border-style: none` | Effective border is `0` — do not subtract `1px` |
| Native overlay border (does not push content inward) | Use layout inset only, not stroke width |
| `inset >= outerRadius` | Clamp `innerRadius = 0` (square inner corner) |
| Deep nesting (3+ levels) | Subtract each layer's inset cumulatively |
| Full pill (`9999px`) | Do not subtract from `9999px`; keep inner pill or cap by half height |

### Platform recipes

**CSS / Web**

```css
.card {
  --outer-r: 24px;
  --pad: 8px;
  --border-w: 1px;
  border-radius: var(--outer-r);
  border: var(--border-w) solid var(--border-color);
  padding: var(--pad);
}

.card-inner {
  border-radius: max(0px, calc(var(--outer-r) - var(--pad) - var(--border-w)));
}
```

**SwiftUI (iOS / macOS)**
- Prefer the platform's concentric container shape API where the deployment target supports it
  (for example `ConcentricRectangle`), or compute `max(0, outerRadius - inset)` in a shared
  layout constant passed into `RoundedRectangle(cornerRadius: ..., style: .continuous)` (note
  that continuous squircle corners are an approximation under simple subtraction).

**React Native / Expo**
- Store `outerRadius` and actual layout `inset` as shared tokens and pass
  `Math.max(0, outerRadius - inset)` to the inner view's `borderRadius` (adding
  `borderCurve: "continuous"` on iOS where supported).

**Android / Jetpack Compose**
- Compute `(outerRadius - inset).coerceAtLeast(0.dp)` and pass to `RoundedCornerShape(...)`.

## 2. 4-state action feedback and instant Undo

Use the 4-state machine **only for asynchronous mutations**. Synchronous toggles, local
filters, and navigation links should respond immediately without synthetic loading spinners.

| State | Visual & copy contract | Interaction & guard |
|---|---|---|
| `idle` | Clear action verb + target (e.g., `Log 250 ml`) | Ready to press; focusable |
| `loading` | Pending label + subtle indicator, **delayed ~150–200ms** on fast/optimistic actions to avoid flicker | Block duplicate submits immediately via in-flight lock / `disabled` / idempotency key; set `aria-busy="true"` as status only (it does not block clicks) |
| `success` | Brief confirmation + immediate visible update to domain state (e.g., counter/progress bar moves) | Announce concisely via live region; lock inline width and height (e.g., CSS grid-stacked labels in one cell) so siblings never shift |
| `error` | Plain cause + safe recovery action (`Try again`) | Claim data is preserved/queued **only** when code actually persists or queues it; avoid blind auto-retry when the original write's outcome is uncertain |

### Inline size-stability trick (CSS)

Stack state labels in a single grid cell so the button's inline width matches the widest label
without layout shift:

```css
.btn-label-stack {
  display: inline-grid;
  place-items: center;
}
.btn-label-stack > * {
  grid-area: 1 / 1;
}
.btn-label-stack > [data-hidden="true"] {
  visibility: hidden;
}
```

### Undo strategies and concurrency guards

Pick the strategy matching data integrity risk:

1. **Optimistic update + compensating rollback:** Update UI immediately, show a non-blocking
   toast/snackbar with `Undo`, and revert both UI state and persisted store (or call the reverse
   endpoint) if `Undo` is tapped.
2. **Delayed cancelable commit:** Hold a brief local timer before sending the irreversible write;
   tapping `Undo` cancels the timer cleanly with zero network side effects. Use only when users
   cannot lose the action on abrupt tab/app close (or persist the pending queue first).

**Required concurrency & reachability guards:**

- **In-flight Undo:** Marking a client operation ID canceled suppresses late UI updates, **not**
  an already-dispatched server write; a compensating delete arriving before the write commits can
  no-op and let the action reappear after reload. Require confirmed server cancellation, an
  ordered compensating operation **after** the original write settles (serialized per operation
  ID), or equivalent server-side sequencing/tombstoning before treating rollback as complete.
- **Multiple rapid actions:** Scope each `Undo` toast to its own operation ID (never blind
  "pop last" if responses arrive out of order).
- **Failed rollback & reload check:** If the compensating rollback fails, reconcile UI to actual
  server/store state and surface an error—verify the undone state survives a full reload.
- **Keyboard/screen-reader reachability:** Pause auto-dismiss timers on **both** hover and
  keyboard focus (web and mobile equivalents where applicable), and keep the toast long enough
  to reach `Undo` without stealing focus.

### Accessibility announcements

- Web: expose transient confirmation and error summaries via `role="status"` +
  `aria-live="polite"` (or `role="alert"` for urgent blocking errors). Do not steal focus onto a
  non-blocking toast.
- Mobile: trigger a concise platform announcement when the visible change might be missed by a
  screen reader, and ensure `Undo` remains reachable before auto-dismissal.

## 3. Tactile press, haptics, and reduced motion

Calibrate press mechanics to the declared product tone.

| Tone | Default press response | Use when | Avoid |
|---|---|---|---|
| `calm-utility` | Subtle scale (~`0.97`, never below `0.95`) or tint/opacity shift, ~100–140ms ease-out | Productivity, B2B, finance, settings, dashboards, pro tools | Bouncy overshoot, deep 3D shadow lips |
| `playful-habit` | Stationary hit box with inner face translating downward to collapse a reserved bottom lip | Frequent daily consumer habits, learning, casual wellness | High-stakes destructive/money confirmations |

### Web CSS recipes

**Subtle (`calm-utility`) — stationary hit box, inner visual scale**

Keep the outer `<button>` hit area fixed and scale an inner visual element so a press near the
original edge never shrinks out from under the pointer before release:

```css
.btn-subtle {
  background: transparent;
  border: 0;
  padding: 0;
  cursor: pointer;
}
.btn-subtle-face {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: transform 120ms cubic-bezier(0.2, 0, 0, 1), background-color 120ms ease;
}
.btn-subtle:active:not(:disabled) .btn-subtle-face {
  transform: scale(0.97);
}
@media (prefers-reduced-motion: reduce) {
  .btn-subtle-face {
    transition: none;
  }
  .btn-subtle:active:not(:disabled) .btn-subtle-face {
    transform: none;
    filter: brightness(0.95);
  }
}
```

**Physical lip (`playful-habit`) — stationary hit box, reserved lip space**

Translate an inner face inside a stationary `<button>` that reserves `--lip` via `padding-bottom`,
preventing `:active` pointer-slip flicker, `overflow: hidden` clipping, and sibling overlap:

```css
.btn-tactile {
  --lip: 5px;
  background: transparent;
  border: 0;
  padding: 0 0 var(--lip);
  cursor: pointer;
}
.btn-tactile-face {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 var(--lip) 0 var(--btn-shadow);
  transition: transform 90ms ease, box-shadow 90ms ease;
}
.btn-tactile:active:not(:disabled) .btn-tactile-face {
  transform: translateY(var(--lip));
  box-shadow: 0 0 0 var(--btn-shadow);
}
@media (prefers-reduced-motion: reduce) {
  .btn-tactile-face {
    transition: none;
  }
  .btn-tactile:active:not(:disabled) .btn-tactile-face {
    transform: none;
    box-shadow: 0 var(--lip) 0 var(--btn-shadow);
    filter: brightness(0.94);
  }
}
```

### Native haptics (mobile only, optional)

| Platform | API | Guideline |
|---|---|---|
| iOS SwiftUI | `.sensoryFeedback(...)` | Subtle impact/success on primary logged action only |
| iOS UIKit | `UIImpactFeedbackGenerator(style: .light)` | Call `prepare()` only on genuine user-initiated flows |
| React Native / Expo | `expo-haptics` (if installed) | Fire on commit/success, guard web fallback |
| Android / Compose | `LocalHapticFeedback.current` | Use platform-standard constants sparingly |

Respect system Reduce Motion / haptics preferences. Never block the main action if haptics are
unavailable.

## 4. Origin-anchored spatial continuity

Menus, popovers, and tooltips should emerge from the **resolved placement after collision/flip
handling**—never from a hardcoded corner that points the wrong way when an overlay flips near a
viewport edge.

### Resolved-placement origin examples

| Source | `transform-origin` source |
|---|---|
| Radix Popover / Menu | `var(--radix-popper-transform-origin)` (or dropdown/context equivalent) |
| Base UI Popover / Menu | `var(--transform-origin)` |
| Custom positioned overlay (with edge flip) | Derive from resolved `data-side` + `data-align` (e.g., `top` -> `bottom ...`, `bottom` -> `top ...`) |
| Fixed non-flipping trigger | Static edge/corner matching trigger (`top right`, `bottom left`, etc.) |

### Web CSS example (closed state immediately keyboard-inert & unclickable)

Apply the HTML `inert` attribute (or unmount / `hidden`) **synchronously** when closing begins
and restore focus appropriately; `pointer-events: none` alone does not block keyboard focus, and
a delayed `visibility` transition keeps `visibility: visible` during exit. Without a `visibility`
transition (as below), closed controls hide immediately at `t = 0` (no fade-out). If you want a
visible exit fade, add `visibility 150ms allow-discrete` (and `100ms` under reduced motion)
**only** together with synchronous `inert` on `[data-state="closed"]`:

```css
.menu {
  transform-origin: var(--radix-popper-transform-origin, var(--transform-origin, top right));
  transition: transform 150ms cubic-bezier(0.2, 0, 0, 1), opacity 150ms ease;
}
.menu[data-state="closed"] {
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transform: scale(0.94);
}
.menu[data-state="open"] {
  opacity: 1;
  visibility: visible;
  pointer-events: auto;
  transform: scale(1);
}
@media (prefers-reduced-motion: reduce) {
  .menu {
    transition: opacity 100ms ease;
  }
  .menu[data-state="closed"] {
    transform: none;
  }
}
```
(*Set `inert` synchronously when closing—especially if adding a delayed exit transition—so
`Tab` can never enter closing controls.*)

On native stacks, prefer platform anchor-aware primitives (SwiftUI `.popover` /
`matchedGeometryEffect`, Compose `DropdownMenu` / `animateContentSize`) and honor platform
Reduce Motion settings.

## 5. Proven primitives and semantic contracts

Inspect already-installed packages first. Propose a dependency only when a complex hand-rolled
widget lacks gestures, snap physics, positioning/collision, or accessibility—and wait for
approval. Keep each widget's keyboard/ARIA contract distinct:

| Widget type | Required semantic & keyboard contract |
|---|---|
| **Modal dialog / bottom sheet** | Focus containment (trap), `Escape` dismiss, restore focus to trigger, inert background |
| **Menu / dropdown** | Arrow-key roving focus, `Enter`/`Space` activate, `Escape` and outside-click dismiss; restore focus to trigger on `Escape` (not when the user clicks another control or tabs away, which must preserve the new focus destination) |
| **Popover (non-modal)** | Resolved edge placement, `Escape` dismiss, clear trigger association; focus trap only if explicitly modal |
| **Toast / Undo snackbar** | `role="status"` / `aria-live="polite"`, pause auto-dismiss on hover and focus, never steal focus |

| Platform | Bottom sheets / drawers | Dialogs, menus, popovers | Notifications / Undo toast | Motion / gestures |
|---|---|---|---|---|
| **Web / React** | `Base UI Drawer` (`@base-ui/react`) for new installs needing built-in dialog accessibility, or `react-modal-sheet` **only** when paired with an accessible dialog integration (its upstream accessibility guide leaves focus trap, Escape, and focus restoration to the consumer). Configure explicit drag/snap thresholds to match desired spring-back. Avoid recommending `vaul` for new projects (upstream README marks it unmaintained; on existing installs, note its default `closeThreshold` is `0.25`, so halfway drag dismisses unless configured higher) | `@radix-ui/*`, `@base-ui/react`, or `shadcn/ui` | `sonner` (non-blocking stack + action button) | `motion` (or CSS transitions/WAAPI for simple states) |
| iOS / SwiftUI | `.sheet` + `.presentationDetents` | `.popover`, `.menu`, `.confirmationDialog` | Custom overlay banner / `.overlay` with live announcement | SwiftUI `withAnimation` / `.sensoryFeedback` |
| React Native / Expo | `@gorhom/bottom-sheet` | Native modals / platform sheets or installed headless primitives | Existing toast provider or minimal accessible overlay | `react-native-gesture-handler` + `react-native-reanimated` |
| Android / Compose | Material 3 `ModalBottomSheet` | Material 3 `DropdownMenu`, `AlertDialog` | `SnackbarHost` (built-in action + Undo) | Compose `animate*AsState` / `AnimatedContent` |

Installing a library supplies reliable mechanics (drag thresholds, spring-back, collision flips,
and—for full accessibility primitives, not gesture-only wrappers like `react-modal-sheet`—Escape
handling and focus restoration), not finished product craft. Always layer levers 1–4 and
product-specific copy on top.

## 6. Audit and polish report template

Report by **component pattern plus every violation** (not every repetitive DOM instance).

```markdown
## Interaction polish report — <scope>

- **Mode:** Audit (read-only) | Polish (bounded edits)
- **Platform / stack:** <e.g., React + Tailwind, SwiftUI iOS, Compose>
- **Declared tone:** calm-utility | playful-habit — <one-line rationale>
- **Installed primitives found:** <list from manifest>

### Per-lever summary (by component pattern + violations)

| Lever | Component pattern / violation | Status | Finding or change |
|---|---|---|---|
| 1. Concentric radii | | applied / finding / compliant / N/A | |
| 2. 4-state feedback & Undo | | | |
| 3. Tactile press & haptics | | | |
| 4. Origin-anchored continuity | | | |
| 5. Proven primitives | | | |

### Dependency proposals (none installed without approval)

- <none | package name, gap it solves, native/installed alternative checked>

### Verification evidence

| Check | Status | Notes |
|---|---|---|
| Concentric radius math (rendered inset) | Observed live / Static / Test / Unverified | |
| Async 4-state + delayed loading + width/height stability + double-tap guard | | |
| Undo race safety (in-flight / rapid taps / reload) + hover/focus pause | | |
| Press feedback (stationary hit box, normal + reduced motion) | | |
| Resolved-origin overlay + closed inert/unclickable + widget-specific ARIA/keys | | |
| Draggable sheet spring-back threshold + dismiss | | |
| Desktop + mobile viewport check | | |
| Physical-device haptics | | |
| Repo lint / typecheck / tests | | `<exact command -> result>` |
```

## Provenance

Synthesizes and extends the five interaction-craft techniques demonstrated in Shiply's
*"How to Make Your App Worth Paying For (5 Design Secrets)"* (`https://youtu.be/RT4EVCzqbpU`),
adding actual-inset radius geometry, async-only 4-state feedback with server-reconciled Undo,
stationary tactile hit-box CSS, collision-aware origin and synchronously inert closed overlays,
distinct widget ARIA contracts, reduced-motion parity, maintained cross-platform primitive
guidance (noting `vaul` is unmaintained upstream), and mutation-safe live interactive
verification requirements.
