# Project scope

Goal: a native, offline virtual notebook (Markdown on disk) with conveniences
for working with equations, for engineering study. This file is the single list
of what is in scope. Agents must not build anything not listed under MVP.

## MVP (v0.1)
1. Open a folder as a library; reopen the last one at startup.
2. Folder/note tree read from disk (disk is the source of truth, ADR 0001).
3. Create, rename, delete (system trash) notes and folders.
4. Markdown editor with safe autosave.
5. Shortcuts: Ctrl+S, Ctrl+B, Ctrl+I.
6. Math: symbol toolbar (done) and rendering of `$...$` / `$$...$$` in a
   preview strip (engine per ADR 0002, still open).
7. Dark Gruvbox theme with the chosen colors.
8. Automatic periodic backup with fixed values (every 10 min, only if notes changed, keep last 10),
   as `.zip` files in `~/.mathix/backups/<library>/`, outside the library.
9. Settings window: library opened at startup (last one or a fixed folder), editor font and size,
   autosave delay, grid and line numbers, interface font size, sidebar mode, backup options.
10. Language selector (Portuguese/English) with every UI text in separate translation files,
    so adding or removing a language is easy (its own patch, after Settings).
11. `.desktop` launcher and GitHub release.

## Next (v0.2)
Light/dark theme switch (added to Settings); colored multi-tags on folders; `[[Note]]` links;
custom folder order; editable favorites/formulary; read mode / side panel with
all formulas rendered; Tab snippets, auto-close of brackets, explained LaTeX errors.

## Later (no date)
"Show answers" and step checking (SymPy), numeric calculator, units (pint),
function plots, global search, plugins, visual formula editor, Drive, Flatpak.
