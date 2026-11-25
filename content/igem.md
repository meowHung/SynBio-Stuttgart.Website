---
# iGEM page. Sources: Build A igem.html (quote, steps, villages and their lines, icons © iGEM Foundation).
# V7 compares the page with and without "Our iGEM years".
title: iGEM – SynBioTeam Stuttgart
description: What the iGEM competition is, how it works, its Villages, and the Stuttgart team's iGEM years.
statement: What is iGEM?
quote: iGEM is an international not-for-profit organization dedicated to advancing the field of synthetic biology and building the global synbio workforce through education and competition, while cultivating an open, collaborative and cooperative community that strives to find solutions for a healthier, more resilient and sustainable world.
quote_source: iGEM Foundation
link: { label: igem.org, href: "https://igem.org" }
tabs:
  steps:    { name: How it works, meta: "4 steps" }
  villages: { name: Villages, meta: "{village_count} villages" }
  years:    { name: Our years, meta: "{project_count} projects, {first_year}–{last_year}" }
steps_heading: How does iGEM work?                 # Build A igem.html, sentence case
steps:                                             # Build A igem.html, A's words (C11)
  - { term: Pick a problem, pixel: pick-a-problem, text: "A real-world challenge, chosen by the team" }
  - { term: Design & build, pixel: design-and-build, text: Engineer DNA from standard biological parts }
  - { term: Test & share, pixel: test-and-share, text: "Measure, improve and share with everyone" }
  - { term: Grand Jamboree, pixel: grand-jamboree, text: "Present, get judged, win medals" }
villages_heading: The Villages
villages_text: "Every team joins a Village: a hub where teams and experts tackle the same kind of challenge together."
villages_link: { label: villages.igem.org, href: "https://villages.igem.org" }
villages_credit: Village icons © iGEM Foundation.
villages:                                          # Build A igem.html; spelling: [VERIFY: iGEM's own "&" or "and"]
  - { slug: agriculture, name: Agriculture, text: "Crops, soil & farming" }
  - { slug: art-design, name: Art & Design, text: Biology as a creative material }
  - { slug: biomanufacturing, name: Biomanufacturing, text: Cells as tiny factories }
  - { slug: bioremediation, name: Bioremediation, text: "Cleaning water, soil & air" }
  - { slug: climate-crisis, name: Climate Crisis, text: Carbon capture & adaptation }
  - { slug: conservation, name: Conservation, text: Protecting species & ecosystems }
  - { slug: diagnostics, name: Diagnostics, text: "Fast, affordable disease detection" }
  - { slug: fashion-cosmetics, name: Fashion & Cosmetics, text: Sustainable textiles & cosmetics }
  - { slug: food-nutrition, name: Food & Nutrition, text: "Healthier, sustainable food" }
  - { slug: foundational-advance, name: Foundational Advance, text: New tools for synthetic biology }
  - { slug: infectious-diseases, name: Infectious Diseases, text: Fighting pathogens }
  - { slug: oncology, name: Oncology, text: Detecting & treating cancer }
  - { slug: software-ai, name: Software & AI, text: Computing & AI for biology }
  - { slug: space, name: Space, text: Biology beyond Earth }
  - { slug: therapeutics, name: Therapeutics, text: New treatments & drug delivery }
years_heading: Our iGEM years
years_note: "Each year as a stair of three steps: one filled step for bronze, two for silver, three for gold. Open steps show what is left to the top."   # Build B
years_summary: "{gold} gold, {silver} silver, {bronze} bronze, {nominations} nomination so far"   # counted from data/projects.yml
in_progress: In progress
---
