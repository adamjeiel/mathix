# Builds the Windows program, the installer and a portable zip into dist\.
#
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
#
# Needs Python 3.11+ and Inno Setup 6 (https://jrsoftware.org/isinfo.php). Everything
# else is installed into a private virtual environment under build\windows.
param([string]$Python = "python")

$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")

function Invoke-Checked {
    # PowerShell does not stop when a program fails, so every call is checked here.
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) { throw "$Program failed (exit code $LASTEXITCODE)" }
}

$source = Get-Content src\mathix\__init__.py -Raw
if ($source -notmatch '__version__ = "([^"]+)"') { throw "version not found in src\mathix\__init__.py" }
$version = $Matches[1]
Write-Host ">> Building Mathix $version for Windows"

$work = "build\windows"
if (Test-Path $work) { Remove-Item $work -Recurse -Force }
New-Item -ItemType Directory -Path $work | Out-Null

Invoke-Checked $Python @("-m", "venv", "$work\venv")
$py = "$work\venv\Scripts\python.exe"
Invoke-Checked $py @("-m", "pip", "install", "--quiet", "--upgrade", "pip")
# The same Qt package the .deb uses (Essentials is smaller than the full PySide6).
Invoke-Checked $py @("-m", "pip", "install", "--quiet", "--no-deps", ".")
Invoke-Checked $py @("-m", "pip", "install", "--quiet", "PySide6-Essentials", "matplotlib", "pyinstaller")

Invoke-Checked $py @("packaging\windows\make_ico.py")
Invoke-Checked $py @(
    "-m", "PyInstaller", "--noconfirm", "--clean",
    "--distpath", "$work\dist", "--workpath", "$work\pyinstaller",
    "packaging\windows\mathix.spec"
)

$iscc = (Get-Command ISCC.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) {
    $iscc = @(
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
        "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $iscc) { throw "Inno Setup 6 was not found. Install it from https://jrsoftware.org/isdl.php" }
Invoke-Checked $iscc @("/Qp", "/DMathixVersion=$version", "packaging\windows\mathix.iss")

$zip = "dist\Mathix-$version-windows-portable.zip"
if (Test-Path $zip) { Remove-Item $zip }
Compress-Archive -Path "$work\dist\Mathix" -DestinationPath $zip

Write-Host ">> Done:"
Get-ChildItem "dist\Mathix-$version-*" | ForEach-Object { Write-Host "   $($_.FullName)" }
