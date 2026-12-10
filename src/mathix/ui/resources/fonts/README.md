# Serif font for titles

Mathix sets its titles (editor headings, panel titles, Settings pages) in **Source Serif 4**.
The font is free (SIL Open Font License 1.1) and has Greek letters, which Mathix uses a lot.

To ship it with Mathix, copy these files into this folder before building the wheel or the `.deb`:

- the font file, for example `SourceSerif4Variable-Roman.ttf` (and `SourceSerif4Variable-Italic.ttf`)
- its license text, saved as `OFL.txt`

Download: https://github.com/adobe-fonts/source-serif/releases (the "VAR" or "TTF" folder).

Without the files Mathix still works: it uses the first serif font the system has
(Source Serif, Noto Serif, DejaVu Serif, Liberation Serif, Georgia, Times New Roman).
