# ProjectX - katalog aksi, pemindaian bahan, dan perluasan rencana eksekusi.
# Katalog dibangun dari aset JSON yang dihasilkan tools/import_winutil.py,
# lalu diterjemahkan ke aksi yang bisa dicentang di menu.

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config, winutil_ops
from .labels import (
    APP_CATEGORY_ORDER,
    APP_CATEGORY_TITLES,
    CAUTION_IDS,
    DNS_LABELS,
    FEATURE_LABELS,
    HIGH_RISK_IDS,
    TWEAK_CATEGORY_SUBTITLES,
    TWEAK_CATEGORY_TITLES,
    TWEAK_LABELS,
)
from .registry import RegFileInfo, RegistryValue, read_reg_file
from .system import nearest_capacity, total_ram_gb

CAPACITY_RE = re.compile(r"(?<![\d.])(\d{1,3})\s*gb(?![\w])", re.IGNORECASE)

SECTION_TITLES = {
    "presets": "Preset cepat",
    "tweaks_essential": "Tweak penting",
    "tweaks_advanced": "Tweak lanjutan",
    "prefs": "Preferensi",
    "power": "Rencana daya",
    "apps": "Aplikasi",
    "features": "Fitur Windows",
    "fixes": "Perbaikan & update",
    "panels": "Panel Windows",
    "appx": "Aplikasi bawaan",
    "utils": "Utilitas",
    "registry": "Registry custom",
    "ram": "RAM Optimization",
}

REBOOT_FALSE = {
    "WPFTweaksHiber",
    "WPFTweaksDisplay",
    "WPFTweaksRightClickMenu",
    "WPFToggleDarkMode",
    "WPFToggleShowExt",
    "WPFToggleHiddenFiles",
    "WPFToggleMouseAcceleration",
    "WPFToggleNumLock",
    "WPFToggleTaskbarAlignment",
    "WPFToggleStartMenuRecommendations",
}
REBOOT_TRUE = {
    "WPFTweaksSvcHostSplitting",
    "WPFTweaksReservedStorage",
    "WPFTweaksWindowsAI",
    "WPFTweaksDisableIPv6",
    "WPFTweaksDisableExplorerAutoDiscovery",
    "WPFTweaksRevertStartMenu",
    "WPFToggleLongPaths",
    "WPFToggleS3Sleep",
}

SCRIPT_OVERRIDES = {
    # Skrip ini bergantung pada helper GUI atau state WPF; cukup registry +
    # restart Explorer yang ditangani runner.
    "WPFToggleDarkMode": "",
    "WPFTweaksRightClickMenu": "",
    # Versi yang tidak berasumsi paket CoreAI/Get-LocalUser selalu ada.
    "WPFTweaksWindowsAI": r"""$ErrorActionPreference = 'Continue'
$sid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$appx = Get-AppxPackage -Name MicrosoftWindows.Client.CoreAI -ErrorAction SilentlyContinue | Select-Object -First 1
if ($appx) {
    $eol = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Appx\AppxAllUserStore\EndOfLife\$sid\$($appx.PackageFullName)"
    New-Item -Path $eol -Force -ErrorAction SilentlyContinue | Out-Null
    try { Remove-AppxPackage -Package $appx.PackageFullName -AllUsers -ErrorAction Stop }
    catch { Write-Warning "Paket CoreAI tidak dapat dihapus: $_" }
}
Get-AppxPackage -AllUsers -ErrorAction SilentlyContinue | Where-Object { $_.Name -like '*Copilot*' } | ForEach-Object {
    try { Remove-AppxPackage -Package $_.PackageFullName -AllUsers -ErrorAction Stop }
    catch { Write-Warning "Paket Copilot tidak dapat dihapus: $_" }
}
if (Get-Command winget.exe -ErrorAction SilentlyContinue) {
    winget.exe uninstall -e --name "Copilot" --silent --force --accept-source-agreements 2>$null
}
Get-AppxPackage -AllUsers -Name Microsoft.MicrosoftOfficeHub -ErrorAction SilentlyContinue | ForEach-Object {
    try { Remove-AppxPackage -Package $_.PackageFullName -AllUsers -ErrorAction Stop }
    catch { Write-Warning "Microsoft 365 Hub tidak dapat dihapus: $_" }
}
if (Get-Service -Name WSAIFabricSvc -ErrorAction SilentlyContinue) {
    Stop-Service -Name WSAIFabricSvc -Force -ErrorAction SilentlyContinue
    Set-Service -Name WSAIFabricSvc -StartupType Disabled -ErrorAction SilentlyContinue
}
$recall = Get-WindowsOptionalFeature -Online -FeatureName Recall -ErrorAction SilentlyContinue
if ($recall -and $recall.State -eq 'Enabled') {
    $out = powershell.exe -NoProfile -NonInteractive -Command "Disable-WindowsOptionalFeature -FeatureName Recall -Online -NoRestart -ErrorAction Stop" 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host 'Fitur Recall dinonaktifkan.'
    } else {
        Write-Warning ("Recall tidak dapat dinonaktifkan: " + (($out | Out-String).Trim()))
    }
}
Write-Host 'Windows AI dibersihkan. Sebagian perubahan berlaku setelah restart.'
""",
    # Cadangkan nilai lama secara manual: script ini menulis langsung ke key
    # Control yang terlalu besar untuk diekspor per-kunci.
    "WPFTweaksSvcHostSplitting": r"""
$path = 'HKLM:\SYSTEM\CurrentControlSet\Control'
$original = (Get-ItemProperty -Path $path -Name 'SvcHostSplitThresholdInKB' -ErrorAction SilentlyContinue).SvcHostSplitThresholdInKB
if ($null -ne $original) {
    Write-Host "Nilai lama SvcHostSplitThresholdInKB: $original"
} else {
    Write-Host 'Nilai lama SvcHostSplitThresholdInKB: tidak ada'
}
$memory = (Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum / 1KB
Set-ItemProperty -Path $path -Name 'SvcHostSplitThresholdInKB' -Value $memory -Type DWord
Write-Host "SvcHostSplitThresholdInKB diatur ke $([int]$memory)."
""",
}

