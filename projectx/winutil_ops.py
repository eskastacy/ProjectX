# ProjectX - operasi PowerShell untuk fitur yang tidak bisa ditangani registry saja.
# Semua skrip di sini ditulis ulang untuk konsol ProjectX; tidak memakai WPF,
# runspace, atau helper GUI dari proyek lain.

from __future__ import annotations

import json
from pathlib import Path

PS_HEADER = "$ErrorActionPreference = 'Continue'\n"


def _quote(text: str) -> str:
    return "'" + str(text).replace("'", "''") + "'"


def oosu_script() -> str:
    return (
        PS_HEADER
        + "$dest = Join-Path $env:TEMP 'OOSU10.exe'\n"
        + "Write-Host 'Mengunduh O&O ShutUp10++...'\n"
        + "Invoke-WebRequest -Uri 'https://dl5.oo-software.com/files/ooshutup10/OOSU10.exe' "
        + "-OutFile $dest -UseBasicParsing\n"
        + "Start-Process -FilePath $dest -Wait\n"
    )


def dns_script(provider: str | None, data: dict) -> str:
    lines = [PS_HEADER.rstrip(), "$ProgressPreference = 'SilentlyContinue'"]
    lines.append(
        "$adapters = @(Get-NetAdapter -Physical -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Status -eq 'Up' })"
    )
    lines.append(
        "if (-not $adapters) { $adapters = @(Get-NetAdapter -ErrorAction SilentlyContinue | "
        "Where-Object { $_.Status -eq 'Up' }) }"
    )
    if not provider:
        lines.append("foreach ($a in $adapters) {")
        lines.append(
            "  Set-DnsClientServerAddress -InterfaceIndex $a.ifIndex -ResetServerAddresses "
            "-ErrorAction SilentlyContinue"
        )
        lines.append("}")
    else:
        entry = data.get(provider, {})
        ipv4 = [str(entry.get("Primary") or ""), str(entry.get("Secondary") or "")]
        ipv6 = [str(entry.get("Primary6") or ""), str(entry.get("Secondary6") or "")]
        ipv4 = [ip for ip in ipv4 if ip]
        ipv6 = [ip for ip in ipv6 if ip]
        lines.append(f"$v4 = @({', '.join(_quote(ip) for ip in ipv4)})")
        lines.append(f"$v6 = @({', '.join(_quote(ip) for ip in ipv6)})")
        lines.append("foreach ($a in $adapters) {")
        if ipv4:
            lines.append(
                "  Set-DnsClientServerAddress -InterfaceIndex $a.ifIndex "
                "-ServerAddresses $v4 -ErrorAction Stop"
            )
        if ipv6:
            lines.append(
                "  try { Set-DnsClientServerAddress -InterfaceIndex $a.ifIndex "
                "-ServerAddresses $v6 -ErrorAction Stop } catch { }"
            )
        lines.append("}")
        doh = str(entry.get("DohTemplate") or "")
        ips = ipv4 + ipv6
        if doh and ips:
            lines.append("if (Get-Command Add-DnsClientDohServerAddress -ErrorAction SilentlyContinue) {")
            for ip in ips:
                lines.append(f"  $ip = {_quote(ip)}")
                lines.append("  try {")
                lines.append(
                    "    if (Get-DnsClientDohServerAddress -ServerAddress $ip "
                    "-ErrorAction SilentlyContinue) {"
                )
                lines.append(
                    f"      Set-DnsClientDohServerAddress -ServerAddress $ip "
                    f"-DohTemplate {_quote(doh)} -AllowFallbackToUdp $false "
                    "-AutoUpgrade $true -ErrorAction Stop"
                )
                lines.append("    } else {")
                lines.append(
                    f"      Add-DnsClientDohServerAddress -ServerAddress $ip "
                    f"-DohTemplate {_quote(doh)} -AllowFallbackToUdp $false "
                    "-AutoUpgrade $true -ErrorAction Stop"
                )
                lines.append("    }")
                lines.append("  } catch { }")
            lines.append("}")
    lines.append("Clear-DnsClientCache -ErrorAction SilentlyContinue")
    lines.append("Write-Host 'Pengaturan DNS selesai.'")
    return "\n".join(lines) + "\n"


