---
name: mdv-frontend-design
description: 'Build a frontend from a brief — components, pages or whole applications described in words rather than derived from an existing codebase. Plans a token system for the subject, checks the plan against the brief before coding, then builds production-grade code with a deliberate look and none of the generic AI defaults. Pick by input: a brief with no codebase behind it → this skill; existing code with no usable UI yet → /mdv-code-design-ui-ux; an existing UI to improve → /mdv-optimize-ui-ux.'
argument-hint: "<co postavit — komponenta | stránka | aplikace>"
---

# Frontend Design

Build a working frontend from a brief, with a look chosen for this subject rather than the defaults a
generated page falls back on. The brief's own words always win: where it pins down a direction, follow it
exactly, including when it asks for one of the defaults listed below.

## 1. Ground it in the subject

Name the product or subject, who uses it and the screen's one job. If the brief does not say, propose all
three in one sentence and carry on with them. Distinctive choices come from the subject's own world — its
materials, vocabulary, the place it is used — so a children's toy and a dashboard for financial analysts
end up nowhere near each other. Use the brief's real content throughout; invent copy only where it is
missing (see *Copy*).

## 2. Plan, then check the plan

Before any code, write a short plan:

- **Colour** — 4 to 6 named hex values, one of them the accent.
- **Type** — one family or two, clearly distinct, with their roles and a type scale.
- **Layout** — the concept in a sentence plus an ASCII wireframe; alignment stated.
- **The one memorable thing** — the single element that carries the boldness. Everything around it stays quiet.

Then read the plan against the brief and against the defaults below. Any part you would have produced for
any similar page is a default, not a choice — revise it and say in one line what changed and why. Only then
write code, following the revised plan.

## 3. Build

Real, working code (HTML/CSS/JS, React, Vue, … as the brief or its stack asks), to a quality floor that is
never announced: responsive down to mobile, visible keyboard focus, reduced motion respected, text contrast
that passes. Keep CSS selector specificity flat — a type selector and a class fighting over the same
padding is the usual way sections end up spaced wrong.

Aesthetics are yours to choose; component behaviour is not. Tables, inputs, dropdowns, avatars, calendars,
radius, density, loading states and real-data edge cases follow
`${CLAUDE_SKILL_DIR}/../mdv-code-design-ui-ux/references/design-system.md` and `patterns.md` next to it.
Motion follows `/mdv-motion-ui` (one orchestrated moment beats an entrance on every section); layout and
breakpoints follow `/mdv-responsive-ui`.

## 4. Critique before handing over

Look at the result — a screenshot if the environment can take one — and remove one thing that does not
serve the brief. Check it against the list below once more.

## Defaults to avoid

Generated frontends look alike because they fall back on the same few defaults, and a general "avoid a
generic look" only swaps one default for another. Unless the brief asks for them:

- Inter, Roboto, Arial, system fonts or Space Grotesk
- purple gradients on white; a cream or off-white page with a serif display and a terracotta accent
- near-black with a single acid-green or vermilion accent
- identical rounded cards with one radius and the same soft grey shadow everywhere
- an italic, bold or coloured accent word inside a headline
- an all-caps eyebrow label above every heading; monospace data labels; pill-shaped buttons
- numbered "01 / 02 / 03" section labels on content that is not a sequence
- meta strings joined with middle dots, and a "→" appended to every link

On landing pages, five more tells, each with its replacement:

- a headline made of adjectives ("Supercharge your workflow") — name the outcome and who it is for
- a gradient or blob behind the hero that decorates instead of showing the product — a neutral background,
  the accent kept for the product screenshot and the primary button
- two buttons of equal weight — one primary button, the second as a text link
- social proof nobody can check ("Trusted by 10,000+") — a real quote with a name, a role and a measurable result
- a row of three icon-in-a-circle cards with one-word labels — the product screenshot with three annotations
  pointing at real UI

A result that still lands on a recognisable stock pattern gets that part replaced with a choice made for
this subject. Vary light and dark themes, fonts and direction from one design to the next.

## Copy

Words are part of the design. Name things by what the user manages, not how the system is built
("notifications", not "webhook config"). A button says what happens ("Save changes", not "Submit"), and an
action keeps its name through the flow ("Publish" → "Published"). Errors say what went wrong and how to fix
it, without apologising; an empty screen says what to do first. Sentence case, plain verbs, no filler —
in the brief's language.
