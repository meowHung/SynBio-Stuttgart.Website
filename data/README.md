# data/

Facts, kept apart from layout. Single files: `site.yml`, `lettering.yml`, `overview.yml`, and `team.yml` (areas, roles, advisors).
Folders hold **one file per entry** (TECH.md §2), so Pages CMS can edit them as collections (TECH.md §7):
`projects/`, `team/` (members), `contributors/`, `outreach/`, `glossary/`. Each entry has an `order` that sets its place;
The build puts a folder back together in that order (`read_data` in `tools/generator/common.py`).

## projects/

```
# One entry per iGEM year. Newest first.
# Body text for each project lives in content/projects/<slug>.md.
#
# palette: the project's colours, harmonised with the brobiotics flyer (DESIGN.md §3.5).
#   ground  dark pattern ground (OKLCH L 0.24)
#   a       light tone, also the page accent (L 0.69, same lightness as the logo purple)
#   b       mid tone (L 0.56)
#   c       third tone (L 0.61)
#   mark    optional: colour of the step markers and medal stairs, where tone a would be confused
#   accent, on_accent, wm   optional: a page accent other than tone a, the text colour on it,
#           and the share of it in the watermark cells (percent; keeps muted text >= 4.8:1)
# pattern: SVG template in templates/patterns/<slug>.svg, drawn from motifs of the project logo.
# Every fact needs a source in `sources`. Unconfirmed facts are written as "[GAP: …]" or "[VERIFY: …]".
```

## contributors/

```
# Contributors (called sponsors on the old site; the team cannot accept sponsoring, 2026-11-18).
# Entries, logos and links unchanged from the live site (Build A index.html), decided 2026-11-17.
# Dr. Monika Hann: Build A's category text (FUSION C19).
# logo: file in images/contributors/; individuals have no logo.
```

## outreach/

```
# Outreach events (DESIGN.md §12c). PLACEHOLDERS: the event types are confirmed by
# the team (2026-11-17); dates, places, texts and photos are not in the repo yet.
# type: school | girls-day | science-day | study-day   (picks the pixel picture)
# German event names are proper names and stay German.
```

## glossary/

```
# Glossary, English and German (DESIGN.md §12e).
# The renderer links the first occurrence of a term (or one of its `match`
# forms) on each project page and in the homepage texts, and builds glossary.html.
# Definitions are general explanations for pupils and newcomers; project-specific
# statements are taken from the project pages.
```

## team/

One file per member: name, slug, programme, semester, roles, areas, photo, consent, order (project leads first). A member appears on the pages only with `consent: true` (otherwise left off, but counted). Area and role keys are in `team.yml` (areas: lab, modeling, funding, outreach, design, drylab, it, organisation; role: lead); an unknown key stops the build. `team.yml` also holds the professors and advisors, each `{ name, institute }`. `semester` is the semester of study as a number (`5` shows as "…, 5th semester" after the programme) or `null` (not shown); the wording is `programme_line` in `team.yml`. The notes on areas, roles and consent are at the top of `team.yml`.