CLASSIC_CONTEXT_REGISTRY = (
    RegistryValue(
        hive="HKCU",
        path=r"Software\Classes\CLSID\{86ca1aa0-34aa-4e8b-a509-50c905bae2a2}\InprocServer32",
        name="",
        value="",
        vtype="String",
    ),
)

MPO_DESCRIPTIONS = {
    "Enabled": "Gunakan perilaku overlay default Windows.",
    "Disabled (Compatibility)": "Nonaktifkan MPO dengan OverlayTestMode=5 (metode kompatibilitas).",
    "Fully Disabled": "Nonaktifkan MPO sepenuhnya dengan OverlayTestMode=5 dan DisableOverlays=1.",
}

# Kunci yang disentuh skrip update/fix. Dipakai agar backup registry juga
# mencakup perubahan kebijakan Windows Update, bukan hanya tweak langsung.
WINUPDATE_KEYS = [
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\WindowsUpdate\UX\Settings",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\DeliveryOptimization\Config",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Windows\Device Metadata",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Policies\Microsoft\Windows\DriverSearching",
    r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Explorer",
    r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\BITS",
    r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\wuauserv",
    r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\UsoSvc",
    r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\WaaSMedicSvc",
    r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\AppIDSvc",
]

# Tweak berbasis skrip yang menulis registry di luar daftar registry JSON.
SCRIPT_REG_KEYS = {
    "WPFTweaksDisableExplorerAutoDiscovery": [
        r"HKEY_CURRENT_USER\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\Bags",
        r"HKEY_CURRENT_USER\Software\Classes\Local Settings\Software\Microsoft\Windows\Shell\BagMRU",
    ],
    "WPFTweaksRemoveOneDrive": [
        r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\OneSyncSvc",
    ],
}

