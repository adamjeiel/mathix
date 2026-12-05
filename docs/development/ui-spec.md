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
- **External File Changes:** Loaded silently without prompting.
- **Background Style:** Math notebook grid style (fine lines, low contrast).
- **Font:** Helvetica across the entire UI.

## 4. Theme & Appearance
- **Palette:** Gruvbox, dark for now. Values and rules: see `design.md`.

## 5. Behavior & Shortcuts
- **Autosave / Backup:** Fixed second intervals; backup defaults to standard local location.
- **Shortcuts:** `Ctrl+S` (save), `Ctrl+B` (bold), `Ctrl+I` (italic), etc.
- **Math Symbols:** Favorites supported, manual reordering postponed.
