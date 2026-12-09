# ProjectX - membuat paket ZIP mandiri untuk dibagikan.
# Jalankan: powershell -ExecutionPolicy Bypass -File .\build_package.ps1

[CmdletBinding()]
param(
    [string]$OutputDir = ''
)

$ErrorActionPreference = 'Stop'

$root = $PSScriptRoot
if (-not $root) {
    $root = (Get-Location).Path
}
if (-not $OutputDir) {
    $OutputDir = Join-Path $root 'dist'
}

$output = Join-Path $OutputDir 'ProjectX.zip'
$items = @(
    'projectx.py',
    'projectx',
    'assets',
    'pasang_projectx.ps1',
    'jalankan_projectx.ps1',
    'README.md',
    'THIRD-PARTY-NOTICES.md',
    'requirements.txt'
)

foreach ($item in $items) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $item))) {
        throw "Item paket tidak ditemukan: $item"
    }
}

Get-ChildItem -LiteralPath (Join-Path $root 'projectx') -Directory -Filter '__pycache__' -Recurse -ErrorAction SilentlyContinue |
    Remove-Item -Recurse -Force

New-Item -ItemType Directory -Force -Path $OutputDir | Out-Null
if (Test-Path -LiteralPath $output) {
    Remove-Item -LiteralPath $output -Force
}

Push-Location $root
try {
    Compress-Archive -Path $items -DestinationPath $output -CompressionLevel Optimal
} finally {
    Pop-Location
}

$file = Get-Item -LiteralPath $output
$hash = (Get-FileHash -LiteralPath $output -Algorithm SHA256).Hash.ToLowerInvariant()
$sizeMb = [math]::Round($file.Length / 1MB, 2)

# Buat installer mandiri: ZIP ditanam sebagai base64 di dalam satu file .ps1.
$installerPath = Join-Path $root 'pasang_projectx.ps1'
$installerSource = [IO.File]::ReadAllText($installerPath, [Text.Encoding]::UTF8)
$marker = "`$EmbeddedZipBase64 = ''"
if (-not $installerSource.Contains($marker)) {
    throw "Penanda paket tertanam tidak ditemukan di pasang_projectx.ps1."
}
$base64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes($output))
$combinedSource = $installerSource.Replace($marker, "`$EmbeddedZipBase64 = '$base64'")

$combinedPath = Join-Path $OutputDir 'ProjectX-Setup.ps1'
# Tanpa BOM: `irm ... | iex` di PowerShell 5.1 membaca respons sebagai Latin-1.
# BOM UTF-8 akan berubah menjadi karakter sampah sebelum [CmdletBinding()].
[IO.File]::WriteAllText($combinedPath, $combinedSource, (New-Object System.Text.UTF8Encoding($false)))
$combined = Get-Item -LiteralPath $combinedPath
$combinedHash = (Get-FileHash -LiteralPath $combinedPath -Algorithm SHA256).Hash.ToLowerInvariant()
$combinedKb = [math]::Round($combined.Length / 1KB, 1)

Write-Host ""
Write-Host "Paket dibuat:" -ForegroundColor Green
Write-Host "  $($file.FullName)"
Write-Host "  Ukuran : $sizeMb MB"
Write-Host "  SHA256 : $hash"
Write-Host ""
Write-Host "Installer satu file:" -ForegroundColor Green
Write-Host "  $($combined.FullName)"
Write-Host "  Ukuran : $combinedKb KB"
Write-Host "  SHA256 : $combinedHash"
Write-Host ""
Write-Host "Unggah ProjectX-Setup.ps1 saja, lalu bagikan:"
Write-Host "  irm <URL ProjectX-Setup.ps1> | iex"
Write-Host ""
Write-Host "Atau unggah ProjectX.zip + pasang_projectx.ps1 secara terpisah."
