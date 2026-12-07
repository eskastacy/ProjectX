# ProjectX - katalog aksi, pemindaian bahan, dan perluasan rencana eksekusi.

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import config
from .registry import RegFileInfo, RegistryValue, read_reg_file
from .system import nearest_capacity, total_ram_gb
from .winutil import TWEAKS, Tweak

CAPACITY_RE = re.compile(r"(?<![\d.])(\d{1,3})\s*gb(?![\w])", re.IGNORECASE)


@dataclass
class Action:
    key: str
    section: str
    label: str
    description: str
    kind: str  # winutil | winget | powershell | regfile | ram_selector | info
    registry: list[RegistryValue] = field(default_factory=list)
    powershell: str = ""
    winget_id: str = ""
    path: Path | None = None
    reg_keys: list[str] = field(default_factory=list)
    restart_explorer: bool = False
    reboot: bool = False
    timeout: int = config.DEFAULT_TIMEOUT
    enabled: bool = True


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


APPS: tuple[tuple[str, str, str], ...] = (
    ("7zip.7zip", "7-Zip", "Pengelola arsip ringan."),
    ("VideoLAN.VLC", "VLC", "Pemutar video dan audio."),
    ("Notepad++.Notepad++", "Notepad++", "Editor teks untuk kode dan catatan."),
    ("Brave.Brave", "Brave", "Browser berbasis Chromium."),
    ("Discord.Discord", "Discord", "Klien chat dan voice."),
    ("Microsoft.PowerToys", "PowerToys", "Kumpulan utilitas produktivitas Microsoft."),
    ("Git.Git", "Git", "Version control dan Git Bash."),
    ("voidtools.Everything", "Everything", "Pencarian file instan."),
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


def _winutil_action(tweak: Tweak) -> Action:
    return Action(
        key=f"winutil:{tweak.wpft_id}",
        section="tweaks",
        label=tweak.label,
        description=tweak.description,
        kind="winutil",
        registry=list(tweak.registry),
        powershell=tweak.powershell,
        restart_explorer=tweak.restart_explorer,
        reboot=tweak.reboot,
        timeout=config.DEFAULT_TIMEOUT,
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

    tweak_actions = [_winutil_action(tweak) for tweak in TWEAKS]
    sections.append(
        Section(
            key="tweaks",
            title="TWEAK WINDOWS",
            subtitle="winutil + ProjectX · pilih yang diinginkan",
            actions=tweak_actions,
        )
    )

    app_actions = [
        Action(
            key=f"winget:{winget_id}",
            section="apps",
            label=name,
            description=f"Instal {name} via winget. {note}",
            kind="winget",
            winget_id=winget_id,
            timeout=1800,
        )
        for winget_id, name, note in APPS
    ]
    sections.append(
        Section(
            key="apps",
            title="INSTAL APLIKASI",
            subtitle="winget resmi · butuh internet",
            actions=app_actions,
        )
    )

    utility_actions = [
        Action(
            key="util:temp",
            section="utils",
            label="Bersihkan file sementara",
            description=(
                "Hapus isi %TEMP% dan C:\\Windows\\Temp. File yang sedang dipakai "
                "dilewati. Tweak ini diambil dari WPFTweaksDeleteTempFiles."
            ),
            kind="powershell",
            powershell=(
                'Remove-Item -Path "$env:Temp\\*" -Recurse -Force -ErrorAction SilentlyContinue; '
                'Remove-Item -Path "$env:SystemRoot\\Temp\\*" -Recurse -Force '
                "-ErrorAction SilentlyContinue"
            ),
            timeout=600,
        ),
        Action(
            key="util:dns",
            section="utils",
            label="Bersihkan cache DNS",
            description="Jalankan ipconfig /flushdns untuk menghapus cache resolver lokal.",
            kind="powershell",
            powershell="ipconfig.exe /flushdns",
            timeout=120,
        ),
        Action(
            key="util:sfc",
            section="utils",
            label="Pemeriksaan file sistem (SFC + DISM)",
            description=(
                "DISM RestoreHealth lalu SFC scannow. Proses ini bisa memakan waktu "
                "10-30 menit dan tidak boleh ditutup di tengah jalan."
            ),
            kind="powershell",
            powershell=(
                "DISM.exe /Online /Cleanup-Image /RestoreHealth; "
                "if ($LASTEXITCODE -eq 0) { sfc.exe /scannow }"
            ),
            timeout=config.HEAVY_TIMEOUT,
        ),
    ]
    sections.append(
        Section(
            key="utils",
            title="UTILITAS SISTEM",
            subtitle="perbaikan dan pembersihan",
            actions=utility_actions,
        )
    )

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
        warnings.append(
            "File RAM tanpa kapasitas tidak dimuat: " + ", ".join(sorted(unknown))
        )

    if ram_ok and (capacities or reset_files):
        ram_actions: list[Action] = []
        for path in reset_files:
            info = read_reg_file(path)
            ram_actions.append(
                _reg_action(info, "ram", label="Reset tweak RAM ke default")
            )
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

    return Catalog(
        sections=sections,
        warnings=warnings,
        ram_capacities=capacities,
        ram_reset=reset_files,
        ram_folder_ok=ram_ok,
        detected_ram_gb=detected,
    )


def ram_actions_for(capacity: int, catalog: Catalog) -> list[Action]:
    actions: list[Action] = []
    for path in catalog.ram_capacities.get(capacity, []):
        info = read_reg_file(path)
        label = f"RAM {capacity} GB · {path.stem}"
        actions.append(_reg_action(info, "ram", label=label))
    return actions


def expand_plan(selected: list[Action], selected_ram: list[Action]) -> list[Action]:
    plan: list[Action] = []
    for action in selected:
        if action.kind == "ram_selector":
            plan.extend(selected_ram)
        else:
            plan.append(action)
    return plan


def collect_backup_keys(plan: list[Action]) -> list[str]:
    keys: list[str] = []
    for action in plan:
        if action.kind == "winutil":
            keys.extend(item.full_key for item in action.registry)
        elif action.kind == "regfile":
            keys.extend(action.reg_keys)
    return keys


def plan_needs_registry(plan: list[Action]) -> bool:
    return any(action.kind in ("winutil", "regfile") for action in plan)


def plan_needs_explorer_restart(plan: list[Action]) -> bool:
    return any(action.restart_explorer for action in plan)


def plan_needs_reboot(plan: list[Action]) -> bool:
    return any(action.reboot for action in plan)


def selection_summary(plan: list[Action]) -> list[tuple[str, list[str]]]:
    labels: dict[str, list[str]] = {}
    titles = {
        "tweaks": "Tweak Windows",
        "apps": "Aplikasi",
        "utils": "Utilitas",
        "registry": "Registry custom",
        "ram": "RAM Optimization",
    }
    for action in plan:
        if action.kind == "regfile" and action.path:
            text = f"{action.label} ({action.path.name})"
        else:
            text = action.label
        labels.setdefault(titles.get(action.section, action.section), []).append(text)
    return list(labels.items())
