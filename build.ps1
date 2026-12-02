# Builds the portable Windows zip: source code + Python + libraries.
# Usage: powershell -ExecutionPolicy Bypass -File build.ps1 -Version 1.0.0 [-UpdateLock]
param(
    [ValidatePattern('^[0-9A-Za-z.-]+$')][string]$Version = "dev",
    [switch]$UpdateLock
)
$ErrorActionPreference = "Stop"
$Root = $PSScriptRoot
$Build = Join-Path $Root "build"
$Stage = Join-Path $Build "stage"
$App = Join-Path $Stage "Career-Manager"
$Dist = Join-Path $Root "dist"
$Lock = Join-Path $Root "requirements.lock"
$Zip = Join-Path $Dist "Career-Manager-$Version-win64.zip"

function Assert-Success($Step) {
    if ($LASTEXITCODE -ne 0) { throw "$Step failed (exit code $LASTEXITCODE)" }
}

# uv stays inside build/, nothing is installed on the machine
$Uv = Join-Path $Build "tools\Scripts\uv.exe"
if (-not (Test-Path $Uv)) {
    python -m venv (Join-Path $Build "tools"); Assert-Success "venv"
    & (Join-Path $Build "tools\Scripts\python.exe") -m pip install -q uv; Assert-Success "uv install"
}

$PythonDir = Join-Path $Build "python"
& $Uv python install 3.12 --no-bin --no-registry --install-dir $PythonDir; Assert-Success "Python download"
$Python = Get-ChildItem $PythonDir -Directory -Filter "cpython-3.12.*-windows-x86_64-none" |
    Sort-Object { [version]($_.Name.Split('-')[1]) } | Select-Object -Last 1
if (-not $Python) { throw "Python 3.12 not found in $PythonDir" }

if ($UpdateLock -or -not (Test-Path $Lock)) {
    Push-Location $Root
    try {
        & $Uv pip compile requirements.txt -o requirements.lock -q --python (Join-Path $Python.FullName "python.exe") --generate-hashes --upgrade
        Assert-Success "Lock"
    } finally { Pop-Location }
}

if (Test-Path $Stage) { Remove-Item $Stage -Recurse -Force }
New-Item -ItemType Directory -Force $App, $Dist | Out-Null

# Runtime
$Runtime = Join-Path $App "runtime"
Copy-Item $Python.FullName $Runtime -Recurse
& $Uv pip install --python (Join-Path $Runtime "python.exe") --break-system-packages --link-mode copy --require-hashes -r $Lock
Assert-Success "Library install"

# Developer files not needed at runtime: their long paths can break extraction (260 character limit)
foreach ($Dir in "streamlit/.agents", "pyarrow/tests", "pyarrow/include") {
    $Extra = Join-Path $Runtime "Lib/site-packages/$Dir"
    if (Test-Path -LiteralPath $Extra) { Remove-Item -LiteralPath $Extra -Recurse -Force }
}

# Source code
foreach ($File in "app.py", "config.yml", "start.bat", "requirements.txt", "requirements.lock", "readme.md", "to_do.md", "LICENSE") {
    Copy-Item (Join-Path $Root $File) $App
}
foreach ($Dir in "tabs", "scripts") {
    Copy-Item (Join-Path $Root $Dir) $App -Recurse
}
New-Item -ItemType Directory -Force (Join-Path $App ".streamlit") | Out-Null
Copy-Item (Join-Path $Root ".streamlit\config.toml") (Join-Path $App ".streamlit")

# Explicit list: personal saves and profile pictures are never shipped
New-Item -ItemType Directory -Force (Join-Path $App "data\images") | Out-Null
foreach ($File in "aircraft.csv", "airports.csv", "runways.csv", "sources.md") {
    Copy-Item (Join-Path $Root "data\$File") (Join-Path $App "data")
}
foreach ($Dir in "aircrafts", "placeholders") {
    Copy-Item (Join-Path $Root "data\images\$Dir") (Join-Path $App "data\images") -Recurse
}
Get-ChildItem $App -Recurse -Directory -Filter "__pycache__" | Remove-Item -Recurse -Force

if (Test-Path $Zip) { Remove-Item $Zip }
& "$env:SystemRoot\System32\tar.exe" -a -c -f $Zip -C $Stage "Career-Manager"; Assert-Success "Zip"
$Size = [math]::Round((Get-Item $Zip).Length / 1MB)
Write-Host "Created $Zip ($Size MB)"