def ultimate_performance_add() -> str:
    return (
        PS_HEADER
        + "$guid = 'e9a42b02-d5df-448d-aa00-03f14749eb61'\n"
        + "$out = powercfg.exe -duplicatescheme $guid 2>&1 | Out-String\n"
        + "$match = [regex]::Match($out, '[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}')\n"
        + "if (-not $match.Success) { throw 'Gagal membuat power plan Ultimate Performance.' }\n"
        + "powercfg.exe -setactive $match.Value\n"
        + "Write-Host \"Power plan Ultimate Performance aktif: $($match.Value)\"\n"
    )


def ultimate_performance_remove() -> str:
    return (
        PS_HEADER
        + "$lines = powercfg.exe /list 2>&1 | Out-String -Width 4096\n"
        + "$pattern = '([0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}).*?(Ultimate Performance|Kinerja Ultimate)'\n"
        + "$matches = [regex]::Matches($lines, $pattern, 'IgnoreCase')\n"
        + "if (-not $matches.Count) { Write-Host 'Power plan Ultimate Performance tidak ditemukan.'; exit 0 }\n"
        + "foreach ($m in $matches) { powercfg.exe -delete $m.Groups[1].Value 2>$null }\n"
        + "Write-Host 'Power plan Ultimate Performance dihapus.'\n"
    )


def feature_install(features: list[str]) -> str:
    names = ", ".join(_quote(item) for item in features)
    return (
        "$ErrorActionPreference = 'Stop'\n"
        f"$features = @({names})\n"
        "$reboot = $false\n"
        "foreach ($f in $features) {\n"
        "  $state = Get-WindowsOptionalFeature -Online -FeatureName $f -ErrorAction SilentlyContinue\n"
        "  if (-not $state) { Write-Warning \"Fitur tidak ditemukan: $f\"; continue }\n"
        "  if ($state.State -eq 'Enabled') { Write-Host \"Sudah aktif: $f\"; continue }\n"
        "  Write-Host \"Mengaktifkan $f...\"\n"
        "  $result = Enable-WindowsOptionalFeature -Online -FeatureName $f -All -NoRestart -ErrorAction Stop\n"
        "  if ($result.RestartNeeded) { $reboot = $true }\n"
        "}\n"
        "if ($reboot) { Write-Host 'Sebagian fitur memerlukan restart Windows.' }\n"
    )


def appx_remove(package: str) -> str:
    return (
        PS_HEADER
        + f"$name = {_quote(package)}\n"
        + "$found = $false\n"
        + "$pkg = @(Get-AppxPackage -AllUsers -Name $name -ErrorAction SilentlyContinue)\n"
        + "if ($pkg.Count -gt 0) {\n"
        + "  $found = $true\n"
        + "  foreach ($item in $pkg) {\n"
        + "    try { Remove-AppxPackage -Package $item.PackageFullName -AllUsers -ErrorAction Stop }\n"
        + "    catch { Write-Warning \"Gagal menghapus $($item.PackageFullName): $_\" }\n"
        + "  }\n"
        + "}\n"
        + "$prov = @(Get-AppxProvisionedPackage -Online -ErrorAction SilentlyContinue | "
        + "Where-Object { $_.DisplayName -eq $name })\n"
        + "foreach ($item in $prov) {\n"
        + "  $found = $true\n"
        + "  try { Remove-AppxProvisionedPackage -Online -PackageName $item.PackageName "
        + "-ErrorAction Stop | Out-Null }\n"
        + "  catch { Write-Warning \"Gagal menghapus paket provisioned: $_\" }\n"
        + "}\n"
        + "if (-not $found) { Write-Host 'Paket tidak ditemukan; tidak ada yang dihapus.' }\n"
    )


