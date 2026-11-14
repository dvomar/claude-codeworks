---
name: mdv-motion-ui
description: 'Rules for motion and visual style — when an animation earns its place, timing and springs, common patterns (press feedback, sheets, lists, route and shared-element transitions, scroll effects), implementation per stack, reduced motion, a performance budget, and which current visual trends fit which product. Use when adding or reviewing animations, transitions or micro-interactions: "přidej animace", "ať to žije", "moderní vzhled". Layout and breakpoints → /mdv-responsive-ui.'
---

# Motion UI and Visual Trends

Motion explains, it does not decorate. Every animation answers one question for the
user: what just happened, where did it come from, where did it go, or what should I
look at. A trend is a style option, never a requirement; accessibility and
performance veto both.

## 0. Priority order

1. Platform motion systems for native apps (SwiftUI springs, Material 3 motion scheme, Fluent/WinUI transitions).
2. The project's tokens and `docs/ui-ux/design-language.md` when it exists.
3. Duration and easing tokens in `${CLAUDE_SKILL_DIR}/../mdv-code-design-ui-ux/references/design-system.md` (`duration-fast` 100-150ms, `duration-base` 200-250ms, `duration-slow` 300-400ms, `easing-out`, `easing-in-out`). Use them; never invent a parallel scale.
4. These rules.

Before animating, check what the project already uses (Motion/Framer, GSAP, Lottie,
plain CSS, a `transitions.css`) and stay with it. Adding an animation library for one
transition is a NEVER.

## 1. Does it earn its place?

Animate only when the motion has one of these jobs. If none applies, ship it static.

| Job | Example |
|---|---|
| Feedback | button press, toggle, saved, copied, error shake |
| Orientation / continuity | sheet rises from its trigger, list item expands into detail, route push slides |
| State change | loading to content, empty to filled, number updates |
| Attention (rare) | new notification badge, one unmissable alert |
| Brand moment (rarer) | first-run onboarding, marketing hero, success celebration after a long task |

Frequency rule: the more often a user sees it, the shorter and quieter it must be. A
command run 200 times a day gets no motion beyond instant feedback; a once-a-month
success screen may celebrate. Keyboard-triggered actions in power tools: instant.

## 2. Timing, easing, springs

- Durations from the tokens. UI motion lives in 100-400ms; anything longer is a brand moment and must not block input.
- Entering decelerates (`easing-out`), exiting accelerates and is faster (about 70-80% of the enter duration), moving uses `easing-in-out`. Never `linear` for movement (only for progress bars and spinners).
- Distance scales duration: a dropdown moving 8px is `fast`, a full-screen sheet is `slow`.
- Stagger lists by 20-40ms per item, cap the whole sequence at ~300ms (animate the first 6-8 items, show the rest at once).
- Springs for anything the user drives or can interrupt (drag, swipe, sheets, toggles, shared elements): they keep velocity and retarget mid-flight. Curves for system transitions the user just watches.
- Overshoot/bounce only on small playful elements (a heart, a badge), never on large surfaces, text blocks or in work tools.
- Every animation is interruptible: a second click reverses or retargets from the current state, never queues or snaps back to start.
- Input is never blocked by motion. The UI responds on the first frame (pressed state) and the action fires immediately; the animation follows.

## 3. Pattern catalogue

