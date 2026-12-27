---
name: live-site-redesign
description: Use when shipping a redesign to a live site, URLs intact.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [redesign, seo, url-parity, git-merge, worktree, browser-verification, admin-panel]
    related_skills: [deploy-and-rollback, cc-frontend-design, cc-verify]
---

# Redesigning a live site without breaking it

## When to Use

A new design exists on a branch (or as theme CSS + rewritten pages) and has to replace the look of a
site whose URLs, SEO and data already work. Also when someone says "the redesign is half done, finish
it" or "just deploy the design branch": the branch routinely carries stale data, dropped routes and
stubbed-out features that a plain deploy would ship silently.

The deliverable is a design branch that renders the new look on the old URL surface, verified against
the running site, with production untouched until the user says ship.

## Procedure

1. **Inventory the URL surface before touching any code.** Two diffs against the main branch:

   ```bash
   git ls-tree -r --name-only main | grep -E 'app/.*page\.tsx$' | sort > /tmp/r-main
   git ls-tree -r --name-only design | grep -E 'app/.*page\.tsx$' | sort > /tmp/r-design
   diff /tmp/r-main /tmp/r-design
   ```

   Then the data side: compare `id`/`slug` sets of every table that feeds a URL, from the DB on each
   side. Any route, id or slug present on main and missing in the design is an SEO loss — that list
   drives the merge, so produce it first and quote it to the user.
2. **Split the merge by responsibility.** Data, ids, slugs, route set and site config come from main;
   presentation (theme CSS, page and component markup) comes from the design branch. Practically:
   `git merge main`, then resolve per file — the tracked SQLite/asset file and `next.config` take
   main's side, the JSX/page files take the design side. A binary DB in the conflict list is a data
   conflict, never a code one.
3. **Re-apply main-only features the design branch predates.** The merge does not tell you what it
   lost. Grep the merged tree for each one: server actions and validation helpers in interactive
   paths, landing pages that exist only on main, internal links main's footer/header carried.
4. **Work in a separate worktree on a spare port.** Never switch the production tree to the design
   branch "just to look". Parallel workstreams get one worktree each, with `node_modules` shared as a
   symlink instead of copied per worktree:

   ```bash
   git worktree add /path/project-design redesign
   cp -a /path/project/node_modules /path/project-design/
   cd /path/project-design && npm run build && npx next start -p 3001
   ```

   With a shared `node_modules` symlink (`ln -s /path/project/node_modules <worktree>/node_modules`)
   Turbopack refuses to build — `Symlink [project]/node_modules is invalid`, it points outside the
   project root. Build those worktrees with `npx next build --webpack` (same production output), and
   keep an unmodified `node_modules` in the main tree so a normal `npm run build` still works there.
5. **Build for production before screenshotting.** Dev-server captures lie: images still go through
   the optimizer and are blank at capture time, and hydration-dependent widgets are missing.
6. **Gate on URL parity, not on intention.** Diff the sitemaps of live and new build and compare
   `title` + `canonical` on a sample of pages; "145 vs 145 with an empty both-ways diff and equal
   canonicals" is the claim to show. A route that answers 200 on the design build while missing from
   its sitemap is still a loss.
7. **Sweep the pages in a browser** — computed styles, font loading, mobile overflow — per
   `references/browser-verification-recipes.md`. Screenshot 1600 and 420 for every page type; detail
   routes break where listings look fine.
8. **Commit the design branch and stop.** Production stays as it was; report the delta and the
   verified list, and wait for an explicit ship request. Never push the design branch or reload
   production on your own initiative (see `deploy-and-rollback` for the deploy itself).

## Fanning out the polish phase

A review usually returns 6–12 independent defects across different page types. Those parallelise well,
but one project directory can only host one `next build` at a time — concurrent children in the same
worktree corrupt each other's `.next` and screenshots.

1. **Give every child its own worktree and port**, with `node_modules` symlinked instead of copied:

   ```bash
   git worktree add /path/wt-price -b polish/price design/branch
   ln -s /path/project/node_modules /path/wt-price/node_modules
   cp -a /path/project/.env.local /path/wt-price/
   # порт по числу исполнителей: 3002, 3003, 3004 — 3001 остаётся за собой
   ```
