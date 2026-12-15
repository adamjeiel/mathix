# UI specification

What the Mathix window does and how it behaves. The look itself (colors, radii, fonts) is in
[`design.md`](design.md). Decisions that shaped this are in [`docs/decisions/`](../decisions/).

## 1. Window layout
- **Sidebar (compact mode, like Zen Browser):** hidden by default; the editor uses the full
  width. Touching the left edge of the window slides the sidebar in, floating over the editor
  (the text does not move). It stays while the mouse is over it or a menu or dialog from it is
  open, and slides out shortly after the mouse leaves or when typing. Ctrl+\ shows or hides it.
  Fixed width. When no library is open it stays visible so the user finds the buttons.
- **File tree:** notes (`.md`), the images of the library and folders, read from disk. A click
  on a note opens it; a click on an image opens the image viewer (section 6).
- **No topbar, native title bar.** Open Library, Open Note and Settings are three buttons
  (icon and text) at the bottom of the sidebar.
- **Symbol panel (right):** docked (it pushes the writing area), no title bar of its own, shown
  or hidden with the button at the right end of the status bar.
- **Status bar:** open note (path inside the library), save state, word count, cursor
  line and column.
- **No tabs or multiple windows.** Opening a note replaces the current one.

## 2. Editor
- **Paper:** a math-notebook grid, or ruled paper (horizontal lines only) when the grid is off;
  the margin line on the left is always there. Every text line is one row tall. `#` and `##`
  titles are exactly two rows tall.
- **Fonts:** the interface font and the serif font of titles come from the appearance file;
  the editor font and size are in Settings. Ctrl + wheel, Ctrl + `+` / `-` zoom, Ctrl + `0`
  resets.
- **What it styles:** headings, bold, italic, strike, `[[note]]` links, web links, images,
  `$formulas$`, code, quotes, lists, task boxes, horizontal rules and table bars. The
  Markdown page of Settings is the reference.
- **Code** can be written with backticks (`` `code` `` and ```` ``` ```` blocks) or with
  apostrophes (`'code'` and `'''` blocks) for keyboards where the backtick is a dead key. An
  apostrophe opens inline code only after a space or punctuation and closes it before a space
  or punctuation, so `it's` and `d'água` stay text.
- **Find in the note:** Ctrl+F; Enter and Shift+Enter move; Esc closes.
- **External changes:** if the open note is changed on disk by another program, nothing is
  overwritten. At the next save Mathix asks: overwrite with my version, or keep my text as a
  "conflito" copy and load the disk version (the default, which loses nothing).

## 3. Shortcuts
| Keys | What it does |
| --- | --- |
| Ctrl+N | New note in the selected folder |
| Ctrl+S | Save now |
| Ctrl+B, Ctrl+I | Bold, italic |
| Ctrl+\ | Show or hide the sidebar |
| Ctrl+Enter | Show the formula under the cursor now |
| Ctrl+F | Find in the note |
| Ctrl+Shift+F | Search in all notes |
| Ctrl + wheel, Ctrl+`+`, Ctrl+`-`, Ctrl+0 | Zoom the text, reset |
| F2, Del | Rename, move to trash (in the sidebar) |

## 4. Theme and appearance
- **Theme:** Gruvbox, dark or light, or following the desktop (Settings > Appearance), applied
  live. The title bar and system dialogs follow the desktop, not Mathix.
- **Appearance file:** `appearance.toml` in the config folder (`~/.config/mathix`) holds
  `[fonts]`, `[titles]` and, for `dark` and `light`, an `interface` table (design tokens) and an
  `editor` table (editor palette). The button in Settings > Appearance creates it with every
  default and a comment on each line, and opens it. It is read at start-up and again whenever
  it is saved (a file watcher with a 400 ms wait). Missing lines keep the default; a wrong
  value is ignored and listed in a warning. Colors are `#rrggbb`; only `accent_soft` and
  `select_bg` accept `rgba(...)`.
- **Color schemes:** Settings > Appearance > Color scheme lists Gruvbox (the generated default)
  and four complete `appearance.toml` files shipped in `ui/resources/themes/` (Catppuccin,
  E-Ink, Ecology Green, Gran Turismo). **Apply** acts at once (not on OK): it writes the scheme
  over the appearance file and keeps the previous one as `appearance.toml.bak`; the file
  watcher repaints. A confirmation is asked only when the file holds the user's own values
  (no scheme matches). The list shows "Custom (your file)" first in that case. A scheme is
  recognised by its values, not its comments (`ui/themes/presets.py`, no Qt). Scheme names are
  proper names and are not translated.

## 5. Formula popup (decision: `docs/decisions/0002-latex-rendering-engine.md`)
- **What:** a formula between `$...$` or `$$...$$` is drawn as an image in a small card just
  below the text cursor line or the mouse pointer. The note on disk stays plain text.
- **When it shows:** when the text cursor rests inside a formula (about 300 ms), on Ctrl+Enter,
  or when the pointer rests over it (about 400 ms). **When it hides:** as soon as the user types
  or scrolls, the editor loses focus, the cursor leaves the formula, or the mouse moves away.
  These timings are a starting point, to be tuned after real use.
- **Look:** the same surface as menus (`panel` level, thin border, rounded corners).
- **When a formula cannot be drawn:** the card shows the raw text. No error dialog.
- It can be turned off in Settings.

## 6. Images
- **Pasting:** Ctrl+V with image data, or image files copied from a file manager, needs an open
  note. The image is saved in the attachments folder at the library root (Settings > Editor,
  default `Anexos`; a relative folder inside the library, an invalid name is refused with a
  message) as `img-YYYYMMDD-HHMMSS.png` (`-2`, `-3` if the same second), and the link
  `![](Anexos/img-....png)` is inserted, relative to the note.
- **Card:** the formula card also shows an image link, at most 480 x 320 px. A link to a file
  that is missing, is not an image, is too big or is outside the library shows "Image not found
  or not allowed" and the path. Web addresses are never loaded.
- **Viewer:** clicking an image in the file tree opens it in a window inside Mathix, fitted to the
  window and never enlarged past 100%. `+` / `-` or Ctrl + wheel zoom (5% to 800%), `0` fits
  again, `1` shows the real size, Esc closes. A file that cannot be read, or has more than 120
  million pixels, shows an error and the window keeps the previous image.
- Images are not part of the automatic backups yet.

## 7. Search in all notes
Ctrl+Shift+F opens a window that stays beside the editor (reused, not modal). The text box
starts with the selected text if it is one line. After a 250 ms pause the search reads the
notes in a background thread and adds results in batches; a new query cancels the old one. Each
result shows `folder/note.md:12` and the line, cut to about 160 characters around the match; a
name match shows only the path. Up and Down move through the results from the text box; Enter or
double-click opens the note and selects that line. Case and accents are ignored, several words
must be on the same line. Limits: 2 characters minimum, 300 results, notes over 2 MB skipped.
There is no index: the notes are read from disk each time.

## 8. Not in the current scope
Reading mode with all formulas drawn (v0.2), clickable `[[links]]`, tabs, step-by-step answers
(ADR 0003). See [`scope.md`](scope.md).