| Pattern | Spec |
|---|---|
| Press feedback | scale to 0.97-0.98 or darken, `fast`, on pointer down (not click). Touch and kiosk: mandatory, it is the only confirmation the tap registered |
| Hover | color/elevation change `fast`; only inside `@media (hover: hover)`; never move layout |
| Focus ring | appears instantly; may fade, never slides |
| Toggle / checkbox | thumb slides with a spring, color crossfades; state readable without the motion |
| Dropdown, popover, menu | fade + scale from 0.95 with `transform-origin` at the trigger, `fast`; exit faster |
| Dialog, modal | fade backdrop + scale/translate the panel, `slow` max; focus moves when it opens, not after the animation |
| Bottom sheet / side sheet | slides from its edge, spring, follows the finger, dismiss by velocity |
| Toast / snackbar | slides in from its anchor edge, stays still while visible, auto-dismiss pauses on hover/focus |
| List insert / remove | new row expands height then fades in; removed row fades then collapses; neighbours move with FLIP/layout animation, never jump |
| Reorder / drag | lifted item scales up slightly with shadow, others make room live; single-pointer alternative exists (/mdv-responsive-ui section 6) |
| Expand / accordion | height via `grid-template-rows: 0fr -> 1fr` (or `interpolate-size` where supported), `base` |
| Tabs / segmented control | indicator slides between tabs; content crossfades, does not slide horizontally unless swipeable |
| Route / screen change | push = slide in from trailing edge, back = reverse; tab switch = crossfade, no slide |
| Shared element | thumbnail morphs into detail header (View Transitions, `matchedGeometryEffect`, Compose shared elements, WinUI ConnectedAnimation); max 2-3 named elements |
| Loading | skeleton matching final layout; shimmer subtle and off under reduced motion; skeleton to content crossfades, no layout shift. Spinner only for actions under ~3s or unknown layout |
| Optimistic update | apply instantly, animate the confirmation, on failure revert with a visible but calm error state |
| Number / status change | numeric roll or crossfade (`contentTransition(.numericText)`, `font-variant-numeric: tabular-nums` so width is stable) |
| Success | checkmark draw or short scale, 300-600ms, only after meaningful tasks (payment, submit, long job) |
| AI / streaming output | text appears as it streams with no per-character animation; a calm "working" indicator; cancel always visible; scroll follows only if the user is at the bottom |
| Page load | one orchestrated stagger on first load of a landing/marketing page; never on every navigation in an app |
| Scroll reveal | marketing/content pages only; final state is the default (see section 4) |
| Idle attract loop (kiosk) | allowed when idle, stops on first touch, no flashing |

## 4. Web implementation

Pick the first technique that can do the job:

1. CSS `transition` on state classes / attributes.
2. Entry of elements that start as `display: none` (dialogs, popovers): `@starting-style` + `transition-behavior: allow-discrete` (Baseline since 2024). Animating `::backdrop` needs `overlay`, which is not Baseline: treat as enhancement.
3. Route and DOM-swap transitions: View Transitions. Same-document `document.startViewTransition()` behind a feature check (always run the update without it). Cross-document `@view-transition { navigation: auto; }` is a progressive enhancement: Firefox lacks it, unsupported browsers just navigate normally.
4. Scroll-linked effects: `animation-timeline: scroll()` / `view()` inside `@supports (animation-timeline: view())`. Check its Baseline status on MDN or caniuse before relying on it (Firefox lagged for a long time); until it is Baseline, the un-animated state MUST be complete and visible.
5. Web Animations API for imperative sequences.
6. React gestures, layout/FLIP animations, exit animations of unmounting components: Motion (`motion/react`, formerly Framer Motion) if the project has it or genuinely needs it; use `LazyMotion` + `m` to keep the bundle small.

```css
/* Animate only compositor properties */
.btn { transition: transform var(--duration-fast) var(--easing-out), background-color var(--duration-fast); }
.btn:active { transform: scale(0.97); }

/* Entry from display:none */
dialog[open] {
  opacity: 1; translate: 0 0;
  transition: opacity var(--duration-slow) var(--easing-out), translate var(--duration-slow) var(--easing-out),
              display var(--duration-slow) allow-discrete;
  @starting-style { opacity: 0; translate: 0 1rem; }
}

/* Movement only for users who did not ask for less motion */
@media (prefers-reduced-motion: no-preference) {
  @supports (animation-timeline: view()) {
    .reveal { animation: reveal linear both; animation-timeline: view(); animation-range: entry 0% cover 30%; }
  }
}
@keyframes reveal { from { opacity: 0; translate: 0 2rem; } }

/* CSS spring: generate stops with a linear() generator, keep them in a token */
:root { --easing-spring: linear(0, 0.3 8%, 0.9 22%, 1.05 32%, 1 45%, 0.99 60%, 1); }
```

