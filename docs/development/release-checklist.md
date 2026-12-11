# Release checklist

Steps to publish a version (example: `0.1.1`). The version is written in one place only:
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

Check each item in the real app and tick it off:

- [ ] Open a library; the folders and notes in the sidebar match the disk.
- [ ] Create, rename and move a note to the trash; the open note follows a rename.
- [ ] Type, close the app and open it again: the text is there.
- [ ] Change the open note in another program: Mathix asks what to do and loses nothing.
- [ ] Write `$x^2$`, `$$\frac{a}{b}$$` and a matrix; rest the text cursor on each, then the
      mouse: the popup appears below, and goes away when typing or moving.
- [ ] A multi-line `$$ ... $$`: the popup opens under its last line.
- [ ] Write a broken formula (`$\frac{a}{$`): the popup shows the raw text, no error window.
- [ ] Click a symbol in the right panel: it is inserted at the cursor.
- [ ] Settings: change a few options, press OK, restart: they are kept.
- [ ] Settings > Language: pick each language, restart, look at the sidebar, status bar and
      Settings window (German has the longest words: look for cut-off text).
- [ ] The compact sidebar opens when the mouse touches the left edge and hides after a moment.
- [ ] Look at the checkboxes in Settings: checked and unchecked are easy to tell apart.
- [ ] Settings > Theme: system, dark and light; switching while the app runs recolors the
      sidebar, editor, icons and the Markdown reference.
- [ ] Turn the grid off in Settings > Editor: only horizontal rules remain, one under each text
      line (also under headings), and the margin line stays on the left in both modes.
- [ ] Titles (`#` headings, library name, Settings pages, note path) are in a serif font. To ship
      Source Serif 4, copy it into `src/mathix/ui/resources/fonts/` first (see the README there).
- [ ] Paste a screenshot in a note: `Anexos/img-....png` is created and `![](...)` appears;
      resting the cursor on the link shows the image; a wrong path shows the "not found" card.
- [ ] Close with a note open and start again: the same note comes back.
- [ ] `mathix some-note.md` opens that note; "Open with Mathix" works in the file manager.
- [ ] Click an image in the file tree: it opens in Mathix (not in another program), fits the window, zooms with +/-, Ctrl + wheel, 0 and 1, closes with Esc.
- [ ] Ctrl+Shift+F: typing "calculo" finds "Cálculo"; results show while typing without freezing; Enter and double-click open the note on that line; closing the window during a search does not hang.
- [ ] Ctrl + wheel zooms, Ctrl+0 resets; Ctrl+F finds text, Enter / Shift+Enter move, Esc closes.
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

## Debian package

Publishing the release triggers `.github/workflows/deb.yml`, which builds the `.deb` on
Ubuntu 24.04, installs it, runs `mathix --version` and attaches it to the release. Check
the Actions tab, then confirm the `.deb` appears under the release assets. To build it by
hand: `./packaging/deb/build-deb.sh` (needs internet; output in `dist/`).
