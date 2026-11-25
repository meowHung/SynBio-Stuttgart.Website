# media/

Uploads from Pages CMS (TECH.md §7): photos for news issues, outreach events and team portraits. The CMS puts them here (`media/news/`, `media/outreach/`, `media/team/`, created with the first upload) and writes them into the text as `/media/news/<file>.jpg`.

- The build copies this folder to `dist/media/` and makes the phone and tablet sizes of every JPEG photo; width and height come from the file, so nobody types them.
- In Markdown: `![What the photo shows](/media/news/plate-reader.jpg)`. The text in the brackets is what screen readers read; describe the photo.
- An image from another website is not shown, only linked: loading it would send each visitor's address to that site.
- Only photos with the consent of the people on them (privacy policy). Portraits 4:5, at least 800 × 1000 px.
- Photos and logos the coders manage (project logos, contributor logos, campus and lab photos) live in `images/`, not here.

This file itself is not copied to the site.