- Animate `transform`, `opacity`, `filter`, `clip-path` only. Never animate `width`, `height`, `top`, `left`, `margin` (the grid-rows accordion trick is the allowed exception).
- `will-change` only on elements about to animate, removed afterwards; never on large lists.
- `view-transition-name` values must be unique at transition time; clear dynamic names after `transition.finished`. Keep the update callback light.
- Pause CSS/JS animations that are off-screen or in hidden tabs.
- `linear()` easing is supported in all current engines; use it for spring/bounce curves in pure CSS.

## 5. Native implementation

- **SwiftUI:** prefer system springs (`.smooth`, `.snappy`, `.bouncy`, `.spring(duration:bounce:)`) over custom curves. `withAnimation` for state, `matchedGeometryEffect` / `navigationTransition(.zoom)` for shared elements, `contentTransition(.numericText())`, `symbolEffect` for SF Symbols, `sensoryFeedback` to pair confirmations with haptics. Read `@Environment(\.accessibilityReduceMotion)` and swap movement for crossfades.
- **Jetpack Compose:** take specs from `MaterialTheme.motionScheme` (standard or expressive) instead of hand-tuned values; `AnimatedVisibility`, `AnimatedContent`, `animateContentSize`, `SharedTransitionLayout`. Respect the system animator duration scale (0 = animations off).
- **WinUI 3:** built-in `ThemeTransitions` (Entrance, Reposition, AddDelete, ContentTheme) before custom storyboards; `ConnectedAnimationService` for list-to-detail; implicit animations on Composition for property changes. Check `UISettings.AnimationsEnabled`.
- **WPF:** `Storyboard` with `EasingFunction`, animate `RenderTransform` and `Opacity` (not `Width`/`Margin`); respect `SystemParameters.ClientAreaAnimation`. Keep animations off the critical UI thread path; no animation on data grid rows.

## 6. Accessibility

- `prefers-reduced-motion: reduce` / Reduce Motion: remove movement, zoom, parallax and spring overshoot; keep feedback as instant change or short opacity fade. Feedback must not disappear, only its motion.
- Author movement inside `@media (prefers-reduced-motion: no-preference)` rather than undoing it afterwards.
- Anything that moves, blinks or auto-updates for more than 5s needs pause/stop (WCAG 2.2.2). Carousels never auto-advance in task UIs.
- No content flashes more than 3 times per second (WCAG 2.3.1).
- Motion triggered by interaction can be disabled (WCAG 2.3.3): reduced-motion handling covers it.
- Never animate text the user is reading or a field they are typing in.
- Focus moves to new content immediately, not at the end of the transition; screen readers get the new state via the DOM/semantics, not via the animation.
- Translucency respects Reduce Transparency / `prefers-reduced-transparency` where supported: fall back to an opaque surface.

## 7. Performance budget

- Target 60fps on a mid-range Android phone / 4x CPU throttle in DevTools; if it drops, cut the effect, don't ship it.
- At most a few simultaneous animations per screen; never animate hundreds of list items.
- No animation delays INP: respond first, animate second.
- Lottie/Rive only for illustrations and onboarding, with a static fallback and a size budget (tens of KB, not MB).
- `backdrop-filter` blur is expensive: only on small floating chrome, never on scrolling lists or full-screen layers on low-end devices.
- WebGL/3D heroes: marketing pages only, lazy-loaded, static poster fallback, paused off-screen.

## 8. Visual trends and where they fit

Decide the product context first; it sets the motion ceiling.

