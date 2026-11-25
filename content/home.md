---
# Homepage (docs/DESIGN.md §12). A's order: statement, current project, who we
# are, projects, iGEM, (news), sponsors. V1 compares A's and B's words.
title: SynBioTeam – University of Stuttgart
description: "The SynBio Team of the University of Stuttgart: a student research team in synthetic biology that takes part in iGEM."

statement: The SynBio Team gives students the opportunity to carry out their own research project.   # Build A about.html (V1: version 2 chosen)

who:
  heading: Who we are                                  # V1: version 2 chosen
  text:                                                # Build A about.html
    - We are Bachelor's and Master's students who organized ourselves into a team, advised by professors, PhD students and former team members in our weekly meetings.
    - "Our goal: refine our project and compete with it at iGEM."
  photo:
    file: SynBio2026_group_photo.jpeg
    width: 1600
    height: 1200
    alt: The SynBio Team 2026 in front of a science-themed mural, some seated on a pink sofa
    caption: "[GAP: occasion and place], 2026"
    credit: "Photo: SynBio Team Stuttgart"
  link: { label: About us, href: about.html }
  team_link: { label: Meet the team, href: team.html }

tabs:
  who:      { name: About,    meta: "" }
  projects: { name: Projects, meta: "{project_count} projects, {first_year}–{last_year}" }
  igem:     { name: iGEM,     meta: "Taking part since {first_year}" }
  news:     { name: News,     meta: "{issue_count} issues" }
  contributors: { name: Contributors, meta: "{contributor_count} supporters" }

projects_heading: Our projects
projects_text: "Every past year with its medal. Summaries, teams and wiki links are on the projects page. [VERIFY: Build B wording]"

igem_heading: What is iGEM?
igem_link: { label: igem.org, href: "https://igem.org" }

contributors_heading: Contributors and partners
contributors_link: { label: Become a contributor, href: contributors.html }
contributors_text: Our research and student lab operations are made possible through the support of our contributors and partners.   # Build A index.html, without "generous" and the filter sentence; "contributors" instead of "sponsors" (2026-11-18)
---
