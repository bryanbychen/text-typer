[CmdletBinding()]
param(
    [string]$Python = "python",
    [string]$Output = (Join-Path (Get-Location) "dist")
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$licenses = Join-Path $PSScriptRoot "licenses"
$notice = Join-Path $PSScriptRoot "THIRD-PARTY-NOTICES.txt"
$exe = Join-Path $Output "TextTyper-windows-x64.exe"

function Assert-Exit([string]$Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit $LASTEXITCODE)" }
}

& $Python -c 'import sys,sysconfig,importlib.metadata as m; assert sys.version_info[:3] == (3, 14, 9) and sysconfig.get_platform() == "win-amd64", "Python 3.14.9 x64 required"; assert m.version("pyinstaller") == "6.22.3", "PyInstaller 6.22.3 required"; import tkinter as tk; assert tk.Tcl().eval("info patchlevel") == "9.0.4", "Tcl 9.0.4 required"'
Assert-Exit 'Build environment check'
if (-not (Test-Path -LiteralPath $Output)) { New-Item -Path $Output -ItemType Directory | Out-Null }
if (Test-Path -LiteralPath $exe) { throw "Choose a fresh output directory; existing EXE will not be overwritten." }
$Output = (Resolve-Path -LiteralPath $Output).Path
$exe = Join-Path $Output "TextTyper-windows-x64.exe"
$work = Join-Path (Split-Path -Parent $Output) ("text-typer-build-" + [guid]::NewGuid().ToString("N"))
New-Item -Path $work -ItemType Directory | Out-Null
Push-Location -LiteralPath $root
try {
    & $Python -B -m unittest discover -s tests -v
    Assert-Exit 'Input and settings unit tests'
    & $Python -B -m PyInstaller --noconfirm --onefile --windowed --noupx --name TextTyper-windows-x64 `
        --distpath $Output --workpath (Join-Path $work "work") --specpath (Join-Path $work "spec") `
        --exclude-module ssl --exclude-module _ssl --exclude-module _hashlib --version-file (Join-Path $PSScriptRoot "windows-version.txt") `
        --add-data "$licenses;notices" --add-data "$notice;notices" (Join-Path $root "text_typer.pyw")
    Assert-Exit 'PyInstaller build'
    $hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $exe).Hash.ToLowerInvariant()
    ($hash + "  TextTyper-windows-x64.exe") | Set-Content -LiteralPath (Join-Path $Output 'SHA256SUMS.txt') -Encoding ascii
    Copy-Item -LiteralPath $notice -Destination $Output
    Copy-Item -LiteralPath $licenses -Destination $Output -Recurse
} finally {
    Pop-Location
}
