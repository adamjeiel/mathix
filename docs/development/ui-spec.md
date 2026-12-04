# UI Specification - Mathix (Phase 5 Guidelines)

This document records the user-defined UI requirements for the Mathix desktop application.

## 1. Window Layout & Sidebar
- **Sidebar (compact mode, like Zen Browser):** hidden by default; the editor uses the full width. Touching the left edge of the window slides the sidebar in, floating over the editor (the text does not move). It stays while the mouse is over it or a menu/dialog from it is open, and slides out shortly after the mouse leaves or when typing. Ctrl+\ shows/hides it from the keyboard. Fixed width (no user resizing) for now.
- **Title Bar:** Native system title bar.
- **Topbar Options:** Open Library, Open Note, Settings.

## 2. Math Toolbar (Right Panel)
- **Behavior:** Docked (pushes the central writing area).

## 3. Editor & Navigation
- **Tabs / Windows:** No tabs or multi-windows. Opening a note replaces the current view.
- **External File Changes:** Loaded silently without prompting.
- **Background Style:** Math notebook grid style (fine lines, low contrast).
- **Font:** Helvetica across the entire UI.

## 4. Theme & Appearance
- **Palette:** Gruvbox theme applied universally for both light and dark modes.

## 5. Behavior & Shortcuts
- **Autosave / Backup:** Fixed second intervals; backup defaults to standard local location.
- **Shortcuts:** `Ctrl+S` (save), `Ctrl+B` (bold), `Ctrl+I` (italic), etc.
- **Math Symbols:** Favorites supported, manual reordering postponed.