def panel_script(command: str) -> str:
    command = command.strip()
    if command.startswith("Start-Process"):
        return command
    if command.startswith("shell:::"):
        return f"Start-Process explorer.exe -ArgumentList '{command}'"
    if command.lower().endswith(".msc"):
        return f"Start-Process mmc.exe -ArgumentList '{command}'"
    if command.lower().endswith(".cpl"):
        return f"Start-Process control.exe -ArgumentList '{command}'"
    if command.lower() in ("control",):
        return "Start-Process control.exe"
    return f"Start-Process '{command}'"


def updates_security() -> str:
    return (
        PS_HEADER
        + "$wu = 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate'\n"
        + "$au = \"$wu\\AU\"\n"
        + "Remove-ItemProperty -Path $au -Name 'NoAutoUpdate' -ErrorAction SilentlyContinue\n"
        + "Remove-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' -Name 'DODownloadMode' -ErrorAction SilentlyContinue\n"
        + "Remove-ItemProperty -Path $wu -Name 'DisableWindowsUpdateAccess' -ErrorAction SilentlyContinue\n"
        + "if ((Get-ItemProperty -Path $wu -Name 'WUServer' -ErrorAction SilentlyContinue).WUServer -eq 'http://localhost:8080') {\n"
        + "  Remove-ItemProperty -Path $wu -Name 'WUServer' -ErrorAction SilentlyContinue\n"
        + "  Remove-ItemProperty -Path $wu -Name 'WUStatusServer' -ErrorAction SilentlyContinue\n"
        + "  Remove-ItemProperty -Path $au -Name 'UseWUServer' -ErrorAction SilentlyContinue\n"
        + "}\n"
        + "Set-Service -Name BITS -StartupType Manual -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name wuauserv -StartupType Manual -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name UsoSvc -StartupType Automatic -ErrorAction SilentlyContinue\n"
        + "Start-Service -Name UsoSvc -ErrorAction SilentlyContinue\n"
        + "$tasks = @('\\Microsoft\\Windows\\InstallService\\*','\\Microsoft\\Windows\\UpdateOrchestrator\\*','\\Microsoft\\Windows\\UpdateAssistant\\*','\\Microsoft\\Windows\\WaaSMedic\\*','\\Microsoft\\Windows\\WindowsUpdate\\*','\\Microsoft\\WindowsUpdate\\*')\n"
        + "foreach ($task in $tasks) { Get-ScheduledTask -TaskPath $task -ErrorAction SilentlyContinue | Enable-ScheduledTask -ErrorAction SilentlyContinue }\n"
        + "foreach ($path in @('HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Device Metadata','HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DriverSearching',$wu,$au)) {\n"
        + "  if (-not (Test-Path $path)) { New-Item -Path $path -Force | Out-Null }\n"
        + "}\n"
        + "Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Device Metadata' -Name 'PreventDeviceMetadataFromNetwork' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DriverSearching' -Name 'DontPromptForWindowsUpdate' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DriverSearching' -Name 'DontSearchWindowsUpdate' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DriverSearching' -Name 'DriverUpdateWizardWuSearchEnabled' -Type DWord -Value 0 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $wu -Name 'ExcludeWUDriversInQualityUpdate' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $wu -Name 'DeferFeatureUpdates' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $wu -Name 'DeferFeatureUpdatesPeriodInDays' -Type DWord -Value 365 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $wu -Name 'DeferQualityUpdates' -Type DWord -Value 1 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $wu -Name 'DeferQualityUpdatesPeriodInDays' -Type DWord -Value 4 -ErrorAction SilentlyContinue\n"
        + "foreach ($name in @('BranchReadinessLevel','DeferFeatureUpdatesPeriodInDays','DeferQualityUpdatesPeriodInDays')) { Remove-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\WindowsUpdate\\UX\\Settings' -Name $name -ErrorAction SilentlyContinue }\n"
        + "Remove-ItemProperty -Path $au -Name 'NoAutoRebootWithLoggedOnUsers' -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $au -Name 'AUOptions' -Type DWord -Value 3 -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path $au -Name 'AUPowerManagement' -Type DWord -Value 0 -ErrorAction SilentlyContinue\n"
        + "Write-Host 'Pengaturan update rekomendasi diterapkan.'\n"
    )


