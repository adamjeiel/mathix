# UI Specification - Mathix (Phase 5 Guidelines)

This document records the user-defined UI requirements for the Mathix desktop application.

## 1. Window Layout & Sidebar
- **Sidebar (compact mode, like Zen Browser):** hidden by default; the editor uses the full width. Touching the left edge of the window slides the sidebar in, floating over the editor (the text does not move). It stays while the mouse is over it or a menu/dialog from it is open, and slides out shortly after the mouse leaves or when typing. Ctrl+\ shows/hides it from the keyboard. Fixed width (no user resizing) for now.
- **Title Bar:** Native system title bar.
- **No topbar.** Open Library, Open Note and Settings are three buttons (icon + text) at the bottom of the sidebar, so they appear with it. When no library is open the sidebar stays visible so the user finds them.
- **Status bar:** open note (path inside the library), save state, word count, cursor line/column.

## 2. Math Toolbar (Right Panel)
- **Behavior:** Docked (pushes the central writing area). No title bar of its own; it is shown or hidden with the button at the right end of the status bar.

## 3. Editor & Navigation
- **Tabs / Windows:** No tabs or multi-windows. Opening a note replaces the current view.
- **External File Changes:** If the open note is changed on disk by another program, nothing is overwritten. At the next save Mathix asks: overwrite with my version, or keep my text as a "conflito" copy and load the disk version (default, loses nothing).
- **Background Style:** Math notebook grid style (fine lines, low contrast).
- **Font:** Helvetica across the entire UI.

## 4. Theme & Appearance
- **Palette:** Gruvbox, dark for now. Values and rules: see `design.md`.

## 5. Behavior & Shortcuts
- **Autosave / Backup:** Fixed second intervals; backup defaults to standard local location.
- **Shortcuts:** `Ctrl+S` (save), `Ctrl+N` (new note), `Ctrl+B` (bold), `Ctrl+I` (italic), `Ctrl+\` (show/hide sidebar), `Ctrl+Enter` (show the formula under the cursor now).
- **Math Symbols:** Favorites supported, manual reordering postponed.

## 6. Formula popup (decision: `docs/decisions/0002-latex-rendering-engine.md`)
- **What:** a formula written between `$...$` or `$$...$$` is drawn as an image in a small popup, either just below the text cursor line or just below the mouse pointer. The note on disk stays plain text.
- **When it shows:** when the text cursor rests inside a formula (about 300 ms) or on a shortcut (Ctrl+Enter); or when the mouse pointer rests over a formula (about 400 ms). **When it hides:** as soon as the user types or scrolls, the editor loses focus, the cursor leaves the formula, or the mouse moves or leaves. These details are a starting point, to be adjusted after the first real test.
- **Look:** same surface as menus (`panel` level with a thin border and rounded corners), text color from the theme, so it never looks pasted on top.
- **When a formula cannot be drawn:** the popup shows the raw text. No error dialog.
- **Not in the MVP:** reading mode with all formulas drawn (v0.2), step-by-step answers (ADR 0003).
