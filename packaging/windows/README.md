# Windows package

Builds `Mathix-<version>-setup.exe` (installer) and `Mathix-<version>-windows-portable.zip`
into `dist/`. GitHub Actions (`.github/workflows/windows.yml`) does this on every release; to
build by hand on Windows, install Python 3.11+ and [Inno Setup 6](https://jrsoftware.org/isdl.php),
then:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
```

| File | Role |
|------|------|
| `build.ps1` | the whole build: private virtualenv, icon, PyInstaller, installer, zip |
| `mathix.spec` | PyInstaller recipe (one folder, no console window, data files, hidden imports) |
| `mathix.iss` | Inno Setup script (per-user install, no administrator rights, Start menu entry) |
| `make_ico.py` | makes `mathix.ico` from the PNG icons |
| `entry.py` | what `mathix.exe` runs |

The installer is not code-signed, so Windows SmartScreen shows "Windows protected your PC" the
first time: choose **More info**, then **Run anyway**. Notes, settings and backups are never
removed by the uninstaller.