def updates_default() -> str:
    return (
        PS_HEADER
        + "$paths = @{\n"
        + "  'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU' = @('NoAutoUpdate','AUOptions','NoAutoRebootWithLoggedOnUsers','AUPowerManagement')\n"
        + "  'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate' = @('ExcludeWUDriversInQualityUpdate','DeferFeatureUpdates','DeferFeatureUpdatesPeriodInDays','DeferQualityUpdates','DeferQualityUpdatesPeriodInDays')\n"
        + "  'HKLM:\\SOFTWARE\\Microsoft\\WindowsUpdate\\UX\\Settings' = @('BranchReadinessLevel','DeferFeatureUpdatesPeriodInDays','DeferQualityUpdatesPeriodInDays')\n"
        + "  'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\Device Metadata' = @('PreventDeviceMetadataFromNetwork')\n"
        + "  'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\DriverSearching' = @('DontPromptForWindowsUpdate','DontSearchWindowsUpdate','DriverUpdateWizardWuSearchEnabled')\n"
        + "  'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config' = @('DODownloadMode')\n"
        + "}\n"
        + "foreach ($path in $paths.Keys) { foreach ($name in $paths[$path]) { Remove-ItemProperty -Path $path -Name $name -ErrorAction SilentlyContinue } }\n"
        + "$explorer = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Policies\\Explorer'\n"
        + "if ((Get-ItemProperty -Path $explorer -Name 'SettingsPageVisibility' -ErrorAction SilentlyContinue).SettingsPageVisibility -eq 'hide:windowsupdate') { Remove-ItemProperty -Path $explorer -Name 'SettingsPageVisibility' -ErrorAction SilentlyContinue }\n"
        + "foreach ($svc in @('BITS','wuauserv','UsoSvc','WaaSMedicSvc')) {\n"
        + "  $key = \"HKLM:\\SYSTEM\\CurrentControlSet\\Services\\$svc\"\n"
        + "  try { $acl = Get-Acl -Path $key -ErrorAction Stop; $deny = @($acl.GetAccessRules($true,$false,[System.Security.Principal.SecurityIdentifier]) | Where-Object { $_.AccessControlType -eq 'Deny' -and $_.IdentityReference.Value -eq 'S-1-5-18' }); if ($deny.Count) { foreach ($rule in $deny) { $acl.RemoveAccessRule($rule) | Out-Null }; Set-Acl -Path $key -AclObject $acl -ErrorAction Stop } } catch { }\n"
        + "}\n"
        + "Set-Service -Name BITS -StartupType Manual -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name wuauserv -StartupType Manual -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name UsoSvc -StartupType Automatic -ErrorAction SilentlyContinue\n"
        + "Start-Service -Name UsoSvc -ErrorAction SilentlyContinue\n"
        + "try { Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\WaaSMedicSvc' -Name 'Start' -Type DWord -Value 3 -ErrorAction Stop } catch { }\n"
        + "$tasks = @('\\Microsoft\\Windows\\InstallService\\*','\\Microsoft\\Windows\\UpdateOrchestrator\\*','\\Microsoft\\Windows\\UpdateAssistant\\*','\\Microsoft\\Windows\\WaaSMedic\\*','\\Microsoft\\Windows\\WindowsUpdate\\*','\\Microsoft\\WindowsUpdate\\*')\n"
        + "foreach ($task in $tasks) { Get-ScheduledTask -TaskPath $task -ErrorAction SilentlyContinue | Enable-ScheduledTask -ErrorAction SilentlyContinue }\n"
        + "Write-Host 'Pengaturan update dikembalikan ke default. Restart diperlukan.'\n"
    )


