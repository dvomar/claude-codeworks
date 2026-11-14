---
name: mdv-responsive-ui
description: 'Rules for responsive and adaptive layout on web, desktop and mobile — size classes, navigation per window size, canonical layouts, target sizes, forms, tables, safe areas, and a verification checklist. Use when building or reviewing a screen, layout, form or table that must work across window sizes and input types, and for a single layout bug such as "na mobilu se to rozbije" or "zalamuje se to". Motion and visual style → /mdv-motion-ui.'
---

# Responsive & Adaptive UI Rules

Rules are imperative. "MUST" = never break without an explicit reason written in the PR/commit context.
"SHOULD" = default; deviate only when the project's design system or platform convention says otherwise.

## 0. Priority order

1. Platform conventions (Apple HIG, Material 3, Fluent 2) for native apps.
2. The project's existing design system, tokens, breakpoints and components, including `docs/ui-ux/design-language.md` when it exists. Reuse; never invent a parallel scale.
3. `${CLAUDE_SKILL_DIR}/../mdv-code-design-ui-ux/references/design-system.md` (density, breakpoints, tokens). These rules extend it and never contradict it.
4. These rules.

Kiosk / fixed-viewport touch apps: one known viewport, so skip size classes and breakpoints and design for it exactly. Sections 6 (targets), 7 (placement), 8 (typography), 15 (accessibility) and 16 (states) still apply in full.

Before building UI: find 2-3 existing screens in the project and copy their layout primitives, spacing tokens and breakpoint names.

## 1. Core principles

- Content first: decide what the user must see and do on the smallest window, then add, never the reverse.
- Mobile-first CSS: base styles = compact; `min-width` queries add complexity. No `max-width` desktop-first overrides. This is about authoring order, not design priority: an internal tool may still be designed desktop-first (design-system.md), its CSS is still written compact-up so nothing breaks below 1024px.
- Intrinsic before explicit: prefer layouts that adapt without breakpoints (`auto-fit/minmax`, `flex-wrap`, `clamp()`).
- Page shell responds to the window (media queries / window size class). Components respond to their container (container queries / available width). A card MUST look right in a sidebar, a modal and a full-width grid.
- Adapt, don't just shrink: at different sizes change structure (panes, navigation type), not only scale.
- Design for input type, not device: `pointer: coarse` vs `fine`, `hover: hover` vs `none`. A 13" touch laptop and a phone in a keyboard case exist.

## 2. Size classes

