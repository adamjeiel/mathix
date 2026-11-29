# UI Specification - Mathix (Phase 5 Guidelines)

This document records the user-defined UI requirements for the Mathix desktop application.

## 1. Window Layout & Sidebar
- **Sidebar:** Fixed width for now (no user resizing); automatically hides when typing and reappears when typing stops.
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
