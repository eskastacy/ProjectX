# ProjectX - pemasang dan peluncur portabel.
#
# Mode lokal:
#   powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1
#
# Mode satu baris (setelah di-host):
#   irm https://<host>/pasang_projectx.ps1 | iex
#
# Setelah ProjectX.zip diunggah, ganti $PackageUrl di bawah dengan URL ZIP
# (release asset atau arsip GitHub). Pengguna tidak perlu mengunduh bahan .reg.

[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA 'ProjectX'),
    [string]$PackageUrl = 'https://github.com/GANTI-USER/GANTI-REPO/archive/refs/heads/main.zip',
    [switch]$NoLaunch
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$PythonVersion = '3.13.1'
$PythonUrl = "https://www.python.org/ftp/python/$PythonVersion/python-$PythonVersion-embed-amd64.zip"
$PythonSha256 = '7b7923ff0183a8b8fca90f6047184b419b108cb437f75fc1c002f9d2f8bcec16'
$script:InstalledMode = $false

# build_package.ps1 mengganti baris berikut dengan paket ZIP yang tertanam.
# Jika diisi, installer tidak perlu mengunduh ProjectX.zip dari internet.
$EmbeddedZipBase64 = ''

function Write-Step {
    param([string]$Text)
    Write-Host "[ProjectX] $Text" -ForegroundColor Cyan
}

function Write-Notice {
    param([string]$Text)
    Write-Host "[ProjectX] $Text" -ForegroundColor Yellow
}

function Test-PythonExe {
    param([string]$Exe)

    if (-not $Exe -or -not (Test-Path -LiteralPath $Exe)) {
        return $false
    }
    try {
        $version = (& $Exe -c "import sys; print('%d.%d' % sys.version_info[:2])" 2>$null |
            Select-Object -Last 1)
        if ($LASTEXITCODE -ne 0 -or "$version".Trim() -notmatch '^3\.(\d+)$') {
            return $false
        }
        if ([int]$Matches[1] -lt 10) {
            return $false
        }
        $bits = (& $Exe -c "import struct; print(struct.calcsize('P') * 8)" 2>$null |
            Select-Object -Last 1)
        return ("$bits".Trim() -eq '64')
    } catch {
        return $false
    }
}

function Find-Python {
    $local = Join-Path $InstallDir 'runtime\python.exe'
    if (Test-PythonExe $local) {
        return $local
    }

    $candidates = @()
    $python = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($python -and $python.Source -notlike '*\WindowsApps\*') {
        $candidates += $python.Source
    }

    $py = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($py) {
        try {
            $real = & $py.Source -3 -c "import sys; print(sys.executable)" 2>$null
            if ($LASTEXITCODE -eq 0 -and $real) {
                $candidates += "$real".Trim()
            }
        } catch {
            $null = $_
        }
    }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-PythonExe $candidate) {
            return $candidate
        }
    }
    return $null
}

function Install-PortablePython {
    $runtime = Join-Path $InstallDir 'runtime'
    $exe = Join-Path $runtime 'python.exe'
    if (Test-PythonExe $exe) {
        return $exe
    }

    Write-Step "Python $PythonVersion 64-bit belum ada. Mengunduh runtime portabel..."
    New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null

    $zip = Join-Path $env:TEMP "ProjectX-python-$PythonVersion.zip"
    if (-not (Test-Path -LiteralPath $zip)) {
        Invoke-WebRequest -Uri $PythonUrl -OutFile $zip -UseBasicParsing
    }

    $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($hash -ne $PythonSha256) {
        Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
        throw "Unduhan Python tidak valid. Hash SHA256 tidak cocok; coba jalankan lagi."
    }

    if (Test-Path -LiteralPath $runtime) {
        Remove-Item -LiteralPath $runtime -Recurse -Force
    }
    Expand-Archive -LiteralPath $zip -DestinationPath $runtime -Force
    if (-not (Test-PythonExe $exe)) {
        throw "Runtime Python portabel gagal disiapkan."
    }
    return $exe
}

function Expand-AppPackage {
    param([string]$ZipPath)

    $appDir = Join-Path $InstallDir 'app'
    $stage = Join-Path $env:TEMP "ProjectX-extract-$PID"
    if (Test-Path -LiteralPath $stage) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
    Expand-Archive -LiteralPath $ZipPath -DestinationPath $stage -Force

    $entry = Get-ChildItem -LiteralPath $stage -Recurse -Filter 'projectx.py' -File |
        Select-Object -First 1
    if (-not $entry) {
        throw "projectx.py tidak ditemukan di dalam paket."
    }

    if (Test-Path -LiteralPath $appDir) {
        Remove-Item -LiteralPath $appDir -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $appDir | Out-Null
    Copy-Item -Path (Join-Path $entry.Directory.FullName '*') -Destination $appDir -Recurse -Force
    Remove-Item -LiteralPath $stage -Recurse -Force
    Write-Step "ProjectX dipasang di $appDir."
    $script:InstalledMode = $true
    return $appDir
}

function Install-App {
    $localProject = $null
    if ($PSScriptRoot) {
        $localEntry = Join-Path $PSScriptRoot 'projectx.py'
        if (Test-Path -LiteralPath $localEntry) {
            $localProject = $PSScriptRoot
        }
    }
    if ($localProject) {
        Write-Step "Memakai ProjectX dari folder ini."
        $script:InstalledMode = $false
        return $localProject
    }

    if ($EmbeddedZipBase64) {
        Write-Step "Memakai paket ProjectX yang tertanam di script ini."
        $zip = Join-Path $env:TEMP "ProjectX-embedded-$PID.zip"
        [IO.File]::WriteAllBytes($zip, [Convert]::FromBase64String($EmbeddedZipBase64))
        try {
            return Expand-AppPackage $zip
        } finally {
            Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
        }
    }

    if (-not $PackageUrl -or $PackageUrl -match 'GANTI-USER|GANTI-REPO') {
        throw "URL paket belum diatur. Unggah ProjectX.zip, lalu isi `$PackageUrl di bagian atas pasang_projectx.ps1."
    }

    $zip = Join-Path $env:TEMP 'ProjectX-latest.zip'
    Write-Step "Mengunduh paket ProjectX..."
    Invoke-WebRequest -Uri $PackageUrl -OutFile $zip -UseBasicParsing
    return Expand-AppPackage $zip
}

$python = Find-Python
if (-not $python) {
    $python = Install-PortablePython
}

$appDir = Install-App
$script = Join-Path $appDir 'projectx.py'
if (-not (Test-Path -LiteralPath $script)) {
    throw "projectx.py tidak ditemukan di $appDir."
}

if ($script:InstalledMode) {
    $env:PROJECTX_DATA_DIR = Join-Path $InstallDir 'data'
}

if ($NoLaunch) {
    Write-Step "Siap. Python: $python"
    Write-Step "Aplikasi: $script"
    $global:LASTEXITCODE = 0
    # Saat dijalankan lewat `irm ... | iex`, `exit` akan menutup jendela
    # PowerShell pengguna. Untuk mode file, exit tetap dipakai agar kode
    # keluar proses benar.
    if (-not $PSCommandPath) {
        return
    }
    exit 0
}

Write-Step "Menjalankan ProjectX..."
$lokasiAwal = Get-Location
Set-Location -LiteralPath $appDir
try {
    & $python $script
    $code = $LASTEXITCODE
} finally {
    Set-Location -LiteralPath $lokasiAwal
}
if ($code -ne 0) {
    Write-Notice "ProjectX berhenti dengan kode $code."
}
$global:LASTEXITCODE = $code
if (-not $PSCommandPath) {
    return
}
exit $code