Use these classes when reasoning about layout (Material 3 / Android window size classes; map them to the project's breakpoint names).

| Class | Width | Typical | Panes | Primary navigation |
|---|---|---|---|---|
| Compact | < 600 | phone portrait | 1 | bottom bar (app) / top bar + menu (web) |
| Medium | 600-839 | tablet portrait, foldable | 1 (2 allowed) | navigation rail |
| Expanded | 840-1199 | tablet landscape, small laptop | 2 | rail or persistent drawer |
| Large | 1200-1599 | desktop | 2 | persistent drawer / visible top nav |
| Extra-large | >= 1600 | wide desktop | 2-3 | persistent drawer + optional side sheet |

Height matters too: height < 480 (phone landscape) = compact height. There, do not use two panes, collapse/hide large app bars, keep bottom bars thin.

Web defaults if the project has none: the design-system.md scale (`sm 640`, `md 768`, `lg 1024`, `xl 1280`, `2xl 1536`, same as Tailwind); do not mix two scales. Add a content-driven breakpoint only where the content actually breaks (text wraps badly, items collide), not per device.

## 3. Web layout techniques

```css
/* Intrinsic grid: no breakpoints needed */
.grid { display: grid; gap: var(--space-4); grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr)); }

/* Component responds to its container */
.card-host { container-type: inline-size; }
@container (min-width: 28rem) { .card { grid-template-columns: 8rem 1fr; } }

/* Fluid type: rem term keeps user zoom working */
h1 { font-size: clamp(1.75rem, 1.2rem + 2.5vw, 3rem); }

/* Readable measure */
.prose { max-inline-size: 70ch; }

/* Full-height shell on mobile */
.shell { min-height: 100vh; min-height: 100svh; }
.bottom-bar { padding-bottom: max(var(--space-2), env(safe-area-inset-bottom)); }
```

- MUST include `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">`. NEVER `user-scalable=no` or `maximum-scale=1`.
- Use `svh` for stable full-height sections, `dvh` only when the element must track toolbar show/hide. Never plain `100vh` as the only value for mobile shells.
- Use `env(safe-area-inset-*)` for anything edge-anchored (bottom bars, FABs, full-bleed headers).
- Use logical properties (`margin-inline`, `padding-block`, `inset-inline-start`) so RTL works.
- `min-width: 0` on flex/grid children that contain long text or tables, otherwise they overflow.
- No fixed heights on text containers. Use `min-height`.
- No horizontal page scroll at 320 CSS px width (WCAG 1.4.10 Reflow). Only data tables, code and maps may scroll horizontally inside their own container.
- Sticky headers: set `scroll-padding-top` to their height so focused/anchored elements are not hidden under them.
- Prefer CSS over JS for layout switching. Use JS (`matchMedia`, `ResizeObserver`) only when the DOM structure must differ, and render the compact version first to avoid layout shift.

## 4. Navigation by size class

- Compact app (native or PWA-like): bottom navigation bar with 3-5 top-level destinations, icon + text label always. More than 5 = rethink IA or use a "More" tab.
- Compact website: top bar with logo, the 1-2 most important actions visible (e.g. Search, primary CTA), rest behind a menu button. The button MUST have a visible "Menu" label or accessible name, closes on Escape and outside tap, traps focus while open.
- Medium: navigation rail (vertical icons + labels).
- Expanded and up: persistent rail or drawer; on websites visible horizontal nav. NEVER a hamburger-only menu on desktop. Use priority+ (show what fits, overflow into "More") when items don't fit.
- Navigation location and order MUST stay consistent across screens and across size classes (same items, same order).
- Back behaviour: in compact list-detail the detail is a pushed route, so system Back / browser Back returns to the list.

## 5. Canonical layouts

- List-detail (inbox, orders, customers, settings): compact = list, tap pushes detail. Expanded+ = list pane fixed (~360px) + flexible detail pane; selecting replaces detail content without navigation. Preserve selection when resizing across the breakpoint.
- Supporting pane (document + properties, map + results): expanded+ = side by side, supporting pane fixed width; compact/medium = supporting content reflows below or into a bottom sheet. Never silently drop it.
- Feed (cards, products, media): `auto-fit/minmax` grid; column count follows width, not device.
- At least one pane MUST be flexible. Resizable splitters on desktop SHOULD persist their width per user.

## 6. Targets, pointer and hover

| Context | Minimum target |
|---|---|
| WCAG 2.2 AA (absolute floor, all platforms) | 24x24 CSS px, or 24px spacing between target centres |
| iOS / iPadOS | 44x44 pt |
| Android / Material | 48x48 dp, 8dp between targets |
| Web, touch (`pointer: coarse`) | 44x44 px |
| Desktop, mouse (`pointer: fine`) | 24-32 px controls OK; dense mode allowed |

- The hit area can exceed the visual: a 24px icon gets padding to reach 44/48.
- Increase targets with `@media (pointer: coarse)` instead of guessing by width.
- Hover MUST NOT be the only way to reach information or actions. Wrap hover-only effects in `@media (hover: hover)`. Tooltips are supplementary; essential text is visible.
- Every drag interaction needs a single-pointer alternative (buttons, menu "Move to...") (WCAG 2.5.7).
- Inline text links are exempt from size rules but keep line-height >= 1.5 so they aren't stacked tightly.

## 7. Placement and thumb zone (touch)

- Primary action of a mobile screen goes in the bottom third: sticky bottom button or bottom bar, above the safe area.
- Destructive actions go away from the primary action and require confirmation or offer undo.
- Top of screen = title, context, search, secondary actions.
- Don't place two different actions in the same spot on consecutive screens (prevents accidental double taps).
- On desktop the convention flips: primary actions top-right of the content area or bottom-right of dialogs (Windows/web) / per macOS HIG; follow the platform.

## 8. Typography

- Sizes in `rem` (web), Dynamic Type text styles (iOS), `sp` (Android). Never px font sizes that ignore user settings.
- Body text >= 16px on mobile web. Inputs MUST be >= 16px or iOS Safari zooms on focus.
- Line height 1.4-1.6 for body, 1.1-1.3 for headings. Line length 45-75 characters.
- Layout MUST survive 200% text zoom / largest accessibility text size: text wraps, containers grow, nothing clips. Test it.
- Long words and IDs: `overflow-wrap: anywhere` in narrow containers; truncate with ellipsis only where the full value is reachable (tooltip, detail view, title attribute + accessible name).
- Plan for +30-40% text length (Czech, German) relative to English copy.

## 9. Spacing and grid

- Base unit 4 (fine) / 8 (default). Use the project's tokens only; no magic numbers.
- Page gutter: 16 compact, 24 medium, 24-32 expanded+. Spacing may scale up with size class, never below the compact values.
- Group related things by proximity: space inside a group < space between groups.
- Constrain content width on large screens (max 1200-1440 for app content, 70ch for prose). Wide screens get more panes or whitespace, not stretched lines.

## 10. Forms

- Single column. Exception: short, logically paired fields (city + postal code, first + last name) may share a row at medium+.
- Labels above fields, always visible. NEVER placeholder-only labels. Placeholder = example format at most.
- Help text below the label/field; error text directly below the field, with icon + text (not color only), linked via `aria-describedby`.
- Validate on blur or on submit, not on every keystroke. After a failed submit, re-validate live as the user fixes. On submit failure move focus to the first error (or an error summary for long forms).
- Correct `type`, `inputmode` and `autocomplete` on every input (`email`, `tel`, `one-time-code`, `postal-code`, `current-password`, ...). Paste MUST work in password and code fields.
- Mark optional fields ("optional") rather than every required one when most are required.
- Long forms: steps or sections with progress; autosave drafts where data loss hurts.
- Mobile: the focused field and its submit button must stay visible above the on-screen keyboard; don't pin the submit button with `position: fixed` inside a scroll container that the keyboard covers.
- Never ask for the same information twice in one flow (WCAG 3.3.7).

## 11. Data tables and dense data

Pick the pattern by how users use the data, not by convenience:

| Use case | Compact pattern |
|---|---|
| Few columns (<= 4) | Keep table, allow wrapping |
| Wide table, users compare across rows | Horizontal scroll inside container, sticky first column + sticky header, visible scroll shadow/affordance |
| Users look up one record at a time | Stack rows into cards (label: value), 3-5 key fields, tap for detail |
| Complex enterprise grid | Priority columns + search/filter/sort first; full row in list-detail |

- NEVER shrink font size to make a table fit.
- Hide columns only by explicit priority, and give access to hidden data (detail view, column chooser).
- Desktop grids: sticky header, sortable columns with visible state, keyboard navigation (arrows, Enter, Escape), row actions reachable without hover, density toggle (compact/standard) if the product is data-heavy.
- Numbers right-aligned with tabular figures (`font-variant-numeric: tabular-nums`); text left-aligned.
- Pagination vs virtualization: virtualize long lists; keep scroll position when returning from detail.

## 12. Images and media

- Always set `width`/`height` or `aspect-ratio` to prevent layout shift (CLS).
- `srcset` + `sizes` (or framework image component, e.g. `next/image`) for raster images; SVG for icons.
- `loading="lazy"` only below the fold; the LCP image is eager with `fetchpriority="high"`.
- `object-fit: cover` for thumbnails; never distort.
- Art direction (different crop per size) via `<picture>` only when the subject becomes unreadable.

## 13. Desktop applications (WinUI/WPF/.NET, macOS, Electron/Tauri)

- Windows are resizable: apply size classes to window width. Define a sensible minimum window size and test at it.
- WinUI: `VisualStateManager` + `AdaptiveTrigger` for layout states; WPF: bind layout to window width thresholds, avoid fixed `Width` on containers, use `Grid` star sizing.
- Keyboard first: logical tab order, visible focus, shortcuts for frequent actions (shown in menus/tooltips), Enter = default action, Escape = cancel/close.
- Use native menu bar (macOS), context menus, and platform dialogs. Respect system theme, accent color and scaling (125%, 150%, 200% on Windows).
- Density: desktop may use compact density (smaller targets, tighter rows) because the pointer is precise, but switch to touch density when the device reports touch input or the user chooses it.
- Splitters/panes remember size; collapse to rail/overlay when the window gets narrow instead of crushing content.
- Long operations: non-blocking with progress and cancel; never freeze the UI thread.

## 14. Native mobile (iOS SwiftUI, Android)

- iOS: respect safe areas; `.ignoresSafeArea()` only for backgrounds. Use `horizontalSizeClass`/`verticalSizeClass`, `ViewThatFits`, `NavigationSplitView` (adapts list-detail automatically), `TabView` for 3-5 sections. Support Dynamic Type and landscape unless the task forbids it. Support iPad Split View / Stage Manager widths (they can be compact).
- Android: `WindowSizeClass` for top-level layout decisions, `NavigationSuiteScaffold` / `ListDetailPaneScaffold` style adaptive scaffolds, edge-to-edge with insets, foldables (hinge = don't put content across it).
- Keyboard avoidance: content scrolls so the focused field stays visible; use the platform keyboard layout guide/insets, not hardcoded offsets.
- Both: never hardcode device widths (iPhone SE 375pt through Pro Max ~440pt, Android much wider spread).

## 15. Accessibility baseline (applies everywhere)

- Contrast: text 4.5:1 (large text 3:1), UI components and focus indicators 3:1.
- Focus MUST be visible and not hidden by sticky headers, cookie bars or bottom sheets (WCAG 2.4.11). Never `outline: none` without a replacement (`:focus-visible` ring).
- Color is never the only signal (errors, status, charts): add icon, text or pattern.
- Respect `prefers-reduced-motion` (details in /mdv-motion-ui), `prefers-color-scheme` (theme via tokens, test both), `prefers-contrast`.
- Semantic structure: landmarks, one `h1`, ordered headings, real `<button>`/`<a>`. Icon-only buttons have an accessible name.
- Visual order MUST match DOM/reading order when layout changes between size classes (don't reorder with `order`/grid placement in a way that breaks tab order).

## 16. States and perceived performance

- Every data view has: loading (skeleton matching final layout, no spinner-only full pages), empty (explains why + primary action), error (what happened + retry), partial/offline where relevant.
- Reserve space for async content to avoid layout shift. Toasts/banners overlay or push predictably, never jump content under the pointer.
- Touch feedback within ~100ms (pressed state). Optimistic UI where safe, with undo.

## 17. NEVER

- Desktop-first CSS with `max-width` overrides (desktop-first design is fine, see section 1).
- Hamburger-only navigation on desktop; icon-only bottom tabs without labels.
- `user-scalable=no`, px font sizes, text in images.
- Fixed pixel widths on layout containers; fixed heights on text.
- Hover-only actions or information.
- Placeholder as label; multi-column forms on compact.
- Shrinking table fonts or page-level horizontal scroll.
- Separate "mobile site" codebases or UA sniffing for layout.
- Hiding content on mobile that users need (if it's not needed on mobile, question it on desktop).
- Container queries without `container-type` on an ancestor.
- Introducing a new breakpoint scale, spacing scale or component when the project already has one.

## 18. Verification before marking done

Do not claim a UI task is done without checking:

1. Widths: 320, 375, 390, 430, 600, 768, 840, 1024, 1280, 1440, 1920 (use browser resize/Playwright screenshots; for native, smallest and largest supported device + tablet).
2. Phone landscape (compact height) and tablet both orientations.
3. 200% browser zoom and largest OS text size: no clipping, no overlap.
4. Keyboard only: every action reachable, focus visible, never obscured, logical order.
5. Touch emulation: targets meet section 6, no hover dependency.
6. Long content: long names, +40% translated strings, empty values, 0 / 1 / 1000 items.
7. Dark mode and reduced motion.
8. No console layout warnings, no CLS from images/async content (Lighthouse/Web Vitals where available).
9. Report which widths/states were checked; flag anything not testable in this environment (real devices, screen readers).
