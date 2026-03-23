param(
    [string]$PythonVersion = "3.12"
)

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
$venvPath = Join-Path $projectRoot ".venv"
$pythonExe = $null

function Invoke-NativeCommand {
    param(
        [scriptblock]$Command,
        [string]$ErrorMessage
    )

    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw $ErrorMessage
    }
}

Write-Host "Using Python $PythonVersion for KitchenBot setup..."

if (Get-Command py -ErrorAction SilentlyContinue) {
    $available = py -0p 2>$null
    if ($available -match "3\.12") {
        $pythonExe = "py -3.12"
    }
}

if (-not $pythonExe) {
    $directPython = Join-Path $env:LocalAppData "Programs\Python\Python312\python.exe"
    if (Test-Path $directPython) {
        $pythonExe = $directPython
    }
}

if (-not $pythonExe) {
    throw "Python 3.12 is not available. Install it from python.org, then rerun scripts/setup.ps1."
}

Write-Host "Creating virtual environment at $venvPath"
if ($pythonExe -is [string] -and $pythonExe.StartsWith("py ")) {
    Invoke-NativeCommand -Command {
        Invoke-Expression "$pythonExe -m venv --clear --without-pip `"$venvPath`""
    } -ErrorMessage "Failed to create the virtual environment."
}
else {
    Invoke-NativeCommand -Command {
        & $pythonExe -m venv --clear --without-pip $venvPath
    } -ErrorMessage "Failed to create the virtual environment."
}

$venvPython = Join-Path $venvPath "Scripts\python.exe"

Write-Host "Installing project requirements into the virtual environment"
if ($pythonExe -is [string] -and $pythonExe.StartsWith("py ")) {
    Invoke-NativeCommand -Command {
        Invoke-Expression "$pythonExe -m pip --python `"$venvPython`" install -r `"$($projectRoot)\requirements.txt`""
    } -ErrorMessage "Failed to install project requirements."
}
else {
    Invoke-NativeCommand -Command {
        & $pythonExe -m pip --python $venvPython install -r (Join-Path $projectRoot "requirements.txt")
    } -ErrorMessage "Failed to install project requirements."
}

Write-Host ""
Write-Host "Setup complete."
Write-Host "Activate with: .\.venv\Scripts\Activate.ps1"
Write-Host "Run with: python main.py"
