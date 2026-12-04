# SynBioTeam Stuttgart website

The website of the SynBioTeam, a student research team at the University of Stuttgart that takes part in iGEM: [igem-stuttgart.de](https://igem-stuttgart.de).

The site is generated: texts live in `content/`, facts in `data/`, layout in `templates/`, styles, scripts and fonts in `assets/`, photos and logos in `images/`, CMS uploads in `media/`. `static/` is copied unchanged (the form mailer, the server rules and the archived iGEM wikis).

## Build

Needs Python 3.12 or newer.

```sh
python3 -m pip install -r tools/requirements.txt
python3 tools/build.py      # writes dist/; open dist/index.html
python3 tools/check.py      # must end with "0 findings"
```

Every push to `main` builds the site, runs the checks and uploads it (`.github/workflows/deploy.yml`). If a check fails, nothing is uploaded.

Outreach events, team members and contributors can also be edited in [Pages CMS](https://pagescms.org) (`.pages.yml`).
