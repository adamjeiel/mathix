# Design system (Gruvbox refined)

All visual values live in `src/mathix/ui/themes/tokens.py`. The application style sheet is
generated from them (`stylesheet.py`) and the icons are drawn in `ui/resources/icon_art.py`.
No other file should contain a color, a radius or a font size of its own.

The user can override these defaults, and the editor colors in `editor/palette.py`, from
`appearance.toml` (see `ui-spec.md`, section "Theme and appearance"). The defaults stay here in
the code; the file only changes what it lists. Ready-made schemes (Catppuccin, E-Ink, Ecology
Green, Gran Turismo) are complete copies of that file in `ui/resources/themes/`.

## Principles
1. **Depth through surfaces, not through effects.** Qt style sheets have no shadows, so four
   flat levels carry the hierarchy: `chrome` (frame: sidebar, status bar, symbol panel)
   < `panel` (inputs, cards, menus) < `canvas` (the page, the owner's `#3c3836`) < `raised` (buttons).
2. **One accent.** Amber (`accent`) marks what is focused, selected, checked or primary. Nothing else is amber.
3. **Quiet by default.** Secondary information (status bar, panel titles) uses `text_muted`.
4. **Readable first.** Every text/background pair used is checked by `tests/unit/ui/test_design_tokens.py`
   (WCAG contrast 4.5:1). Changing a token that breaks a pair fails the tests.
5. **Rounded and spaced.** Radius 6 px for controls, 8 px for cards; spacing in steps of 4 px.

## How a widget gets its look
- Give it an object name (`setObjectName("symbolButton")`) and add a rule in `stylesheet.py`.
- A plain `QWidget` subclass needs `setAttribute(Qt.WA_StyledBackground, True)` to show a background.
- Icons: add the drawing to `icon_art.py` (24 x 24 grid, 1.8 px round lines) and use `make_icon(name)`.
- The Markdown editor styles itself from `editor/palette.py`; the global style sheet must not touch it.

## Floating surfaces (menus, tooltips, the formula popup)
Use the `panel` level, a 1 px `border` line and the control radius. They never use `accent` as a background.

## Not possible with Qt style sheets (do not try)
Shadows, transitions, gradients on borders, custom properties, letter spacing.
