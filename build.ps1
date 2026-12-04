param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

$AppName = "EPROM_EMU_NG_GUI"
$MainScript = "EPROM_EMU_NG_2.0rc10_GUI1.py"
$Images = @("digini.png", "eprom.png", "MGH.png")
$VenvDir = Join-Path $PSScriptRoot ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$IconDir = Join-Path $PSScriptRoot ".build"
$IconPath = Join-Path $IconDir "eprom.ico"

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw "Python est introuvable dans le PATH."
}

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creation de l'environnement virtuel $VenvDir..." -ForegroundColor Cyan
    python -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw "Creation de l'environnement virtuel echouee." }
}

if (-not $SkipInstall) {
    Write-Host "Installation des dependances Python..." -ForegroundColor Cyan
    & $VenvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw "Installation des dependances echouee." }
}

foreach ($Image in $Images) {
    if (-not (Test-Path $Image)) { throw "Image manquante: $Image" }
}

Write-Host "Generation de l'icone $IconPath..." -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $IconDir | Out-Null
& $VenvPython -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGBA').save(sys.argv[2], sizes=[(16,16),(32,32),(48,48),(64,64),(256,256)])" "eprom.png" $IconPath
if ($LASTEXITCODE -ne 0) { throw "Generation de l'icone echouee." }

$PyInstallerArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--name", $AppName,
    "--icon", $IconPath
)
foreach ($Image in $Images) {
    $PyInstallerArgs += @("--add-data", "$Image;.")
}
$PyInstallerArgs += $MainScript

Write-Host "Construction de l'executable avec PyInstaller..." -ForegroundColor Cyan
& $VenvPython @PyInstallerArgs
if ($LASTEXITCODE -ne 0) { throw "Build PyInstaller echoue." }

$Exe = Join-Path $PSScriptRoot "dist\$AppName.exe"
Write-Host "Build termine: $Exe" -ForegroundColor Green
