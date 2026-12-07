# ProjectX - launcher PowerShell
# Jalankan: powershell -ExecutionPolicy Bypass -File .\jalankan_projectx.ps1

$ErrorActionPreference = "Stop"
$scriptPath = Join-Path $PSScriptRoot "projectx.py"

if (-not (Test-Path -LiteralPath $scriptPath)) {
    Write-Host "projectx.py tidak ditemukan di folder ini." -ForegroundColor Red
    exit 1
}

function Find-Python {
    $candidates = @()
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($python) { $candidates += @{ Exe = $python.Source; PyLauncher = $false } }
    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) { $candidates += @{ Exe = $py.Source; PyLauncher = $true } }

    foreach ($candidate in $candidates) {
        # Alias Microsoft Store bukan Python sungguhan.
        if ($candidate.Exe -like "*\WindowsApps\python.exe") { continue }
        try {
            if ($candidate.PyLauncher) {
                $version = & $candidate.Exe -3 --version 2>$null
            } else {
                $version = & $candidate.Exe --version 2>$null
            }
            if ($LASTEXITCODE -eq 0 -and $version -match "Python 3\.(\d+)") {
                if ([int]$matches[1] -ge 10) {
                    return $candidate
                }
            }
        } catch {
            continue
        }
    }
    return $null
}

$python = Find-Python
if (-not $python) {
    Write-Host ""
    Write-Host "Python 3 tidak ditemukan." -ForegroundColor Red
    Write-Host "Instal dengan salah satu cara berikut:" -ForegroundColor Yellow
    Write-Host "  1. winget install -e --id Python.Python.3.13"
    Write-Host "  2. Unduh dari https://www.python.org/downloads/windows/"
    Write-Host ""
    Write-Host "Jika 'python' membuka Microsoft Store, matikan App Execution Alias:"
    Write-Host "  Settings > Apps > Advanced app settings > App execution aliases"
    Write-Host "  Matikan 'python.exe' dan 'python3.exe', lalu buka PowerShell baru."
    Write-Host ""
    Read-Host "Tekan Enter untuk keluar"
    exit 1
}

$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)

if (-not $isAdmin) {
    Write-Host "ProjectX membutuhkan Administrator. Membuka UAC..." -ForegroundColor Yellow
    if ($python.PyLauncher) {
        $argumentLine = "-3 `"$scriptPath`""
    } else {
        $argumentLine = "`"$scriptPath`""
    }
    try {
        Start-Process -FilePath $python.Exe -ArgumentList $argumentLine -Verb RunAs
    } catch {
        Write-Host "UAC dibatalkan atau gagal: $($_.Exception.Message)" -ForegroundColor Red
        Write-Host "Buka PowerShell sebagai Administrator, lalu jalankan projectx.py secara manual."
        exit 1
    }
    exit 0
}

Write-Host "Menjalankan ProjectX..." -ForegroundColor Cyan
if ($python.PyLauncher) {
    & $python.Exe -3 $scriptPath
} else {
    & $python.Exe $scriptPath
}
exit $LASTEXITCODE
