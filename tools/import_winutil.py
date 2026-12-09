"""Impor katalog dari konfigurasi winutil menjadi aset JSON ProjectX.

Jalankan hanya saat memperbarui katalog:
    python tools/import_winutil.py --source <folder-config-winutil>

Sumber data: ChrisTitusTech/winutil (MIT). Teks lisensi disalin ke
assets/catalog/LICENSE-winutil.txt. Jangan menghapus notice tersebut.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "catalog"

REBOOT_IDS = {
    "WPFTweaksHiber",
    "WPFTweaksSvcHostSplitting",
    "WPFTweaksDisplay",
    "WPFTweaksReservedStorage",
    "WPFTweaksRightClickMenu",
    "WPFTweaksTeredo",
    "WPFTweaksDisableIPv6",
    "WPFTweaksDisableExplorerAutoDiscovery",
    "WPFTweaksWindowsAI",
    "WPFToggleLongPaths",
    "WPFToggleS3Sleep",
    "WPFToggleMouseAcceleration",
    "WPFToggleNumLock",
    "WPFToggleTaskbarAlignment",
    "WPFToggleStartMenuRecommendations",
    "WPFToggleDarkMode",
}


def load(path: Path):
    with path.open(encoding="utf-8-sig") as handle:
        return json.loads(handle.read(), strict=False)


def norm_path(raw: str) -> str:
    raw = str(raw or "").strip()
    if raw.startswith("HKLM:"):
        raw = "HKLM" + raw[5:]
    elif raw.startswith("HKCU:"):
        raw = "HKCU" + raw[5:]
    elif raw.startswith("HKU:"):
        raw = "HKU" + raw[4:]
    raw = raw.replace(":", "\\", 1) if raw.count(":") == 1 else raw
    # ControlSet001 adalah snapshot boot, bukan nama yang dijamin aktif.
    # CurrentControlSet selalu menunjuk control set yang sedang dipakai.
    return re.sub(
        r"(?i)^(HKLM|HKEY_LOCAL_MACHINE)(\\SYSTEM\\)ControlSet\d{3}\\",
        r"\1\2CurrentControlSet\\",
        raw,
    )


def scalar(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, list):
        return [str(item) for item in value]
    return str(value)


def norm_registry(entry: dict) -> dict:
    value = entry.get("Value")
    remove = value == "<RemoveEntry>"
    values = {}
    for key, item in (entry.get("Values") or {}).items():
        values[str(key)] = None if item == "<RemoveEntry>" else scalar(item)
    return {
        "path": norm_path(entry.get("Path")),
        "name": str(entry.get("Name") or ""),
        "value": None if remove or value is None else scalar(value),
        "type": str(entry.get("Type") or "DWord"),
        "remove": remove,
        "default": scalar(entry.get("DefaultValue")),
        "values": values,
        "value_remove": {key: item == "<RemoveEntry>" for key, item in (entry.get("Values") or {}).items()},
    }


def script_text(value) -> str:
    if not value:
        return ""
    if isinstance(value, str):
        return value.strip()
    return "\n".join(str(item).strip() for item in value if str(item).strip())


def normalize_tweaks(raw: dict) -> list[dict]:
    items = []
    for key, entry in raw.items():
        scripts = script_text(entry.get("InvokeScript"))
        registry = [norm_registry(item) for item in entry.get("registry") or []]
        services = [
            {
                "name": str(item.get("Name") or ""),
                "startup": str(item.get("StartupType") or ""),
                "original": str(item.get("OriginalType") or ""),
            }
            for item in entry.get("service") or []
        ]
        combo_items = [str(item) for item in str(entry.get("ComboItems") or "").split("|") if item]
        items.append(
            {
                "id": key,
                "name": str(entry.get("Content") or key),
                "category": str(entry.get("category") or ""),
                "panel": str(entry.get("panel") or ""),
                "type": str(entry.get("Type") or "Toggle"),
                "registry": registry,
                "service": services,
                "script": scripts,
                "undo": script_text(entry.get("UndoScript")),
                "combo": combo_items,
                "combo_descriptions": entry.get("ComboDescriptions") or {},
                "restart_explorer": "Invoke-WinUtilExplorerUpdate" in scripts,
                "reboot": key in REBOOT_IDS,
                "description_en": str(entry.get("Description") or ""),
            }
        )
    return items


def normalize_apps(raw: dict) -> list[dict]:
    items = []
    for key, entry in raw.items():
        winget = str(entry.get("winget") or "").strip()
        if not winget or winget.lower() in ("na", "n/a", "-"):
            continue
        items.append(
            {
                "id": key,
                "winget": winget,
                "name": str(entry.get("Content") or winget),
                "category": str(entry.get("category") or "Utilities"),
                "description": str(entry.get("Description") or ""),
                "link": str(entry.get("link") or ""),
            }
        )
    return items


def normalize_features(raw: dict) -> list[dict]:
    items = []
    for key, entry in raw.items():
        features = entry.get("feature") or []
        if isinstance(features, str):
            features = [features]
        items.append(
            {
                "id": key,
                "name": str(entry.get("Content") or key),
                "category": str(entry.get("category") or ""),
                "type": str(entry.get("Type") or "Button"),
                "features": [str(item) for item in features],
                "script": script_text(entry.get("InvokeScript")),
                "function": str(entry.get("function") or ""),
                "description_en": str(entry.get("Description") or ""),
            }
        )
    return items


def normalize_appx(raw: dict) -> list[dict]:
    items = []
    for key, entry in raw.items():
        items.append(
            {
                "id": key,
                "name": str(entry.get("Content") or key),
                "category": str(entry.get("Category") or ""),
                "package": str(entry.get("PackageId") or ""),
                "store": str(entry.get("StoreId") or ""),
                "description_en": str(entry.get("Description") or ""),
            }
        )
    return items


def write_json(name: str, payload) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / name
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"  {path.relative_to(ROOT)}  ({path.stat().st_size:,} byte)")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", required=True, help="Folder berisi tweaks.json dll.")
    parser.add_argument("--license", help="File LICENSE winutil (opsional)")
    args = parser.parse_args()
    source = Path(args.source)

    tweaks = normalize_tweaks(load(source / "tweaks.json"))
    apps = normalize_apps(load(source / "applications.json"))
    features = normalize_features(load(source / "feature.json"))
    presets = load(source / "preset.json")
    appx_path = source / "appx.json"
    appx = normalize_appx(load(appx_path)) if appx_path.exists() else []

    print("Menulis aset katalog:")
    write_json("tweaks.json", {"license": "MIT (winutil)", "items": tweaks})
    write_json("apps.json", {"license": "MIT (winutil)", "items": apps})
    write_json("features.json", {"license": "MIT (winutil)", "items": features})
    write_json("appx.json", {"license": "MIT (winutil)", "items": appx})
    write_json("presets.json", presets)

    dns_path = source / "dns.json"
    if dns_path.exists():
        write_json("dns.json", load(dns_path))

    license_path = Path(args.license) if args.license else source / "LICENSE"
    if license_path.exists():
        target = OUT / "LICENSE-winutil.txt"
        shutil.copyfile(license_path, target)
        print(f"  {target.relative_to(ROOT)}")
    else:
        print("PERINGATAN: file LICENSE winutil tidak ditemukan; notice tidak disalin.")

    print(
        f"Selesai: {len(tweaks)} tweak, {len(apps)} aplikasi, "
        f"{len(features)} fitur, {len(appx)} AppX."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
