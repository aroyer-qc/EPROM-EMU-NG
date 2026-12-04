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

$Language = if ([System.Globalization.CultureInfo]::CurrentUICulture.TwoLetterISOLanguageName -eq "fr") { "fr" } else { "en" }
$Messages = @{
    fr = @{
        NoPython      = "Python est introuvable dans le PATH."
        CreateVenv    = "Creation de l'environnement virtuel {0}..."
        VenvFailed    = "Creation de l'environnement virtuel echouee."
        Installing    = "Installation des dependances Python..."
        InstallFailed = "Installation des dependances echouee."
        MissingImage  = "Image manquante: {0}"
        Icon          = "Generation de l'icone {0}..."
        IconFailed    = "Generation de l'icone echouee."
        Building      = "Construction de l'executable avec PyInstaller..."
        BuildFailed   = "Build PyInstaller echoue."
        Done          = "Build termine: {0}"
    }
    en = @{
        NoPython      = "Python was not found in PATH."
        CreateVenv    = "Creating virtual environment {0}..."
        VenvFailed    = "Failed to create the virtual environment."
        Installing    = "Installing Python dependencies..."
        InstallFailed = "Failed to install Python dependencies."
        MissingImage  = "Missing image: {0}"
        Icon          = "Generating icon {0}..."
        IconFailed    = "Icon generation failed."
        Building      = "Building the executable with PyInstaller..."
        BuildFailed   = "PyInstaller build failed."
        Done          = "Build complete: {0}"
    }
}

function Msg([string]$Key, [object[]]$Values = @()) {
    $Text = $Messages[$Language][$Key]
    if ($Values.Count -gt 0) { return $Text -f $Values } else { return $Text }
}

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    throw (Msg "NoPython")
}

if (-not (Test-Path $VenvPython)) {
    Write-Host (Msg "CreateVenv" $VenvDir) -ForegroundColor Cyan
    python -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { throw (Msg "VenvFailed") }
}

if (-not $SkipInstall) {
    Write-Host (Msg "Installing") -ForegroundColor Cyan
    & $VenvPython -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw (Msg "InstallFailed") }
}

foreach ($Image in $Images) {
    if (-not (Test-Path $Image)) { throw (Msg "MissingImage" $Image) }
}

Write-Host (Msg "Icon" $IconPath) -ForegroundColor Cyan
New-Item -ItemType Directory -Force -Path $IconDir | Out-Null
& $VenvPython -c "import sys; from PIL import Image; Image.open(sys.argv[1]).convert('RGBA').save(sys.argv[2], sizes=[(16,16),(32,32),(48,48),(64,64),(256,256)])" "eprom.png" $IconPath
if ($LASTEXITCODE -ne 0) { throw (Msg "IconFailed") }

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

Write-Host (Msg "Building") -ForegroundColor Cyan
& $VenvPython @PyInstallerArgs
if ($LASTEXITCODE -ne 0) { throw (Msg "BuildFailed") }

$Exe = Join-Path $PSScriptRoot "dist\$AppName.exe"
Write-Host (Msg "Done" $Exe) -ForegroundColor Green