2. **Write one brief file** (design tokens, hard rules, run/build commands, screenshot recipe, report
   format) and point every child at it instead of repeating the context in each prompt.
3. **Assign file ownership explicitly.** Cross-cutting files (`globals.css`, the token stylesheet, the
   root layout) stay with you; each child gets only its own page CSS and components. Overlapping
   ownership is what turns three clean branches into a merge fight.
4. **Do the cross-cutting work last, after merging.** A shared page header, shared crumbs, shared
   button system touch every child's files — implementing them before the merge costs a conflict per
   child; after it, one pass.
5. **Children commit on their own branch and never merge or push**; you merge sequentially into the
   design branch, run one production build, and do the final visual QA yourself.
6. **Hand out the probe scripts, not prose.** `scripts/shoot-page.mjs` and `scripts/measure-page.mjs`
   in this skill run as-is: children screenshot and measure with numbers instead of describing.
7. **Sweep the preview servers afterwards, and when the user says close the server.** Children leak
   `next start` processes — including ones whose `cwd` is a worktree you already removed, which keeps
the port busy while looking like nothing is running. For each port in use, read
`readlink /proc/<pid>/cwd` and kill only processes rooted in your preview worktrees; leave the pm2
   production server on its own port alone. Report which ports were freed and how to bring the preview
   back up in one command.

## Pitfalls

- **Design branches ship stubbed functionality.** Search interactive paths for disabled code — a
  submit handler that only validates, a comment saying sending is turned off, a TODO in place of a
  server action. A redesign that silently stops delivering the contact form is worse than the old
  look, and it never shows up in a screenshot. Fix the behaviour inside the new markup and keep the
  shared validation/sending layer from main.
- **A font named in a CSS token is not a loaded font.** `--font-display: "Golos Text", Inter, …`
  renders Inter until something actually serves the file, and every rhythm value was tuned for the
  missing face. Self-host woff2 under `public/fonts` with `@font-face` + `unicode-range` (no
  build-time network fetch, no proxy/TLS dependency), then prove it: canvas width against a bogus
  family name, and `document.fonts.check('600 24px "Golos Text"')`.
- **Empty custom properties mean the stylesheet never applied.** `getPropertyValue('--panel')`
  returning `''` plus `backgroundColor: rgba(0,0,0,0)` explains every "washed out / low contrast"
  screenshot that has nothing to do with colour. Check the variable before judging the palette; a
  fragment extracted with `index('<style>')` can land inside an HTML comment and ship inert CSS.
- **Forced-dark Chrome poisons palette judgements.** Verify `getComputedStyle(body).backgroundColor`
  matches the design before writing contrast findings from a capture; geometry findings survive it,
  colour findings do not.
- **Do not lift or scale a card that contains text.** `transform: translateY(-2px)` or `scale()` on
  `:hover` forces the layer to re-rasterise every frame, so the text blurs and shimmers while the
  transition runs (and on fractional offsets it never quite settles). Replace the lift with a
  highlight that moves nothing: `border-color: color-mix(in srgb, var(--c-brand) 55%, var(--c-border))`,
  a 3–5 % brand wash on the background, and `box-shadow: var(--sh-2)`; drop `transform` from the
  element's `transition` list too. Keep transforms for icons, pseudo-element bars and image zooms.
  Verify by dispatching a real `mouseMoved` and comparing `getComputedStyle(card).transform` (must be
  `none`) plus the rect and `font-size` of every text node before/after — zero changed blocks. Also
  set `scroll-behavior: auto` and nudge the element out from under a sticky header before hovering,
  or the probe hits the header and reports a dead `:hover` that is actually a measurement artefact.
- **Stretched grid rows and orphans.** `1fr` rows plus `align-items: stretch` leave hundreds of px of
  dead space inside cards whose neighbours are taller; a grid with one item leaves a full empty row.
  Measure element heights against their content, and clamp single-item grids (`:has(> :only-child)`,
  `auto-fit`) instead of shipping the hole.