FEATURE_REGISTRY_KEYS = {
    "WPFFeaturenfs": [r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\ClientForNFS\CurrentVersion\Default"],
    "WPFFeatureRegBackup": [
        r"HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Control\Session Manager\Configuration Manager"
    ],
}


@dataclass
class ServiceChange:
    name: str
    startup: str
    original: str = ""


@dataclass
class Action:
    key: str
    section: str
    label: str
    description: str
    kind: str  # winutil | winget | powershell | regfile | ram_selector | feature | appx | panel | preset
    registry: list[RegistryValue] = field(default_factory=list)
    services: list[ServiceChange] = field(default_factory=list)
    powershell: str = ""
    winget_id: str = ""
    path: Path | None = None
    reg_keys: list[str] = field(default_factory=list)
    restart_explorer: bool = False
    reboot: bool = False
    timeout: int = config.DEFAULT_TIMEOUT
    enabled: bool = True
    category: str = ""
    risk: str = ""  # high | caution | ""
    features: tuple[str, ...] = ()
    appx_package: str = ""
    preset_ids: tuple[str, ...] = ()
    preset_kind: str = ""
    search: str = ""

    def __post_init__(self) -> None:
        if not self.search:
            self.search = " ".join(
                part.lower()
                for part in (
                    self.label,
                    self.description,
                    self.category,
                    self.key,
                    self.winget_id,
                )
                if part
            )


@dataclass
class Section:
    key: str
    title: str
    subtitle: str
    actions: list[Action] = field(default_factory=list)


@dataclass
class Catalog:
    sections: list[Section]
    warnings: list[str]
    ram_capacities: dict[int, list[Path]]
    ram_reset: list[Path]
    ram_folder_ok: bool
    detected_ram_gb: float
    index: dict[str, Action] = field(default_factory=dict)


def _load(name: str) -> dict | list | None:
    path = config.CATALOG_DIR / name
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _split_path(raw: str) -> tuple[str, str]:
    raw = raw.strip()
    if "\\" not in raw:
        raise ValueError(f"Path registry tidak valid: {raw}")
    hive, rest = raw.split("\\", 1)
    hive = hive.upper().replace(":", "")
    return hive, rest


def _value(entry: dict, override=None, remove=None) -> RegistryValue | None:
    try:
        hive, path = _split_path(str(entry.get("path") or ""))
    except ValueError:
        return None
    is_remove = bool(entry.get("remove")) if remove is None else remove
    raw = entry.get("value") if override is None else override
    if raw is None and not is_remove:
        return None
    vtype = str(entry.get("type") or "DWord")
    if isinstance(raw, str) and raw == "<RemoveEntry>":
        is_remove = True
    return RegistryValue(
        hive=hive,
        path=path,
        name=str(entry.get("name") or ""),
        value=None if is_remove else raw,
        vtype=vtype,
        remove=is_remove,
    )


def _clean_script(text: str, item_id: str) -> str:
    text = SCRIPT_OVERRIDES.get(item_id, text) or ""
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            lines.append("")
            continue
        if any(
            token in line
            for token in (
                "Invoke-WinUtilExplorerUpdate",
                "Set-WinUtilClassicContextMenu",
                "Write-WinUtilLog",
                "Step-WinUtilJob",
                "Invoke-WinutilThemeChange",
                "$sync",
            )
        ):
            continue
        line = line.replace("WinUtil", "ProjectX").replace("winutil", "projectx")
        lines.append(line)
    cleaned = "\n".join(lines).strip()
    if all(not line.strip() or line.strip().startswith("#") for line in cleaned.splitlines()):
        return ""
    return cleaned


def _timeout_for(script: str, default: int = config.DEFAULT_TIMEOUT) -> int:
    lowered = script.lower()
    if "dism" in lowered or "cleanmgr" in lowered or "enable-windowsoptionalfeature" in lowered:
        return config.HEAVY_TIMEOUT
    if "winget" in lowered or "invoke-webrequest" in lowered:
        return 1800
    return default


def _reg_keys_for(action: Action) -> list[str]:
    keys = [item.full_key for item in action.registry]
    for service in action.services:
        keys.append(
            "HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Services\\" + service.name
        )
    return keys


def _tweak_action(item: dict, section: str, suffix: str = "", registry=None, label=None, description=None, script=None) -> Action:
    item_id = str(item.get("id") or "")
    mapped = TWEAK_LABELS.get(item_id, (item.get("name") or item_id, ""))
    final_label = label or mapped[0]
    final_desc = description if description is not None else mapped[1]
    if not final_desc:
        final_desc = "Terapkan pengaturan ini."
    risk = "high" if item_id in HIGH_RISK_IDS else ("caution" if item_id in CAUTION_IDS else "")
    final_script = _clean_script(item.get("script") or "", item_id) if script is None else script
    services = [
        ServiceChange(
            name=str(svc.get("name") or ""),
            startup=str(svc.get("startup") or ""),
            original=str(svc.get("original") or ""),
        )
        for svc in item.get("service") or []
        if svc.get("name")
    ]
    reboot = bool(item.get("reboot"))
    if item_id in REBOOT_FALSE:
        reboot = False
    elif item_id in REBOOT_TRUE:
        reboot = True
    action = Action(
        key=f"winutil:{item_id}{suffix}",
        section=section,
        label=final_label,
        description=final_desc,
        kind="winutil",
        registry=list(registry if registry is not None else []),
        services=services,
        powershell=final_script,
        restart_explorer=bool(item.get("restart_explorer")) and not services,
        reboot=reboot,
        timeout=_timeout_for(final_script),
        risk=risk,
    )
    action.reg_keys = _reg_keys_for(action) + list(SCRIPT_REG_KEYS.get(item_id, []))
    return action


def _combo_actions(item: dict, section: str) -> list[Action]:
    item_id = str(item.get("id") or "")
    mapped = TWEAK_LABELS.get(item_id, (item.get("name") or item_id, ""))
    actions: list[Action] = []
    for option in item.get("combo") or []:
        registry: list[RegistryValue] = []
        for entry in item.get("registry") or []:
            values = entry.get("values") or {}
            if option not in values:
                continue
            remove = bool((entry.get("value_remove") or {}).get(option))
            item_value = _value(entry, override=values.get(option), remove=remove)
            if item_value is not None:
                registry.append(item_value)
        slug = re.sub(r"[^a-z0-9]+", "-", option.lower()).strip("-")
        if item_id == "WPFMultiplaneOverlay":
            desc = MPO_DESCRIPTIONS.get(option, f"Pilih opsi {option}.")
            label = f"MPO: {option.lower()}"
        else:
            desc = f"Pilih opsi {option}."
            label = f"{mapped[0]}: {option}"
        action = _tweak_action(
            item,
            section,
            suffix=f":{slug}",
            registry=registry,
            label=label,
            description=desc,
            script="",
        )
        actions.append(action)
    return actions


def _custom_tweaks() -> list[Action]:
    power = Action(
        key="custom:power-throttling",
        section="tweaks_advanced",
        label="Matikan Power Throttling",
        description=(
            "Cegah Windows membatasi performa proses latar belakang. Konsumsi daya "
            "dan suhu dapat meningkat, terutama di laptop. Perlu restart."
        ),
        kind="winutil",
        registry=[
            RegistryValue(
                hive="HKLM",
                path=r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
                name="PowerThrottlingOff",
                value=1,
                vtype="DWord",
            )
        ],
        reboot=True,
        risk="caution",
    )
    power.reg_keys = _reg_keys_for(power)

    bing = Action(
        key="custom:disable-bing-search",
        section="prefs",
        label="Matikan Bing di Start Menu",
        description="Matikan saran pencarian web Bing saat mengetik di Start Menu.",
        kind="winutil",
        registry=[
            RegistryValue(
                hive="HKCU",
                path=r"Software\Microsoft\Windows\CurrentVersion\Search",
                name="BingSearchEnabled",
                value=0,
                vtype="DWord",
            )
        ],
    )
    bing.reg_keys = _reg_keys_for(bing)

    mouse = Action(
        key="custom:disable-mouse-acceleration",
        section="prefs",
        label="Matikan akselerasi mouse",
        description="Gunakan pergerakan pointer linear tanpa percepatan. Cocok untuk game.",
        kind="winutil",
        registry=[
            RegistryValue(hive="HKCU", path=r"Control Panel\Mouse", name="MouseSpeed", value="0", vtype="String"),
            RegistryValue(hive="HKCU", path=r"Control Panel\Mouse", name="MouseThreshold1", value="0", vtype="String"),
            RegistryValue(hive="HKCU", path=r"Control Panel\Mouse", name="MouseThreshold2", value="0", vtype="String"),
        ],
    )
    mouse.reg_keys = _reg_keys_for(mouse)
    return [power, bing, mouse]


def _preset_section(presets: dict | None, warnings: list[str]) -> Section | None:
    if not isinstance(presets, dict):
        return None
    labels = {
        "Minimal": ("Preset Minimal", "Empat tweak inti untuk mengurangi telemetri dan layanan."),
        "Standard": ("Preset Standar", "Dua belas tweak yang dipilih untuk sebagian besar pengguna."),
        "Advanced": ("Preset Lanjutan", "Tujuh belas tweak agresif; baca ringkasan sebelum menjalankan."),
        "AppxDefault": ("Preset AppX default", "Hapus 18 aplikasi bawaan yang paling umum tidak dipakai."),
    }
    actions: list[Action] = []
    for name, ids in presets.items():
        if not isinstance(ids, list) or not ids:
            continue
        label, description = labels.get(name, (f"Preset {name}", f"Terapkan {len(ids)} item preset."))
        kind = "appx" if name == "AppxDefault" else "tweak"
        action = Action(
            key=f"preset:{name.lower()}",
            section="presets",
            label=label,
            description=description + f" Total {len(ids)} item.",
            kind="preset",
            preset_ids=tuple(str(item) for item in ids),
            preset_kind=kind,
            risk="high" if name == "Advanced" else "caution",
            timeout=config.HEAVY_TIMEOUT,
        )
        actions.append(action)
    if not actions:
        warnings.append("File preset tidak berisi preset yang bisa dipakai.")
        return None
    return Section(
        key="presets",
        title="PRESET CEPAT",
        subtitle="centang lalu jalankan bersama pilihan manual",
        actions=actions,
    )


def _tweak_sections(tweaks: list[dict], warnings: list[str]) -> list[Section]:
    groups: dict[str, list[Action]] = {
        "tweaks_essential": [],
        "tweaks_advanced": [],
        "prefs": [],
        "power": [],
    }
    category_map = {
        "Essential Tweaks": "tweaks_essential",
        "z__Advanced Tweaks - CAUTION": "tweaks_advanced",
        "Customize Preferences": "prefs",
        "Performance Plans - NOT FOR LAPTOPS": "power",
    }
    for item in tweaks:
        item_id = str(item.get("id") or "")
        category = str(item.get("category") or "")
        section = category_map.get(category)
        if not section:
            continue
        if item_id not in TWEAK_LABELS:
            warnings.append(f"Label tweak belum tersedia: {item_id}")
        if item_id in ("WPFOOSUbutton", "WPFchangedns"):
            # OOSU dijalankan dari bagian utilitas; DNS punya aksi sendiri.
            continue
        if item_id in ("WPFAddUltPerf", "WPFRemoveUltPerf"):
            add = item_id == "WPFAddUltPerf"
            action = Action(
                key=f"winutil:{item_id}",
                section="power",
                label=TWEAK_LABELS[item_id][0],
                description=TWEAK_LABELS[item_id][1],
                kind="powershell",
                powershell=(
                    winutil_ops.ultimate_performance_add()
                    if add
                    else winutil_ops.ultimate_performance_remove()
                ),
                timeout=300,
                risk="caution",
            )
            groups["power"].append(action)
            continue
        if item.get("combo"):
            actions = _combo_actions(item, section)
            if item_id == "WPFMultiplaneOverlay":
                # MPO adalah preferensi; taruh di bagian tampilan.
                for action in actions:
                    action.section = "prefs"
                groups["prefs"].extend(actions)
            else:
                groups[section].extend(actions)
            continue
        registry = [
            value
            for entry in item.get("registry") or []
            if not entry.get("values")
            for value in [_value(entry)]
            if value is not None
        ]
        if item_id == "WPFTweaksRightClickMenu":
            registry = list(CLASSIC_CONTEXT_REGISTRY)
        action = _tweak_action(item, section, registry=registry)
        if item_id in (
            "WPFTweaksRightClickMenu",
            "WPFTweaksRemoveOneDrive",
            "WPFTweaksRemoveHomeAndGallery",
        ):
            # Skrip/aplikasi ini mengubah isi Explorer; pulihkan/muat ulang
            # taskbar setelah aksi selesai, juga saat skrip gagal di tengah.
            action.restart_explorer = True
        groups[section].append(action)

    groups["tweaks_advanced"].extend(_custom_tweaks()[:1])
    groups["prefs"].extend(_custom_tweaks()[1:])

    sections: list[Section] = []
    titles = {
        "tweaks_essential": "TWEAK PENTING",
        "tweaks_advanced": "TWEAK LANJUTAN",
        "prefs": "PREFERENSI TAMPILAN",
        "power": "RENCANA DAYA",
    }
    subtitles = {
        "tweaks_essential": "aman untuk sebagian besar pengguna",
        "tweaks_advanced": "baca deskripsi sebelum mencentang",
        "prefs": "sesuaikan perilaku Windows",
        "power": "khusus desktop",
    }
    for key in ("tweaks_essential", "tweaks_advanced", "prefs", "power"):
        if groups.get(key):
            sections.append(
                Section(key=key, title=titles[key], subtitle=subtitles[key], actions=groups[key])
            )
    return sections


def _app_section(apps: list[dict], warnings: list[str]) -> Section | None:
    if not apps:
        warnings.append("Katalog aplikasi kosong atau tidak ditemukan.")
        return None
    order = {name: index for index, name in enumerate(APP_CATEGORY_ORDER)}
    actions: list[Action] = []
    for item in sorted(
        apps,
        key=lambda entry: (
            order.get(str(entry.get("category") or ""), 99),
            str(entry.get("name") or "").lower(),
        ),
    ):
        winget = str(item.get("winget") or "").strip()
        if not winget:
            continue
        name = str(item.get("name") or winget)
        category = str(item.get("category") or "Utilities")
        category_title = APP_CATEGORY_TITLES.get(category, category)
        actions.append(
            Action(
                key=f"winget:{winget}",
                section="apps",
                label=name,
                description=f"Instal {name} lewat winget. Kategori: {category_title}.",
                kind="winget",
                winget_id=winget,
                timeout=1800,
                category=category_title,
            )
        )
    if not actions:
        return None
    return Section(
        key="apps",
        title="INSTAL APLIKASI",
        subtitle=f"winget resmi · {len(actions)} aplikasi · butuh internet",
        actions=actions,
    )


def _feature_actions(features: list[dict], warnings: list[str]) -> tuple[list[Section], list[Action]]:
    feature_actions: list[Action] = []
    fix_actions: list[Action] = []
    panel_actions: list[Action] = []
    util_actions: list[Action] = []
    seen: set[str] = set()

    for item in features:
        item_id = str(item.get("id") or "")
        if item_id == "WPFFeatureInstall":
            continue
        if item_id not in FEATURE_LABELS:
            warnings.append(f"Label fitur belum tersedia: {item_id}")
        label, description = FEATURE_LABELS.get(item_id, (str(item.get("name") or item_id), ""))
        category = str(item.get("category") or "")
        feature_names = [str(name) for name in item.get("features") or []]
        script = str(item.get("script") or "").strip()

        if category == "Legacy Windows Panels":
            action = Action(
                key=f"panel:{item_id}",
                section="panels",
                label=label,
                description=description or "Buka panel Windows.",
                kind="panel",
                powershell=winutil_ops.panel_script(script),
                timeout=60,
                category="Panel klasik",
            )
            panel_actions.append(action)
            continue

        if category.startswith("Powershell Profile"):
            if item_id == "WPFWinUtilInstallPSProfile":
                action = Action(
                    key=f"profile:{item_id}",
                    section="utils",
                    label=label,
                    description=description,
                    kind="powershell",
                    powershell=winutil_ops.ps_profile_install(),
                    timeout=120,
                    category="Profil PowerShell",
                    risk="caution",
                )
            else:
                action = Action(
                    key=f"profile:{item_id}",
                    section="utils",
                    label=label,
                    description=description,
                    kind="powershell",
                    powershell=winutil_ops.ps_profile_uninstall(),
                    timeout=120,
                    category="Profil PowerShell",
                    risk="caution",
                )
            util_actions.append(action)
            continue

        if category == "Remote Access" or item_id == "WPFWinUtilSSHServer":
            util_actions.append(
                Action(
                    key=f"feature:{item_id}",
                    section="utils",
                    label=label,
                    description=description,
                    kind="powershell",
                    powershell=winutil_ops.ssh_server(),
                    timeout=1200,
                    category="Remote access",
                    reboot=False,
                )
            )
            continue

        if category == "Fixes" or item_id == "WPFPanelDISM":
            scripts = {
                "WPFFixesNTPPool": winutil_ops.ntp_pool,
                "WPFFixesUpdate": winutil_ops.updates_reset,
                "WPFFixesNetwork": winutil_ops.network_reset,
                "WPFPanelDISM": winutil_ops.system_repair,
                "WPFFixesWinget": winutil_ops.winget_repair,
                "WPFPanelAutologin": winutil_ops.autologon,
            }
            builder = scripts.get(item_id)
            if not builder:
                if not script:
                    continue
                ps = script
                timeout = _timeout_for(ps)
            else:
                ps = builder()
                timeout = _timeout_for(ps)
            if item_id == "WPFPanelDISM":
                timeout = config.HEAVY_TIMEOUT
            if item_id == "WPFFixesUpdate":
                timeout = config.HEAVY_TIMEOUT
            action = Action(
                key=f"fix:{item_id}",
                section="fixes",
                label=label,
                description=description or "Jalankan perbaikan.",
                kind="powershell",
                powershell=ps,
                timeout=timeout,
                category="Perbaikan",
                risk="high" if item_id in ("WPFFixesUpdate", "WPFPanelDISM") else "caution",
                reboot=item_id in ("WPFFixesNetwork", "WPFFixesUpdate"),
                reg_keys=list(WINUPDATE_KEYS) if item_id == "WPFFixesUpdate" else [],
            )
            fix_actions.append(action)
            continue

        # Features page.
        if feature_names:
            ps = winutil_ops.feature_install(feature_names)
            if script:
                ps += "\n" + script + "\n"
            action = Action(
                key=f"feature:{item_id}",
                section="features",
                label=label,
                description=description or f"Aktifkan fitur: {', '.join(feature_names)}.",
                kind="feature",
                features=tuple(feature_names),
                powershell=ps,
                timeout=config.HEAVY_TIMEOUT,
                category="Fitur Windows",
                reboot=True,
                risk="caution",
                reg_keys=list(FEATURE_REGISTRY_KEYS.get(item_id, [])),
            )
            feature_actions.append(action)
        elif script:
            action = Action(
                key=f"feature:{item_id}",
                section="features",
                label=label,
                description=description or "Terapkan fitur ini.",
                kind="powershell",
                powershell=script,
                timeout=_timeout_for(script),
                category="Fitur Windows",
                risk="caution",
                reboot=item_id in (
                    "WPFFeatureEnableLegacyRecovery",
                    "WPFFeatureDisableLegacyRecovery",
                ),
                reg_keys=list(FEATURE_REGISTRY_KEYS.get(item_id, [])),
            )
            feature_actions.append(action)

    if not feature_actions:
        warnings.append("Tidak ada fitur Windows yang bisa dimuat.")
    sections: list[Section] = []
    if feature_actions:
        sections.append(
            Section(
                key="features",
                title="FITUR WINDOWS",
                subtitle="aktifkan komponen opsional · perlu restart",
                actions=feature_actions,
            )
        )
    if fix_actions:
        # Tambahkan tiga alur update standar.
        fix_actions.extend(
            [
                Action(
                    key="update:security",
                    section="fixes",
                    label="Update: rekomendasi keamanan",
                    description=(
                        "Tunda update fitur 365 hari dan update kualitas 4 hari, "
                        "matikan driver lewat Windows Update, lalu aktifkan notifikasi."
                    ),
                    kind="powershell",
                    powershell=winutil_ops.updates_security(),
                    timeout=600,
                    category="Windows Update",
                    risk="caution",
                    reboot=True,
                    reg_keys=list(WINUPDATE_KEYS),
                ),
                Action(
                    key="update:default",
                    section="fixes",
                    label="Update: kembalikan default",
                    description="Hapus kebijakan update yang dibuat ProjectX dan pulihkan layanan/task update.",
                    kind="powershell",
                    powershell=winutil_ops.updates_default(),
                    timeout=600,
                    category="Windows Update",
                    risk="caution",
                    reboot=True,
                    reg_keys=list(WINUPDATE_KEYS),
                ),
                Action(
                    key="update:disable",
                    section="fixes",
                    label="Update: nonaktifkan (berisiko)",
                    description=(
                        "Hentikan dan nonaktifkan layanan update, matikan scheduled task, "
                        "serta hapus unduhan update. Keamanan sistem tidak diperbarui sampai default dipulihkan."
                    ),
                    kind="powershell",
                    powershell=winutil_ops.updates_disable(),
                    timeout=600,
                    category="Windows Update",
                    risk="high",
                    reboot=True,
                    reg_keys=list(WINUPDATE_KEYS),
                ),
            ]
        )
        sections.append(
            Section(
                key="fixes",
                title="PERBAIKAN & UPDATE",
                subtitle="reset komponen, jaringan, dan Windows Update",
                actions=fix_actions,
            )
        )
    if panel_actions:
        sections.append(
            Section(
                key="panels",
                title="PANEL WINDOWS",
                subtitle="alat klasik Windows",
                actions=panel_actions,
            )
        )
    return sections, util_actions


def _appx_section(appx: list[dict], warnings: list[str]) -> Section | None:
    if not appx:
        return None
    actions = []
    for item in appx:
        package = str(item.get("package") or "").strip()
        if not package:
            continue
        item_id = str(item.get("id") or package)
        name = str(item.get("name") or package)
        actions.append(
            Action(
                key=f"appx:{item_id}",
                section="appx",
                label=f"Hapus {name}",
                description=(
                    f"Hapus paket {name} untuk semua pengguna dan dari image Windows. "
                    "Aplikasi bisa dipasang lagi dari Microsoft Store."
                ),
                kind="appx",
                appx_package=package,
                powershell=winutil_ops.appx_remove(package),
                timeout=600,
                category="Aplikasi Microsoft",
                risk="caution",
            )
        )
    if not actions:
        return None
    return Section(
        key="appx",
        title="APLIKASI BAWAAN",
        subtitle=f"{len(actions)} paket Microsoft · hapus yang tidak dipakai",
        actions=actions,
    )


def _dns_actions(warnings: list[str]) -> list[Action]:
    data = _load("dns.json")
    if not isinstance(data, dict) or not data:
        warnings.append("Katalog DNS tidak ditemukan; opsi DNS dilewati.")
        return []
    actions = [
        Action(
            key="dns:dhcp",
            section="utils",
            label="DNS: DHCP (otomatis)",
            description="Kembalikan DNS semua adaptor aktif ke DHCP/router.",
            kind="powershell",
            powershell=winutil_ops.dns_script(None, {}),
            timeout=120,
            category="Jaringan & DNS",
        )
    ]
    for provider, entry in data.items():
        primary = str(entry.get("Primary") or "")
        secondary = str(entry.get("Secondary") or "")
        doh = " DoH diaktifkan bila didukung." if entry.get("DohTemplate") else ""
        actions.append(
            Action(
                key=f"dns:{provider}",
                section="utils",
                label=f"DNS: {DNS_LABELS.get(provider, provider)}",
                description=f"Set DNS adaptor aktif ke {primary} / {secondary}.{doh}",
                kind="powershell",
                powershell=winutil_ops.dns_script(provider, data),
                timeout=120,
                category="Jaringan & DNS",
            )
        )
    return actions


def _util_actions(extra: list[Action], warnings: list[str]) -> Section | None:
    category_order = {
        "Jaringan & DNS": 0,
        "Profil PowerShell": 1,
        "Remote access": 2,
        "Alat privasi": 3,
        "Fitur Windows": 4,
        "Pemeliharaan": 5,
    }
    actions = _dns_actions(warnings)
    actions.extend(extra)
    actions.extend(
        [
            Action(
                key="winutil:WPFOOSUbutton",
                section="utils",
                label=TWEAK_LABELS["WPFOOSUbutton"][0],
                description=TWEAK_LABELS["WPFOOSUbutton"][1],
                kind="powershell",
                powershell=winutil_ops.oosu_script(),
                timeout=3600,
                category="Alat privasi",
                risk="caution",
            ),
            Action(
                key="feature:WPFFeatureInstall",
                section="utils",
                label="Buka Windows Features",
                description=(
                    "Buka dialog klasik Windows Features untuk mengaktifkan atau "
                    "menonaktifkan komponen opsional apa pun secara manual, termasuk "
                    "fitur yang tidak punya entri tersendiri di ProjectX."
                ),
                kind="panel",
                powershell="Start-Process optionalfeatures.exe",
                timeout=60,
                category="Fitur Windows",
            ),
            Action(
                key="util:flushdns",
                section="utils",
                label="Bersihkan cache DNS",
                description="Jalankan ipconfig /flushdns untuk menghapus cache resolver lokal.",
                kind="powershell",
                powershell="ipconfig.exe /flushdns",
                timeout=120,
                category="Jaringan & DNS",
            ),
            Action(
                key="util:chkdsk",
                section="utils",
                label="Pindai disk C:",
                description=(
                    "Jalankan chkdsk C: /scan (hanya membaca, tanpa restart) untuk "
                    "memeriksa kerusakan sistem file."
                ),
                kind="powershell",
                powershell="chkdsk.exe C: /scan",
                timeout=config.HEAVY_TIMEOUT,
                category="Pemeliharaan",
            ),
            Action(
                key="util:restart-explorer",
                section="utils",
                label="Restart Explorer",
                description="Muat ulang taskbar dan File Explorer tanpa restart Windows.",
                kind="powershell",
                powershell=(
                    "Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; "
                    "Start-Sleep -Seconds 2; "
                    "if (-not (Get-Process -Name explorer -ErrorAction SilentlyContinue)) "
                    "{ Start-Process explorer.exe }"
                ),
                timeout=60,
                category="Pemeliharaan",
            ),
        ]
    )
    if not actions:
        return None
    actions.sort(key=lambda action: category_order.get(action.category, 99))
    return Section(
        key="utils",
        title="UTILITAS SISTEM",
        subtitle="jaringan, pemeliharaan, dan profil",
        actions=actions,
    )


def _reg_action(info: RegFileInfo, section_key: str, label: str | None = None) -> Action:
    size_kb = max(1, round(info.size / 1024))
    if info.valid:
        description = (
            f"File: {info.path.name} · {len(info.keys)} kunci · {size_kb} KB. "
            f"Kunci pertama: {info.keys[0]}"
        )
    else:
        description = f"File: {info.path.name} · tidak dapat dipakai: {info.error}"
    return Action(
        key=f"reg:{str(info.path).lower()}",
        section=section_key,
        label=label or info.path.stem,
        description=description,
        kind="regfile",
        path=info.path,
        reg_keys=list(info.keys),
        enabled=info.valid,
    )


def scan_reg_folder(folder: Path) -> list[RegFileInfo]:
    if not folder.is_dir():
        return []
    files = sorted(
        (path for path in folder.rglob("*.reg") if path.is_file()),
        key=lambda path: (path.name.lower(), str(path).lower()),
    )
    return [read_reg_file(path) for path in files]


def scan_ram_folder(folder: Path) -> tuple[dict[int, list[Path]], list[Path], list[str]]:
    capacities: dict[int, list[Path]] = {}
    reset_files: list[Path] = []
    unknown: list[str] = []
    if not folder.is_dir():
        return capacities, reset_files, unknown

    for path in sorted(folder.rglob("*.reg"), key=lambda item: item.name.lower()):
        if not path.is_file():
            continue
        stem_lower = path.stem.lower()
        if "reset" in stem_lower or "default" in stem_lower:
            reset_files.append(path)
            continue
        match = CAPACITY_RE.search(path.name)
        if not match:
            unknown.append(path.name)
            continue
        capacity = int(match.group(1))
        capacities.setdefault(capacity, []).append(path)
    return capacities, reset_files, unknown


def build_catalog() -> Catalog:
    warnings: list[str] = []
    sections: list[Section] = []

    presets = _load("presets.json")
    preset_section = _preset_section(presets if isinstance(presets, dict) else None, warnings)
    if preset_section:
        sections.append(preset_section)

    tweaks_data = _load("tweaks.json")
    if isinstance(tweaks_data, dict) and isinstance(tweaks_data.get("items"), list):
        sections.extend(_tweak_sections(tweaks_data["items"], warnings))
    else:
        warnings.append("Katalog tweak tidak ditemukan; bagian tweak dilewati.")

    apps_data = _load("apps.json")
    if isinstance(apps_data, dict) and isinstance(apps_data.get("items"), list):
        app_section = _app_section(apps_data["items"], warnings)
        if app_section:
            sections.append(app_section)
    else:
        warnings.append("Katalog aplikasi tidak ditemukan; bagian aplikasi dilewati.")

    features_data = _load("features.json")
    feature_sections: list[Section] = []
    util_extra: list[Action] = []
    if isinstance(features_data, dict) and isinstance(features_data.get("items"), list):
        feature_sections, util_extra = _feature_actions(features_data["items"], warnings)
        sections.extend(feature_sections)
    else:
        warnings.append("Katalog fitur tidak ditemukan; bagian fitur dilewati.")

    appx_data = _load("appx.json")
    if isinstance(appx_data, dict) and isinstance(appx_data.get("items"), list):
        appx_section = _appx_section(appx_data["items"], warnings)
        if appx_section:
            sections.append(appx_section)

    util_section = _util_actions(util_extra, warnings)
    if util_section:
        sections.append(util_section)

    custom_infos = scan_reg_folder(config.CUSTOM_REG_DIR)
    if custom_infos:
        custom_actions = [_reg_action(info, "registry") for info in custom_infos]
        sections.append(
            Section(
                key="registry",
                title="REGISTRY CUSTOM",
                subtitle=f"bawaan ProjectX · {len(custom_actions)} file",
                actions=custom_actions,
            )
        )
        invalid = [info for info in custom_infos if not info.valid]
        for info in invalid:
            warnings.append(f"File registry dilewati: {info.path.name} ({info.error})")
    else:
        warnings.append(f"Folder registry custom tidak ditemukan atau kosong: {config.CUSTOM_REG_DIR}")

    capacities, reset_files, unknown = scan_ram_folder(config.RAM_REG_DIR)
    ram_ok = config.RAM_REG_DIR.is_dir()
    if not ram_ok:
        warnings.append(f"Folder RAM Optimization tidak ditemukan: {config.RAM_REG_DIR}")
    elif not capacities and not reset_files:
        warnings.append(f"Tidak ada file .reg di folder RAM Optimization: {config.RAM_REG_DIR}")
    if unknown:
        warnings.append("File RAM tanpa kapasitas tidak dimuat: " + ", ".join(sorted(unknown)))

    if ram_ok and (capacities or reset_files):
        ram_actions: list[Action] = []
        for path in reset_files:
            info = read_reg_file(path)
            ram_actions.append(_reg_action(info, "ram", label="Reset tweak RAM ke default"))
        if capacities:
            listing = ", ".join(f"{cap} GB" for cap in sorted(capacities))
            ram_actions.append(
                Action(
                    key="ram:select",
                    section="ram",
                    label="Terapkan tweak RAM sesuai kapasitas",
                    description=(
                        f"File tersedia: {listing}. Pilih kapasitas secara manual; "
                        "tidak ada file yang diterapkan otomatis."
                    ),
                    kind="ram_selector",
                    enabled=bool(capacities),
                )
            )
        sections.append(
            Section(
                key="ram",
                title="RAM OPTIMIZATION",
                subtitle="sensitif kapasitas · pilih manual",
                actions=ram_actions,
            )
        )

    detected = total_ram_gb()
    if capacities and detected > 0 and nearest_capacity(detected, sorted(capacities)) is None:
        warnings.append(
            f"RAM terdeteksi {detected:.1f} GB; tidak ada file dengan kapasitas yang cocok persis. "
            "Pilih kapasitas secara manual dengan hati-hati."
        )

    index: dict[str, Action] = {}
    for section in sections:
        for action in section.actions:
            index.setdefault(action.key, action)
            # Preset AppX memakai ID katalog, sedangkan aksi memakai ID paket.
            # Daftarkan keduanya agar preset dan pencarian tetap konsisten.
            if action.kind == "appx" and action.appx_package:
                index.setdefault(f"appx:{action.appx_package}", action)

    return Catalog(
        sections=sections,
        warnings=warnings,
        ram_capacities=capacities,
        ram_reset=reset_files,
        ram_folder_ok=ram_ok,
        detected_ram_gb=detected,
        index=index,
    )


def ram_actions_for(capacity: int, catalog: Catalog) -> list[Action]:
    actions: list[Action] = []
    for path in catalog.ram_capacities.get(capacity, []):
        info = read_reg_file(path)
        label = f"RAM {capacity} GB · {path.stem}"
        actions.append(_reg_action(info, "ram", label=label))
    return actions


def expand_plan(
    selected: list[Action], selected_ram: list[Action], catalog: Catalog | None = None
) -> list[Action]:
    index = catalog.index if catalog else {}
    plan: list[Action] = []
    seen: set[str] = set()

    def add(action: Action) -> None:
        if action.key in seen:
            return
        seen.add(action.key)
        plan.append(action)

    for action in selected:
        if action.kind == "ram_selector":
            for ram_action in selected_ram:
                add(ram_action)
            continue
        if action.kind == "preset":
            prefix = "appx" if action.preset_kind == "appx" else "winutil"
            for item_id in action.preset_ids:
                target = index.get(f"{prefix}:{item_id}")
                if target and target.kind != "preset":
                    add(target)
            continue
        add(action)
    return plan


def collect_backup_keys(plan: list[Action]) -> list[str]:
    keys: list[str] = []
    for action in plan:
        if action.kind in ("winutil", "regfile") or action.reg_keys:
            keys.extend(action.reg_keys)
    return keys


def plan_needs_registry(plan: list[Action]) -> bool:
    return any(action.kind in ("winutil", "regfile") or action.reg_keys for action in plan)


def plan_needs_explorer_restart(plan: list[Action]) -> bool:
    return any(action.restart_explorer for action in plan)


def plan_needs_reboot(plan: list[Action]) -> bool:
    return any(action.reboot for action in plan)


def high_risk_actions(plan: list[Action]) -> list[Action]:
    return [action for action in plan if action.risk == "high"]


def selection_summary(plan: list[Action]) -> list[tuple[str, list[str]]]:
    labels: dict[str, list[str]] = {}
    for action in plan:
        if action.kind == "regfile" and action.path:
            text = f"{action.label} ({action.path.name})"
        else:
            text = action.label
        title = SECTION_TITLES.get(action.section, action.section)
        labels.setdefault(title, []).append(text)
    return list(labels.items())
