# Final_SynBio-Website

The website of the SynBioTeam (University of Stuttgart, iGEM): the fused design of Build A (the old live code) and Build B (the redesign), chosen by the team on 2026-11-25. This folder is being turned from the fused mockup into the real site, step by step (`docs/TECH.md` §10). It has its own git history and is not connected to GitHub yet.

## Start here
- `HANDOFF.md`: the current state, the rules, what was decided, what is open, lessons
- `YOUR-TODO.md`: what only Hung, the team or the server admin can do
- `CLAUDE.md`: the rules for every work session
- `overview.html` (after a build): every page, with light and dark links

## Build and check
```sh
python3 -m pip install -r tools/requirements.txt   # once
python3 tools/build.py      # Python >= 3.12; writes dist/ and overview.html
python3 tools/check.py      # must end with "0 findings"
```
Open `dist/index.html` in a browser; no server needed. `dist/` and `overview.html` are generated: never edit them, change the sources and rebuild. Forms only send on the real server (Strato, with `mail-config.php`, which is never in this repository).

## Folders
| Folder | What |
|---|---|
| `content/` | page texts (Markdown with front matter): pages, `legal/`, `news/`, `projects/`, `partials/` |
| `data/` | facts: site, projects, team, contributors, outreach, glossary, lettering, the overview's texts |
| `templates/` | page templates, icon sprite, pixel pictures, pattern tiles, iGEM village marks, watermark marks |
| `assets/` | stylesheet, scripts, fonts, games, downloads |
| `images/` | photos and logos (copied into `dist/assets/`) |
| `media/` | uploads from Pages CMS (`/media/…`) |
| `fonts/lettering/` | the full lettering fonts and licences; not published, only their subsets in `assets/fonts/lettering/` |
| `static/` | copied to `dist/` unchanged: `send-mail.php`, `lib/PHPMailer/`, `.htaccess`, `robots.txt`, the archived iGEM wikis in `projects/` |
| `tools/` | `build.py` and its modules in `generator/` (with Build B's `render.py`), `check.py`, `archives.sha256`, `subset_lettering.py`, `mark_grids.py`, `checkfig.py`; `dev/` review helpers (see its README) |
| `docs/` | the design system and decisions (below), `comparison/` (Build A vs fused, the team vote), `screenshots/` |
| `.github/workflows/` | `deploy.yml`: build, checks and upload to Strato on every push to `main` (TECH §5) |
| `.pages.yml` | Pages CMS: what the team edits in the browser (outreach, team, contributors; TECH §7; news is written by hand) |

## Documents (`docs/`)
| File | What |
|---|---|
| DESIGN.md | the one design system, page structures, components, what was dropped |
| ANTIPATTERNS.md | what is forbidden, and the only documented exceptions |
| REVIEW.md | the checklist after every page, with consistency across pages |
| CONTENT.md | the merged content with sources, gaps G1–G20 and the conflict register |
| TECH.md | generator, repository layout, forms, clean URLs, deploy to Strato, archives, Pages CMS, the order of the switch |
| PROPOSALS.md | the prioritised list from the old site to this one, with the decisions |
| FUSION.md | how the design was decided: ledgers and every round of decisions (1–17, then session 3) |
| INVENTORY.md | the starting point: both builds checked, conflicts C1–C39 |
| REVIEW-mockup.md | review runs of the mockup |
| FIX-git-exposure.md | the live server's readable `.git`, fixed on 2026-11-25 |
| TEST-htaccess.md, SETUP-deploy-key.md, TEST-forms.md, PREVIEW-first-upload.md | Hung's step guides for the server, each done and its result noted (2026-11-25) |
| GAPS-team.md | the questionnaire sent to the team, what each answer fills, what is answered |
| PAGES-CMS.md | Pages CMS: Hung's setup after the push, and the guide for the authors |
| JOIN-FORM.md | how to switch and change the Join form (three versions; what must also change in `send-mail.php`) |