def updates_disable() -> str:
    return (
        PS_HEADER
        + "$au = 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU'\n"
        + "if (-not (Test-Path $au)) { New-Item -Path $au -Force | Out-Null }\n"
        + "Set-ItemProperty -Path $au -Name 'NoAutoUpdate' -Type DWord -Value 1\n"
        + "Set-ItemProperty -Path $au -Name 'AUOptions' -Type DWord -Value 1\n"
        + "$do = 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\DeliveryOptimization\\Config'\n"
        + "if (-not (Test-Path $do)) { New-Item -Path $do -Force | Out-Null }\n"
        + "Set-ItemProperty -Path $do -Name 'DODownloadMode' -Type DWord -Value 0\n"
        + "foreach ($svc in @('BITS','wuauserv','UsoSvc')) { Stop-Service -Name $svc -Force -ErrorAction SilentlyContinue; Set-Service -Name $svc -StartupType Disabled -ErrorAction SilentlyContinue }\n"
        + "Remove-Item -Path 'C:\\Windows\\SoftwareDistribution\\*' -Recurse -Force -ErrorAction SilentlyContinue\n"
        + "$tasks = @('\\Microsoft\\Windows\\InstallService\\*','\\Microsoft\\Windows\\UpdateOrchestrator\\*','\\Microsoft\\Windows\\UpdateAssistant\\*','\\Microsoft\\Windows\\WaaSMedic\\*','\\Microsoft\\Windows\\WindowsUpdate\\*','\\Microsoft\\WindowsUpdate\\*')\n"
        + "foreach ($task in $tasks) { Get-ScheduledTask -TaskPath $task -ErrorAction SilentlyContinue | Disable-ScheduledTask -ErrorAction SilentlyContinue }\n"
        + "Write-Host 'Windows Update dinonaktifkan. Restart diperlukan.'\n"
    )


def updates_reset() -> str:
    # Versi ringkas dari prosedur reset Windows Update: hentikan layanan, bersihkan
    # cache, daftarkan ulang DLL inti, reset kebijakan update, lalu mulai lagi.
    return (
        PS_HEADER
        + "$services = @('BITS','wuauserv','appidsvc','cryptsvc')\n"
        + "foreach ($svc in $services) { Stop-Service -Name $svc -Force -ErrorAction SilentlyContinue }\n"
        + "Remove-Item \"$env:allusersprofile\\Application Data\\Microsoft\\Network\\Downloader\\qmgr*.dat\" -Force -ErrorAction SilentlyContinue\n"
        + "Rename-Item \"$env:systemroot\\SoftwareDistribution\\DataStore\" 'DataStore.bak' -ErrorAction SilentlyContinue\n"
        + "Rename-Item \"$env:systemroot\\SoftwareDistribution\\Download\" 'Download.bak' -ErrorAction SilentlyContinue\n"
        + "Rename-Item \"$env:systemroot\\System32\\Catroot2\" 'catroot2.bak' -ErrorAction SilentlyContinue\n"
        + "Remove-Item \"$env:systemroot\\WindowsUpdate.log\" -Force -ErrorAction SilentlyContinue\n"
        + "$dlls = @('atl.dll','urlmon.dll','mshtml.dll','shdocvw.dll','browseui.dll','jscript.dll','vbscript.dll','scrrun.dll','msxml3.dll','msxml6.dll','actxprxy.dll','softpub.dll','wintrust.dll','dssenh.dll','rsaenh.dll','oleaut32.dll','ole32.dll','shell32.dll','initpki.dll','wuapi.dll','wuaueng.dll','wups.dll','wups2.dll','qmgr.dll','qmgrprxy.dll')\n"
        + "foreach ($dll in $dlls) { Start-Process -NoNewWindow -FilePath 'regsvr32.exe' -ArgumentList '/s', $dll -Wait }\n"
        + "foreach ($name in @('AccountDomainSid','PingID','SusClientId')) { Remove-ItemProperty -Path 'HKLM:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\WindowsUpdate' -Name $name -ErrorAction SilentlyContinue }\n"
        + "foreach ($name in @('ExcludeWUDriversInQualityUpdate','DeferFeatureUpdates','DeferFeatureUpdatesPeriodInDays','DeferQualityUpdates','DeferQualityUpdatesPeriodInDays')) { Remove-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate' -Name $name -ErrorAction SilentlyContinue }\n"
        + "foreach ($name in @('NoAutoUpdate','AUOptions','NoAutoRebootWithLoggedOnUsers','AUPowerManagement')) { Remove-ItemProperty -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\WindowsUpdate\\AU' -Name $name -ErrorAction SilentlyContinue }\n"
        + "netsh.exe winsock reset | Out-Null\n"
        + "netsh.exe winhttp reset proxy | Out-Null\n"
        + "netsh.exe int ip reset | Out-Null\n"
        + "Get-BitsTransfer -ErrorAction SilentlyContinue | Remove-BitsTransfer -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name BITS -StartupType Manual -ErrorAction SilentlyContinue; Start-Service -Name BITS -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name wuauserv -StartupType Manual -ErrorAction SilentlyContinue; Start-Service -Name wuauserv -ErrorAction SilentlyContinue\n"
        + "Set-ItemProperty -Path 'HKLM:\\SYSTEM\\CurrentControlSet\\Services\\AppIDSvc' -Name 'Start' -Type DWord -Value 3 -ErrorAction SilentlyContinue; Start-Service -Name appidsvc -ErrorAction SilentlyContinue\n"
        + "Set-Service -Name cryptsvc -StartupType Manual -ErrorAction SilentlyContinue; Start-Service -Name cryptsvc -ErrorAction SilentlyContinue\n"
        + "try { (New-Object -ComObject Microsoft.Update.AutoUpdate).DetectNow() } catch { }\n"
        + "Start-Process -NoNewWindow -FilePath 'wuauclt.exe' -ArgumentList '/resetauthorization','/detectnow' -ErrorAction SilentlyContinue\n"
        + "Write-Host 'Reset Windows Update selesai. Restart diperlukan.'\n"
    )


