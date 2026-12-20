# Release checklist

Steps to publish a version (example: `1.0.0`). The version is written in one place only:
`__version__` in `src/mathix/__init__.py` (`pyproject.toml` reads it from there).

## 1. Prepare

1. Everything is merged on `main` and CI is green on GitHub.
2. `CHANGELOG.md` has a `## [X.Y.Z] - YYYY-MM-DD` section with what changed, and the
   `[Unreleased]` section above it is empty.
3. Locally, in the virtual environment:
   ```bash
   ruff check src tests
   ruff format --check src tests
   pytest
   ```

## 2. Try it for real (needs a screen)

Check each item in the real app and tick it off. The Qt parts of the code are skipped by the
tests on a machine without PySide6, so this list is what covers them.

**Notes and files**
- [ ] Open a library; the folders and notes in the sidebar match the disk.
- [ ] Create, rename and move a note to the trash; the open note follows a rename.
- [ ] Type, close the app and open it again: the text is there, and the same note comes back.
- [ ] Change the open note in another program: Mathix asks what to do and loses nothing.
- [ ] `mathix some-note.md` opens that note; "Open with Mathix" works in the file manager.

**Formulas**
- [ ] Write `$x^2$`, `$$\frac{a}{b}$$` and a matrix; rest the text cursor on each, then the
      mouse: the popup appears below, and goes away when typing or moving.
- [ ] A multi-line `$$ ... $$`: the popup opens under its last line.
- [ ] Write a broken formula (`$\frac{a}{$`): the popup shows the raw text, no error window.
- [ ] Click a symbol in the right panel: it is inserted at the cursor.

**Editor**
- [ ] Ctrl + wheel zooms, Ctrl+0 resets; Ctrl+F finds text, Enter / Shift+Enter move, Esc closes.
- [ ] Turn the grid off in Settings > Editor: only horizontal rules remain, one under each text
      line (also under headings), and the margin line stays on the left in both modes.
- [ ] Titles (`#` headings, library name, Settings pages, note path) are in a serif font. To ship
      Source Serif 4, copy it into `src/mathix/ui/resources/fonts/` first (see the README there).
- [ ] Markdown styling: a note with a quote, `code` and `'code'`, a fenced block with backticks
      and one with `'''`, `- [ ]` and `- [x]`, `---` and a table. Each looks different from
      plain text, and `it's` and `d'água` stay plain.

**Images**
- [ ] Paste a screenshot in a note: `Anexos/img-....png` is created and `![](...)` appears with
      its own color; resting the cursor on the link shows the image; a wrong path shows the
      "not found" card.
- [ ] Settings > Editor > images folder: a new name is used by the next paste; `/tmp` or `..` is
      refused with a message.
- [ ] Click an image in the file tree: it opens in Mathix (not in another program), fits the
      window, zooms with +/-, Ctrl + wheel, 0 and 1, closes with Esc.

**Search**
- [ ] Ctrl+Shift+F: typing "calculo" finds "Cálculo"; results show while typing without
      freezing; Enter and double-click open the note on that line; closing the window during a
      search does not hang.

**Look and settings**
- [ ] Settings: change a few options, press OK, restart: they are kept.
- [ ] Settings > Language: pick each language, restart, look at the sidebar, status bar and
      Settings window (German has the longest words: look for cut-off text).
- [ ] Settings > Theme: system, dark and light; switching while the app runs recolors the
      sidebar, editor, icons and the Markdown reference.
- [ ] Look at the checkboxes in Settings: checked and unchecked are easy to tell apart.
- [ ] The compact sidebar opens when the mouse touches the left edge and hides after a moment.
- [ ] Settings > Appearance > Color scheme: pick each scheme in dark and light; the window
      repaints at once, before OK (Cancel undoes it); with edits in the file a question appears and `appearance.toml.bak`
      is created; applying Gruvbox restores the default look.
- [ ] Settings > Appearance > "Edit appearance file": the file opens; change `h1_scale` and a
      color, save, and the open window changes by itself; a wrong value shows a warning
      listing the ignored lines.

**Launcher**
- [ ] `mathix --install-desktop`: Mathix appears in the application menu with its icon and
      starts from there. `mathix --uninstall-desktop` removes it again.

## 3. Build and test the package

```bash
pip install build
python -m build            # creates dist/mathix-X.Y.Z.tar.gz and dist/mathix-X.Y.Z-py3-none-any.whl
python3 -m venv /tmp/mathix-try && /tmp/mathix-try/bin/pip install dist/*.whl
/tmp/mathix-try/bin/mathix --version
```

The wheel must start with the icons and translations included (a test checks that they are
listed for packaging).

## 4. Tag and publish

```bash
git tag -a vX.Y.Z -m "Mathix X.Y.Z"
git push origin vX.Y.Z
gh release create vX.Y.Z dist/*.whl dist/*.tar.gz --title "Mathix X.Y.Z" --notes-file RELEASE-NOTES.md
```

Without the `gh` tool: GitHub > Releases > "Draft a new release", pick the tag, paste the
notes and attach the two files from `dist/`.

## 5. After

Start the next section in `CHANGELOG.md` (`## [Unreleased]`) and, if the next version is
already decided, raise `__version__`.

## Windows package

Publishing the release also triggers `.github/workflows/windows.yml` (`windows-latest`). It
builds with PyInstaller and Inno Setup, installs the result silently, starts it for ten
seconds and uninstalls it. Confirm `Mathix-<version>-setup.exe` and
`Mathix-<version>-windows-portable.zip` appear under the release assets. Then, on a real
Windows PC (the automatic check does not open a visible window):

- [ ] Install, start from the Start menu, open a library, write a note with a formula.
- [ ] Paste an image; it lands in `Anexos` and its card shows.
- [ ] Settings > Appearance > "Edit appearance file" opens the file; saving it updates the window.
- [ ] Start a second Mathix: it must refuse (one copy at a time).
- [ ] Uninstall: the notes and `%APPDATA%\mathix` stay.

To build by hand: `powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1`.

## Flatpak

Publishing the release also triggers `.github/workflows/flatpak.yml`, which builds
`mathix.flatpak` and attaches it. Confirm it appears under the release assets, then
`flatpak install --user mathix.flatpak` and start it. See `packaging/flatpak/README.md`.

## Debian package

Publishing the release triggers `.github/workflows/deb.yml`, which builds the `.deb` on
Ubuntu 24.04, installs it, runs `mathix --version` and attaches it to the release. Check
the Actions tab, then confirm the `.deb` appears under the release assets. To build it by
hand: `./packaging/deb/build-deb.sh` (needs internet; output in `dist/`).
