"""The SynBioTeam site generator, run by tools/build.py (TECH.md §1 item 3).

Build B's tools/render.py is imported unchanged; these modules replace some of its
functions by assignment (render.read_yaml, .markdown_sections, .picture, .figure,
.base_page, .tongue_shapes, .gloss_start, .line_figure), so B's own page code uses
them too. Importing a module applies its replacements.

    common     paths, render.py and its settings, reading data/, parts of B switched off
    images     images/ and media/: sizes, <picture>, width and height from the file
    markdown   standard Markdown (markdown-it-py) with the site's own section rules
    design     project watermark marks, the paper tongue, the lettering, the theme
               classes in the stylesheet and its hashed name
    parts      text helpers, the page frame, contributor plates, member cards, forms
    pages      one renderer per page, and overview.html

Dependencies run one way: common <- images <- markdown; common <- design <- parts <- pages.
"""