def winget_repair() -> str:
    return (
        PS_HEADER
        + "$winget = Get-Command winget.exe -ErrorAction SilentlyContinue\n"
        + "if ($winget) {\n"
        + "  Write-Host 'Merapikan sumber winget...'\n"
        + "  winget.exe source reset --force | Out-Host\n"
        + "  winget.exe source update | Out-Host\n"
        + "  winget.exe upgrade --id Microsoft.AppInstaller --source winget --silent --accept-source-agreements --accept-package-agreements --disable-interactivity | Out-Host\n"
        + "  Write-Host 'Perbaikan winget selesai.'\n"
        + "  exit 0\n"
        + "}\n"
        + "Write-Host 'winget tidak ditemukan; mengunduh App Installer...'\n"
        + "$dest = Join-Path $env:TEMP 'Microsoft.DesktopAppInstaller.msixbundle'\n"
        + "Invoke-WebRequest -Uri 'https://aka.ms/getwinget' -OutFile $dest -UseBasicParsing\n"
        + "Add-AppxPackage -Path $dest\n"
        + "Write-Host 'App Installer dipasang. Buka terminal baru lalu jalankan winget.'\n"
    )


def ntp_pool() -> str:
    return (
        PS_HEADER
        + "Start-Service w32time -ErrorAction SilentlyContinue\n"
        + "w32tm.exe /config /update /manualpeerlist:'pool.ntp.org,0x8' /syncfromflags:MANUAL | Out-Host\n"
        + "Restart-Service w32time -ErrorAction SilentlyContinue\n"
        + "w32tm.exe /resync | Out-Host\n"
        + "Write-Host 'Sinkronisasi waktu diarahkan ke pool.ntp.org.'\n"
    )


def network_reset() -> str:
    return (
        PS_HEADER
        + "netsh.exe winsock reset | Out-Host\n"
        + "netsh.exe int ip reset | Out-Host\n"
        + "ipconfig.exe /flushdns | Out-Host\n"
        + "Write-Host 'Reset jaringan selesai. Restart diperlukan.'\n"
    )


