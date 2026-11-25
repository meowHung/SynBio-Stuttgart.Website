# synbioteam-fused

The fusion of the two SynBioTeam website builds: Build A (the live code in `Website-Test-Environment`) and Build B (the redesign in its `docs/design/inputs/mockup`). Nothing here changes either build. No git repository: the maintainer decides what moves where.

## Start here
- `comparison/`: Build A and the fused build side by side (all 27 pages, desktop and phone; two PDFs), for the team's design vote. **Result (2026-11-25): the fused build.**
- `YOUR-TODO.md`: what Hung still needs to do personally (git, server, accounts, team content, legal), as a checklist
- `HANDOFF.md`: notes for the next session: the rules, how to build and check, what was decided, what is still open
- `mockups/index.html`: the fused site as a clickable mockup (since round 13 nothing is provisional and no copies are open)
- `docs/PROPOSALS.md`: the prioritised list from Build A to the fused site, with the decisions still open

## Documents (`docs/`)
| File | What |
|---|---|
| INVENTORY.md | step 1: both builds checked, page map, content conflicts C1–C39 |
| FUSION.md | step 2: design ledger, structure ledger, feature review, contrast, all answers |
| DESIGN.md | the one design system, page structures, components, what was dropped |
| ANTIPATTERNS.md | what is forbidden, including the fusion leftovers, and the only exceptions |
| REVIEW.md | the checklist after every page, with consistency across pages |
| CONTENT.md | the merged content with sources, gaps G1–G18 and the conflict register |
| CLAUDE.draft.md | draft for the root of the fused site's repository |
| TECH.md | step 4: generator, repository layout, forms, clean URLs, deploy to Strato, archives, Pages CMS |
| REVIEW-mockup.md | step 5: the mockup checked against REVIEW.md |
| PROPOSALS.md | step 6 |
| FIX-git-exposure.md | for the server admin: close the readable `.git` folder on the live site (round 15) |
| screenshots/ | `inventory/` (both builds), `clarify/` (F17, Q13, Q14; `round12/`, `round12-copies/`, `round14/`), `mockup/` (every page at 1440, 390 and 320px, light and dark, 2026-11-19 after round 15), `mockup-round6/` (the older set) |

## Mockup (`mockups/`)
See `mockups/README.md`. `python3 tools/build.py` rebuilds `site/`; `python3 tools/check.py <send-mail.php>` runs the automatic checks.