| Context | Motion ceiling |
|---|---|
| Work tools (ERP, CRM, back office, admin, data grids) | Functional only: feedback, continuity, loading. No scroll effects, no celebration except rare milestones |
| Kiosk / POS / touch terminals | Strong press feedback, clear state changes, idle attract loop; nothing that delays a transaction |
| Consumer apps | Expressive allowed: springs, shared elements, haptics, small delight |
| Marketing / landing / portfolio | Storytelling allowed: scroll-driven sequences, kinetic type, 3D hero, still within section 6 and 7 |

| Trend | Use it for | Avoid when | Guardrail |
|---|---|---|---|
| Translucent materials (Apple Liquid Glass, Fluent Acrylic/Mica, "glassmorphism") | floating chrome over content: nav bars, toolbars, sheets, popovers | behind body text, dense data, low-end devices | text contrast checked against the worst real background; opaque fallback for Reduce Transparency and without `backdrop-filter`; Liquid Glass drew wide legibility complaints and Apple added a tinted option, so default to the more opaque variant |
| Expressive shape and motion (Material 3 Expressive) | consumer Android/web apps: shape morph on press, larger radii, spring tokens | enterprise density, iOS-native apps (use HIG) | use the platform motion scheme, radius stays on the design-system scale |
| Bento grids | dashboards, feature overviews, landing sections | linear reading, forms | real grid with spans; collapses to one column on compact (/mdv-responsive-ui) |
| Bold / kinetic typography, variable fonts | marketing hero, section headers | app chrome, body text | animate weight/width once on entry; respects reduced motion |
| Micro-interactions + haptics | confirmations in mobile apps | every tap | haptic only for meaningful events (success, error, selection change) |
| Scroll storytelling / parallax | marketing pages | apps, docs, anything task-driven | final state default, reduced-motion off, no scroll-jacking |
| 3D / WebGL / spatial depth | brand hero, product viewers | functional screens | poster fallback, lazy, paused off-screen |
| Dark-first, high-chroma accents | media, dev tools, consumer | when brand/tokens say otherwise | via tokens only, both themes tested |
| AI-native patterns (streaming, inline suggestions, working states) | any AI feature | faking "thinking" delays | show real progress, always cancellable, no typewriter animation on already-complete text |
| Neumorphism | nothing | always | fails contrast and affordance; do not use |

When the user asks for "modern" or "trendy" without context, propose one direction that
fits the product context above and say what you left out and why.

## 9. NEVER

- An animation library added for a single effect.
- Animating layout properties (`width`, `height`, `top`, `left`, `margin`) on the web, or `Width`/`Margin` in WPF.
- Motion that blocks input, delays the action, or makes the user wait for a transition to finish.
- Content hidden by default (`opacity: 0`) that only an animation or JS reveals.
- Scroll-jacking, auto-advancing carousels in apps, infinite decorative loops in work tools.
- Bounce/overshoot on large surfaces or in power tools.
- Hover-only animations carrying meaning.
- Ignoring reduced motion, reduced transparency or the OS animation switch.
- Glass/blur behind body text or data tables.
- Page-load staggers on every in-app navigation.
- A second duration/easing scale next to the design-system tokens.

## 10. Verification before marking done

1. Reduced motion ON (OS setting or DevTools emulation): no movement remains, feedback still visible, nothing hidden.
2. Rapid repeat: click/tap the trigger 5x fast and toggle mid-animation; it retargets cleanly, no stuck states.
3. Keyboard only: focus lands on new content immediately; Escape closes animated overlays mid-transition.
4. 4x CPU throttle (or the slowest supported device): no visible jank; drop effects that fail.
5. Unsupported path: disable/emulate missing View Transitions and scroll timelines; the page is complete and usable.
6. Durations and easings come from tokens; list any new token you had to add and why.
7. No layout shift caused by enter/exit animations (CLS stays 0 for them).
8. Report which of these were checked and which could not be (real devices, haptics, screen readers).
