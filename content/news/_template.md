---
# TEMPLATE for a news issue. This file is never published: files starting with "_" are skipped
# by the build and hidden in Pages CMS (.pages.yml: exclude).
#
# How to write a new issue by hand:
#   1. Copy this file into content/news/ and name the copy like the CMS does:
#      date-short-title.md, for example 2026-12-03-plate-reader.md
#      (lower case, no spaces). Issues are numbered in file order, so the date first keeps them
#      in order; the newest is shown first. The name becomes the address: news/2026-12-03-plate-reader.html
#   2. Fill in every field below and replace the text under the headings.
#   3. Delete these comment lines (the ones starting with #) if you like; they are not shown anyway.
#   4. Rebuild (python3 tools/build.py) and open dist/news.html to check it.
#
# Text in [square brackets] shows on the page as a grey [GAP] note and stops the upload to the
# live site, so replace all of it before you publish.

title: "[GAP: title of the issue, one line]"
date: "[GAP: date, written like 3 December 2026]"

# Kind of issue, one of: technique (a method explained) | breakthrough (a result) |
# human-practices (the project and the world outside the lab) | team (anything else)
type: technique

# Who it is written for, one of: For everyone | For students in the lab
audience: For everyone

# The project it belongs to, one of: brobiotics | aralex | dentozym | tardisun | lac-man |
# phycovi | tagc | lutp
project: brobiotics

# One or two sentences; shown in the list of issues and on the home page.
summary: "[GAP: summary in one or two sentences]"

# Exactly three short points, shown in the "In short" box.
in_short:
  - "[GAP: first point]"
  - "[GAP: second point]"
  - "[GAP: third point]"

# Photo (optional). Delete the whole block, from "photo:" down to "credit:", if there is none.
# The file goes into images/photos/ (a hand-written issue) or media/news/ (uploaded in the CMS).
photo:
  file: photos/example.jpeg
  alt: "[GAP: what the photo shows, for people who can't see it]"
  caption: "[GAP: caption]"
  credit: "Photo: SynBio Team Stuttgart"

# The text below starts with a heading. Anything written above the first heading is not shown,
# and the build stops until the issue starts with one. Each "## heading" starts a new part.
# The word in {curly brackets} is the part's short name for links (one word, no spaces).
---

## What it is {What}

[GAP: the first part of the text]

## How we use it {Use}

[GAP: the second part]

## Why it matters {Why}

[GAP: the third part]