def system_repair() -> str:
    return (
        PS_HEADER
        + "DISM.exe /Online /Cleanup-Image /RestoreHealth | Out-Host\n"
        + "if ($LASTEXITCODE -eq 0) { sfc.exe /scannow | Out-Host }\n"
        + "exit $LASTEXITCODE\n"
    )


def autologon() -> str:
    return (
        PS_HEADER
        + "$dest = Join-Path $env:TEMP 'ProjectX-Autologon.exe'\n"
        + "Write-Host 'Mengunduh Autologon Sysinternals...'\n"
        + "Invoke-WebRequest -Uri 'https://live.sysinternals.com/Autologon.exe' -OutFile $dest -UseBasicParsing\n"
        + "Start-Process -FilePath $dest -ArgumentList '/accepteula' -Wait\n"
    )


def ssh_server() -> str:
    return (
        "$ErrorActionPreference = 'Stop'\n"
        + "$cap = Get-WindowsCapability -Online | Where-Object Name -like 'OpenSSH.Server*' | Select-Object -First 1\n"
        + "if (-not $cap) { throw 'Kapabilitas OpenSSH Server tidak ditemukan di image Windows ini.' }\n"
        + "if ($cap.State -ne 'Installed') { Add-WindowsCapability -Online -Name $cap.Name | Out-Null }\n"
        + "Set-Service -Name sshd -StartupType Automatic\n"
        + "Start-Service -Name sshd\n"
        + "if (-not (Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue)) {\n"
        + "  New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (sshd)' -Enabled True -Direction Inbound -Protocol TCP -Action Allow -LocalPort 22 | Out-Null\n"
        + "}\n"
        + "Write-Host 'OpenSSH Server aktif di port 22.'\n"
    )


PROFILE_START = "# >>> ProjectX profile >>>"
PROFILE_END = "# <<< ProjectX profile <<<"


def ps_profile_install() -> str:
    block = (
        PROFILE_START
        + "\n"
        + "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\n"
        + "$OutputEncoding = [System.Text.Encoding]::UTF8\n"
        + "Set-PSReadLineOption -HistorySearchCursorMovesToEnd -ErrorAction SilentlyContinue\n"
        + "Set-PSReadLineKeyHandler -Key UpArrow -Function HistorySearchBackward -ErrorAction SilentlyContinue\n"
        + "Set-PSReadLineKeyHandler -Key DownArrow -Function HistorySearchForward -ErrorAction SilentlyContinue\n"
        + "function prompt { \"PS $($executionContext.SessionState.Path.CurrentLocation)> \" }\n"
        + PROFILE_END
    )
    return (
        "$ErrorActionPreference = 'Stop'\n"
        + "$path = $PROFILE.CurrentUserAllHosts\n"
        + "$dir = Split-Path -Parent $path\n"
        + "if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Force -Path $dir | Out-Null }\n"
        + "$text = if (Test-Path $path) { Get-Content -Path $path -Raw } else { '' }\n"
        + f"$text = $text -replace '(?s){PROFILE_START}.*?{PROFILE_END}\\r?\\n?', ''\n"
        + f"$block = @'\n{block}\n'@\n"
        + "Set-Content -Path $path -Value ($text.TrimEnd() + \"`r`n`r`n\" + $block + \"`r`n\") -Encoding UTF8\n"
        + "Write-Host \"Profil PowerShell dipasang: $path\"\n"
    )


def ps_profile_uninstall() -> str:
    return (
        "$ErrorActionPreference = 'Stop'\n"
        + "$path = $PROFILE.CurrentUserAllHosts\n"
        + "if (-not (Test-Path $path)) { Write-Host 'Profil PowerShell tidak ada.'; exit 0 }\n"
        + "$text = Get-Content -Path $path -Raw\n"
        + f"$new = $text -replace '(?s){PROFILE_START}.*?{PROFILE_END}\\r?\\n?', ''\n"
        + "Set-Content -Path $path -Value $new.TrimEnd() -Encoding UTF8\n"
        + "Write-Host 'Blok profil ProjectX dihapus.'\n"
    )


def _load_dns(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}