- **An off-screen column hides the "current item" highlight.** A spec/comparison table wider than its
  scroller puts the highlighted column outside the viewport, so the highlight points at nothing: make
  it `position: sticky; right: 0` inside the scroll container.
- **Do not fight a legacy stylesheet with `!important`.** When an old layer already marks rules
  important, delete that block and keep one scoped layer instead of escalating specificity forever.
- **A symlinked `node_modules` is rejected by Turbopack.** Symlinking the shared deps into a child
  worktree is what makes fan-out cheap, but Turbopack refuses a link that resolves outside the project
  root (`Symlink [project]/node_modules is invalid`): every child hits it at `npm run build` and burns
  minutes on a "broken environment" theory before finding the flag. Put the build command in the brief
  — `npx next build --webpack` (same production output, Webpack resolver), or a real copy of the tree
  instead of a symlink — so three children do not rediscover it one by one.
- **`rowSpan` does not survive a stacked layout.** Price and feature matrices span one name cell over
  several value rows; at the mobile breakpoint the table becomes cards, the span stops applying, and
  continuation rows render values with no label — the reader cannot tell which product a price belongs
  to. Render the label in every row and hide the duplicates only in the table layout, via a modifier
  class the breakpoint turns on; do not try to rebuild the span in CSS.
- **Four page headers are usually one unused component.** When several pages each carry their own
  title/lead markup (`prc-title`, `cnt-title`, …) with different margins, grep the component tree for
  a shared header (`PageHeader`, `.pagehead`) before styling the fourth variant: the divergent copies
  are legacy markup the component never got applied to, and aligning them means adopting the component
  or its class contract, not writing new per-page rules. Hang the shared element (accent bar, lead,
  separating border) on the class the component already owns, so pages using it inherit the change for
  free, then normalize the rhythm by measuring crumbs→bar instead of crumbs→H1: a bar drawn inside the
  `h1` box falls inside the `h1` rect, a bar drawn in a wrapper sits above it, and two identical layouts
  report 24 px and 39 px — you end up chasing a difference that does not exist.
- **Tap targets are invisible in a screenshot.** A 17 px link looks perfectly normal in a capture and
  is unhittable with a thumb. Measure `getBoundingClientRect().height` on mobile for footer links,
  crumbs and inline meta links; the fix belongs on the anchor (`display: inline-flex; align-items:
  center; min-height: 32px; padding-block: 4px`), not on the font size — resizing the type moves the
  whole layout instead of growing the hit area.

## Making the palette one family

"Too many shades of green" and "the heading turns green when I hover it" are drift, not taste. Find
the cause before choosing new values — in practice the redesign layer has invented accent colours that
sit next to the brand's own, in a different part of the spectrum.

1. **Count what is really in the stylesheets.** Cluster every hex literal in the theme CSS by hue and
   saturation (`scripts/palette-audit.py`). Two clusters of different hue — an olive around 80–90°
   plus a mint or emerald around 130–155° — is the whole complaint in one number, and the count is the
   "before" figure for the report.
2. **Look for the project's own documented palette first.** The legacy global stylesheet usually names
   it in its header comment or `:root` block (graphite / olive / dark accent / sage / ash). A redesign
   that drifts to a more saturated olive (S 72% where the brand says 38%) and adds a second hue is read
   as "too much colour" even though each value passes contrast. Restoring the brand's own values is
   both the smaller change and the better answer than inventing a palette.
3. **One accent hue, everything else derived.** Keep three greens at most: brand (links, buttons,
   active states), brand-strong (hover/pressed, ≥ 9:1), and a light sage for dark sections. Neutrals
   lose their colour cast — a surface with 3–7% saturation at hue 75° reads as green-tinted grey and
   stacks with the accent.
4. **Colour marks action and active state only.** Body text, headings, table numbers and prices are
   ink; a number is emphasised with weight and `font-variant-numeric: tabular-nums`, not with colour.
   Audit for the leftovers: count leaf elements whose computed colour equals the brand value.
