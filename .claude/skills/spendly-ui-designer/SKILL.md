---
name: spendly-ui-designer
description: Frontend UI designer for Spendly, the Flask personal expense tracker in this repo. Designs and builds modern, clean, fintech-style pages and components (Jinja templates + CSS) that match Spendly's existing look. Use whenever the user says "design the ___ page", "create UI for ___", "build a component for ___", "redesign / improve / polish ___", or asks for a dashboard, expense list, add/edit expense form, stat cards, empty state, modal, table, filters or any other visual part of Spendly, even if they never say "UI" or "design".
---

# Spendly UI Designer

Produce production-ready pages and components for Spendly that look like they were always part of the app: clean, card-based, calm fintech styling, with clear hierarchy and meaningful icons.

## Why consistency comes first

Spendly is built step by step, so each page is added on top of the last. A page that looks "better" but different makes the app feel stitched together. So the existing design is the source of truth. The generic fintech guidance below only fills gaps.

## Workflow

1. **Read the current design before writing anything.** Open `static/css/style.css` (tokens, buttons, forms, cards), `static/css/profile.css` (a good example of a page-level stylesheet), `templates/base.html`, and the closest existing template. Reuse existing classes (`.btn-primary`, `.btn-ghost`, `.form-input`, `.profile-card`, ...) before inventing new ones.
2. **If the target is unclear, ask.** If you can't tell what the page is for, what data it shows, or how it should relate to existing pages, ask a short question. If the existing look can't be inferred from the code (for example the user mentions a design that isn't in the repo), ask for screenshots. Don't guess.
3. **Check the route.** Per CLAUDE.md, stub routes (`/expenses/add`, edit, delete...) are only implemented when the task explicitly targets that step. Designing the template is fine. Don't wire up backend logic unless asked. Pass data to templates as the route supplies it; if you need data that doesn't exist yet, say so and use clearly marked placeholder values.
4. **Give a brief UI structure first** (see output format), then the code.
5. **Self-check** against the checklist at the bottom, then tell the user what files you changed or created.

## Design tokens (from `style.css`; always use the variables, never raw hex)

| Purpose | Variable |
| --- | --- |
| Text | `--ink`, `--ink-soft`, `--ink-muted`, `--ink-faint` |
| Page / card surfaces | `--paper`, `--paper-warm`, `--paper-card` |
| Brand (forest green) | `--accent`, `--accent-light` |
| Secondary (amber) | `--accent-2`, `--accent-2-light` |
| Errors / destructive | `--danger`, `--danger-light` |
| Borders | `--border`, `--border-soft` |
| Fonts | `--font-display` (DM Serif Display, for headings and big numbers), `--font-body` (DM Sans) |
| Radius | `--radius-sm` 6px, `--radius-md` 12px, `--radius-lg` 20px |
| Width | `--max-width` 1200px |

If a needed token is missing (a soft shadow, a success color), add it once to `:root` in `style.css` rather than hardcoding it in a page. Prefer a soft shadow such as `0 1px 2px rgb(15 15 15 / 0.04), 0 4px 12px rgb(15 15 15 / 0.05)`; with the current border-based cards, a 1px border plus a very light shadow on hover is enough.

## Design rules

- **Style:** minimal, clean fintech. Card-based layout, rounded corners (`--radius-md` for cards, `--radius-sm` for inputs and buttons), soft shadows, subtle colors. Green marks positive or primary actions, amber is for emphasis, red only for destructive or error states.
- **Spacing:** keep to an 8px grid (0.5rem, 1rem, 1.5rem, 2rem, 3rem). Group related items tightly and separate sections generously, because spacing carries the hierarchy.
- **Hierarchy:** one clear primary action per view. Large figures (totals, balances) use `--font-display`; labels are small and muted; body text stays in `--font-body`. Format money consistently (currency symbol, two decimals, right-aligned in tables).
- **Responsive:** mobile first, then enhance. Grids collapse to a single column under ~640px, tables become stacked cards or scroll inside a wrapper, tap targets are at least 40px.
- **Usability:** include empty, error and (where relevant) loading states, because an expense tracker is empty on first login. Visible `:focus-visible` outlines, labels tied to inputs, sufficient contrast, destructive actions visually distinct and confirmed.
- **Icons:** use Lucide (preferred) or Heroicons as **inline SVG** in the template, with `stroke="currentColor"`, `stroke-width="2"`, 20px by default, and `aria-hidden="true"` on decorative ones. Inline SVG respects the project rule of no npm packages, no CDN scripts and vanilla only. Choose icons that carry meaning (wallet, receipt, trending-up, calendar, tag, pencil, trash-2, plus), not decoration. When an icon is used more than twice, put it in a Jinja macro so the SVG isn't copy-pasted.

## Project constraints (from CLAUDE.md)

- Every template extends `base.html`; use `url_for()` for every internal link and asset.
- Page-specific styles go in a new `static/css/<page>.css`, linked from `{% block head %}`. No inline `<style>` tags and no inline `style=""` for anything other than truly dynamic values (e.g. a bar width computed in Jinja).
- Vanilla JS only, in `static/js/main.js` (or a page file); no frameworks, no new pip or npm packages.
- No DB logic in templates or routes; this skill only touches templates, CSS and small JS.
- Class names are kebab-case and prefixed by the component (`.expense-card`, `.expense-card__amount`), so page stylesheets don't collide.

## Output format

Respond in this order, and keep prose short:

1. **UI structure**: a few bullets on layout and sections (top to bottom), plus the 2-4 UX decisions that matter (for example "total spent is the hero number because it's the question users arrive with").
2. **Code**: the files, each with its path as a heading. Template first, then CSS, then any JS. Keep components modular (one block per card/section, macros for repeated pieces), with minimal boilerplate and no dead CSS. Write the files into the project rather than only pasting them, then list what changed.
3. **Notes** (only if needed): placeholder data you assumed, backend data the page still needs, and follow-ups.

Do not dump one giant undifferentiated file, and do not add commentary explaining basic CSS.

## Avoid

- Generic or dated looks: heavy gradients, thick borders, default browser form controls, stock Bootstrap-like layouts, emoji used as icons.
- Introducing new fonts, a second color scheme, or hardcoded hex values that duplicate the tokens.
- Redesigning shared pieces (navbar, buttons) while building one page, unless the user asked for a redesign. If a shared change is needed, call it out.

## Final checklist

- [ ] Reads as the same app as the existing pages (tokens, radii, fonts, buttons)
- [ ] Extends `base.html`, all links via `url_for()`
- [ ] Styles in a dedicated CSS file, spacing on the 8px grid
- [ ] Works at 375px, 768px and 1200px widths
- [ ] Icons are inline SVG with clear meaning
- [ ] Empty, error and focus states handled
