# Flatpak package

Builds Mathix as a Flatpak (`io.github.adamjeiel.mathix`), which runs on any Linux
distribution. PySide6 comes from the `io.qt.PySide.BaseApp` base app; matplotlib and its
helpers are installed while building.

**Status: written but not yet test-built.** The first build may need small fixes (runtime
version, a missing Python helper). Please try it once and report what happens.

## Build and try it locally

```bash
sudo apt install flatpak flatpak-builder        # or your distribution's equivalent
flatpak remote-add --if-not-exists --user flathub https://flathub.org/repo/flathub.flatpakrepo
flatpak-builder --user --install-deps-from=flathub --force-clean --install \
    build-dir packaging/flatpak/io.github.adamjeiel.mathix.yml
flatpak run io.github.adamjeiel.mathix
```

To make a single file to hand to someone (this is what the GitHub workflow does):

```bash
flatpak-builder --user --install-deps-from=flathub --force-clean \
    --repo=repo build-dir packaging/flatpak/io.github.adamjeiel.mathix.yml
flatpak build-bundle repo mathix.flatpak io.github.adamjeiel.mathix
flatpak install --user mathix.flatpak
```

## Files

| File | Role |
|------|------|
| `io.github.adamjeiel.mathix.yml` | the recipe (runtime, permissions, build steps) |
| `io.github.adamjeiel.mathix.desktop` | menu entry, named after the app id as Flatpak requires |

The icons and the AppStream description are reused from `src/mathix/ui/resources/icons/` and
`packaging/appstream/`.

## Permissions

The app can open the user's home folder (notes live in folders the user chooses) and has **no
network access**. Narrow `--filesystem=home` to `--filesystem=xdg-documents` if you prefer; the
file chooser still works through the portal for other folders.

## Publishing on Flathub (later)

Flathub builds without internet, so the `python-deps` module would have to list every Python
package as a fixed download (generate it with
[flatpak-pip-generator](https://github.com/flatpak/flatpak-builder-tools/tree/master/pip)) and
the `mathix` module would use a `git` source with a tag. That is a separate step.