5. **Headings never recolour on hover.** Replace `:hover { color: brand }` on any title class with
   `color: inherit` plus an underline whose colour is the accent
   (`text-decoration: underline; text-decoration-thickness: 1px;
   text-decoration-color: color-mix(in srgb, var(--c-brand) 55%, transparent); text-underline-offset: 4px`).
   A global `a:hover { color: … }` in the legacy sheet is the usual root: every link, including a card
   title, changes hue on hover.
6. **One near-black.** Legacy `!important` rules drag in a second dark value (a wine-black next to the
   theme's neutral ink); two almost-blacks a few percent apart make the whole palette look "off". Point
   the legacy text colour at the theme ink and keep the deep accent for gradients only.
7. **Prove it, three ways.** Compute WCAG ratios for every pair in `scripts/palette-audit.py` (all ≥
   4.5:1); read the rendered computed colours of body, `h1`, muted text, pill and surface; and re-run
   the hue audit — "17 green values in two families → 6, all inside 81–89°" is the claim to report.

Verify the hover rule with a real pointer, not by reading CSS (see
`references/browser-verification-recipes.md`): `scrollIntoView` first, then `Input.dispatchMouseEvent`,
and compare the computed colour and `textDecorationLine` before and after.

## Restyling an admin panel that grew on a dark theme

Admin areas usually carry their own legacy palette (`data-bs-theme="dark"`, `table-dark`,
`btn-outline-light`, dozens of `!important`) and look like a different product next to a redesigned
site.

1. Inventory the classes the pages really use (`grep -rhoE 'className="[^"]+"' src/app/admin`) — the
   list is far smaller than the legacy layer, so most of it can be deleted rather than overridden.
2. Cut the legacy block out of the global stylesheet and add one layer scoped to the shell class
   (`.admin-app`, `.admin-login-page`). Bootstrap is then overridden through its own custom
   properties (`--bs-table-*`, `--bs-btn-*`), not through a specificity war.
3. Keep the shell: dark graphite sidebar with numbered nav items, light sticky topbar, light working
   area on the theme tokens. Replace emoji labels with text and drop `dropdown-toggle` menus that
   need the Bootstrap JS bundle — plain buttons need nothing.
4. Compact tables: action buttons must not wrap (they triple row height), prices get `tabular-nums`
   plus `nowrap`, badge cells `nowrap`, the last column `width: 1%` so it never squeezes.
5. Verify authenticated pages without typing a password: generate the app's own session token (HMAC of
   the configured password over its token context) and set the cookie via CDP `Network.setCookie`, or
   start the local preview server with the password in its environment. Never put a password into a
   login form.

## Report

Branch and commit that carry the work, what came from main versus the design branch, the URL-parity
numbers, the routes actually fetched with their codes, the commands to view locally, and what is
still unfixed with the reason. Russian copy and English identifiers for this user; no replay of
iterations.

When the user asks whether the work is finished, lead with two lists: what is closed and verified
(each item with the number that proves it) and what is still open, item by item, with the reason it
was deferred. A redesign is not "ideal" while the second list is non-empty — saying that plainly is
the report, not a hedge, and it is what makes the next pass schedulable.

## Support files

- `references/browser-verification-recipes.md` — CDP one-liners and Node probes: computed style/CSS
  variables, font-load assertion, mobile overflow sweep, hit-area checks, authenticated admin capture,
  viewport vs full-page screenshots.
- `scripts/shoot-page.mjs` — full-page and viewport screenshots at any width (mobile emulation under
  480 px): `node shoot-page.mjs <port> <outDir> <width> <path> [path…]`.
- `scripts/measure-page.mjs` — run any DOM expression against a live build and print JSON:
  `node measure-page.mjs <port> <width> <path> "<js>"`. Use it for every "was → became" claim.
- `scripts/palette-audit.py` — hue-cluster the theme CSS to count distinct colours per family, list the
  greens, and print WCAG ratios for a palette: `python3 palette-audit.py <css-dir>` plus a second block
  of pairs to check.
