# Project scope

Goal: a native, offline virtual notebook (Markdown on disk) with conveniences
for working with equations, for engineering study. This file is the single list
of what is in scope. Agents must not build anything that is not listed here.
Decisions behind the list are in `docs/decisions/`.

## v0.1.0 (released): the MVP
1. Open a folder as a library; reopen the last one at startup.
2. Folder/note tree read from disk (disk is the source of truth, ADR 0001).
3. Create, rename, delete (system trash) notes and folders.
4. Markdown editor with safe autosave.
5. Shortcuts: Ctrl+S, Ctrl+B, Ctrl+I.
6. Math: symbol toolbar (done) and rendering of `$...$` / `$$...$$` in a popup next to the
   cursor, using matplotlib mathtext plus an own layout for matrices, `cases` and `align`
   (ADR 0002, accepted). Done: (a) find the formula under the cursor (`math/latex/cursor.py`,
   first version written by the assistant so the popup works; the owner may rewrite it, the
   tests in `tests/unit/math/test_formula_cursor.py` define what it must do), (b) renderer
   behind an interface, with cache and text fallback, (c) popup, with an on/off setting.
7. Dark Gruvbox theme with the chosen colors.
8. Automatic periodic backup with fixed values (every 10 min, only if notes changed, keep last 10),
   as `.zip` files in `~/.mathix/backups/<library>/`, outside the library.
9. Settings window: library opened at startup (last one or a fixed folder), editor font and size,
   autosave delay, grid and line numbers, interface font size, sidebar mode, backup options.
10. Language selector (English, Portuguese, Spanish, German) with every UI text in separate
    translation files, so adding or removing a language is easy (done; see
    `docs/development/translations.md`). The language is applied the next time Mathix starts.
11. `.desktop` launcher (`mathix --install-desktop`) and GitHub release (done in 0.1.0; steps in
    `docs/development/release-checklist.md`).

## v0.1.1
Corrections from the external audit (data safety, backups, start-up, renderer, editor) and the
light theme: Settings > Appearance > Theme (follow the system, dark or light), applied live
(`ui/themes/manager.py`). Small conveniences: reopen the last note, `mathix note.md`, editor
notebook margin line and ruled paper, serif titles, zoom (Ctrl + wheel), find in the note (Ctrl+F), AppStream metadata, `.deb` checksum.

## v0.1.2 (released)
- **Images in notes:** paste an image or an image file, saved in the attachments folder (Settings,
  default `Anexos`) and linked as `![](Anexos/img.png)`; a card shows it under the cursor or
  pointer; the file tree lists images and a click opens them in Mathix's viewer.
- **Search in all notes** (Ctrl+Shift+F): case and accent insensitive, in a background thread.
- **Appearance file** (`appearance.toml`): every color, the fonts and the title sizes, editable
  by hand, reloaded when saved.
- **Code with apostrophes:** `'code'` and triple-apostrophe blocks next to the usual backticks.
- **More Markdown styling:** quote marks, task boxes, horizontal rules, table bars, clearer code.

- **Windows package:** a per-user installer (`.exe`) and a portable `.zip`, built by GitHub
  Actions (`packaging/windows/`). Not code-signed.

Backups hold the `.md` notes and the images (png, jpg, gif, bmp, webp, svg) of the library.

## v1.0.0 (released)
- **Color schemes:** Gruvbox plus Catppuccin, E-Ink, Ecology Green and Gran Turismo, chosen in
  Settings > Appearance and applied over the appearance file.
- **Sidebar:** drag and drop to move notes, images and folders (issue #8; image links of a moved
  note are adjusted), and a draggable edge to resize it, remembered (issues #10, #11).
- **First run and consent:** a one-time welcome with mandatory Yes/No permissions
  (`auto_align_tables`, `relink_images_on_move`, flag `onboarding_done`); the app edits note text
  only with consent, notes stay plain Markdown, a status-bar badge shows the state.
- **Visual polish:** themed `Button`, calm fades/shadows (`ui/widgets/motion.py`), empty states,
  search/backup loading marks, `animations` setting to turn motion off.
- **Settings:** grouped pages, search, tooltips, per-page reset, live preview of theme/scheme/
  colors/fonts, single-color editing saved into `appearance.toml`.
- **Editor:** justified text, on by default with an opt-out toggle (issue #15); fixed-width table rows and
  Ctrl+Shift+T, a right-click item and automatic alignment (when the cursor leaves a table; setting
  `auto_align_tables`, off by default; needs consent) to even out the columns of a table (issue #16); colors for Python and C in code
  blocks fenced with ```python / ```c (issue #17).

## v1.1 (in progress)
Read-only preview of the open note (Ctrl+E, issue #19): formulas and images drawn, no editing,
no live preview, no PDF export.

## Next (v0.2)
Colored multi-tags on folders; `[[Note]]` links;
custom folder order; editable favorites/formulary; read mode / side panel with
all formulas rendered; Tab snippets, auto-close of brackets, explained LaTeX errors.

## Packaging in progress
Flatpak recipe in `packaging/flatpak/` (written, waiting for a first real build on Linux).

## Later (no date)
Step-by-step solving engine and the "show answers" box: the owner's own engine in C, working
on the formula as text (ADR 0003; SymPy only as a development-time checker, never shipped).
Numeric calculator, units (pint), function plots, plugins, visual formula editor, Drive.
