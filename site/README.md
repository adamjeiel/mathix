# Mathix website

Static site (plain HTML, CSS and a little JavaScript; no build step) in the same look as the
author's portfolio. `.github/workflows/pages.yml` publishes this folder to GitHub Pages.

To preview it on your computer: `python3 -m http.server -d site 8000` and open
http://localhost:8000. Text is Portuguese in the HTML; the English text is in each element's
`data-en` attribute (see `script.js`). When a new version is released, update the version in
`index.html` (search for `1.0.0`).
