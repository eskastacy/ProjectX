# ProjectX - registry: parsing .reg, backup per-kunci, impor, dan penulisan nilai.
# Backup dibuat sebelum satu pun nilai registry diubah.

from __future__ import annotations

import json
import re
import time
import winreg
from dataclasses import dataclass, field
from pathlib import Path

from .system import CommandResult, run_command

HIVE_CONST = {
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKCU": winreg.HKEY_CURRENT_USER,
    "HKU": winreg.HKEY_USERS,
    "HKCR": winreg.HKEY_CLASSES_ROOT,
    "HKCC": winreg.HKEY_CURRENT_CONFIG,
}

HIVE_FULL = {
    "HKLM": "HKEY_LOCAL_MACHINE",
    "HKCU": "HKEY_CURRENT_USER",
    "HKU": "HKEY_USERS",
    "HKCR": "HKEY_CLASSES_ROOT",
    "HKCC": "HKEY_CURRENT_CONFIG",
}

FULL_TO_SHORT = {value: key for key, value in HIVE_FULL.items()}

KEY_LINE = re.compile(r"^\s*\[(-?)(HKEY_[A-Z_]+\\[^\]]+)\]\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class RegistryValue:
    hive: str
    path: str
    name: str
    value: object
    vtype: str = "DWord"
    remove: bool = False

    @property
    def full_key(self) -> str:
        return f"{HIVE_FULL[self.hive]}\\{self.path}"


@dataclass
class RegFileInfo:
    path: Path
    keys: list[str] = field(default_factory=list)
    valid: bool = False
    error: str = ""
    size: int = 0


@dataclass
class BackupResult:
    ok: bool
    directory: Path | None
    exported: int
    absent: int
    failures: list[str]
    manifest_path: Path | None = None


def normalize_full_key(key: str) -> str:
    key = key.strip().strip("[]").strip()
    if key.startswith("-"):
        key = key[1:]
    if "\\" not in key:
        return key
    hive, rest = key.split("\\", 1)
    hive_upper = hive.upper()
    if hive_upper in FULL_TO_SHORT:
        return f"{HIVE_FULL[FULL_TO_SHORT[hive_upper]]}\\{rest}"
    return f"{hive_upper}\\{rest}"


def split_full_key(full_key: str) -> tuple[str, str]:
    full_key = normalize_full_key(full_key)
    if "\\" not in full_key:
        raise ValueError(f"Kunci registry tidak valid: {full_key}")
    hive, subkey = full_key.split("\\", 1)
    short = FULL_TO_SHORT.get(hive.upper(), hive.upper())
    if short not in HIVE_CONST:
        raise ValueError(f"Hive registry tidak dikenal: {hive}")
    return short, subkey


def decode_reg_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe"):
        return raw.decode("utf-16")
    if raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw.decode("utf-8-sig")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


def read_reg_file(path: Path) -> RegFileInfo:
    info = RegFileInfo(path=path)
    try:
        info.size = path.stat().st_size
        text = decode_reg_text(path)
    except OSError as exc:
        info.error = f"Tidak bisa dibaca: {exc}"
        return info

    lines = text.splitlines()
    header_ok = any(
        line.strip() in ("Windows Registry Editor Version 5.00", "REGEDIT4")
        for line in lines[:5]
    )
    if not header_ok:
        info.error = "Header .reg tidak dikenali"
        return info

    keys: list[str] = []
    seen: set[str] = set()
    for line in lines:
        match = KEY_LINE.match(line)
        if not match:
            continue
        full = normalize_full_key(match.group(2))
        lowered = full.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        keys.append(full)

    if not keys:
        info.error = "Tidak ada kunci registry di dalam file"
        return info

    info.keys = keys
    info.valid = True
    return info


def key_state(full_key: str) -> tuple[str, str]:
    """Kembalikan (exists|missing|denied|error, pesan)."""
    try:
        hive, subkey = split_full_key(full_key)
        with winreg.OpenKey(HIVE_CONST[hive], subkey, 0, winreg.KEY_READ):
            return "exists", ""
    except FileNotFoundError:
        return "missing", ""
    except PermissionError as exc:
        return "denied", str(exc)
    except ValueError as exc:
        return "error", str(exc)
    except OSError as exc:
        return "error", str(exc)


def _safe_name(full_key: str, index: int) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", full_key).strip("_")
    if len(cleaned) > 90:
        cleaned = cleaned[:90]
    return f"{index:03d}_{cleaned}.reg"


def backup_keys(keys: list[str], backup_root: Path) -> BackupResult:
    """Ekspor setiap kunci yang sudah ada ke folder backup bertimestamp."""
    unique: dict[str, str] = {}
    for key in keys:
        normalized = normalize_full_key(key)
        unique.setdefault(normalized.lower(), normalized)

    if not unique:
        return BackupResult(True, None, 0, 0, [])

    stamp = time.strftime("%Y%m%d_%H%M%S")
    directory = backup_root / stamp
    suffix = 1
    while directory.exists():
        suffix += 1
        directory = backup_root / f"{stamp}_{suffix}"
    directory.mkdir(parents=True, exist_ok=True)

    exported: list[dict[str, str]] = []
    absent: list[str] = []
    failures: list[str] = []

    for index, full_key in enumerate(sorted(unique.values()), start=1):
        state, message = key_state(full_key)
        if state == "missing":
            absent.append(full_key)
            continue
        if state in ("denied", "error"):
            failures.append(f"{full_key}: {message or state}")
            continue

        destination = directory / _safe_name(full_key, index)
        result = run_command(["reg.exe", "export", full_key, str(destination), "/y"], timeout=120)
        if result.ok and destination.exists():
            exported.append({"key": full_key, "file": destination.name})
        else:
            failures.append(f"{full_key}: {result.output or 'reg export gagal'}")

    manifest = {
        "dibuat": time.strftime("%Y-%m-%d %H:%M:%S"),
        "kunci_diekspor": exported,
        "kunci_tidak_ada": absent,
        "kegagalan": failures,
    }
    manifest_path = directory / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    return BackupResult(
        ok=not failures,
        directory=directory,
        exported=len(exported),
        absent=len(absent),
        failures=failures,
        manifest_path=manifest_path,
    )


def apply_reg_file(path: Path) -> CommandResult:
    return run_command(["reg.exe", "import", str(path)], timeout=300)


def _coerce_value(value: object, vtype: str) -> tuple[object, int]:
    vtype_lower = vtype.lower()
    if vtype_lower == "dword":
        if isinstance(value, str):
            return int(value, 0), winreg.REG_DWORD
        return int(value), winreg.REG_DWORD
    if vtype_lower == "qword":
        if isinstance(value, str):
            return int(value, 0), winreg.REG_QWORD
        return int(value), winreg.REG_QWORD
    if vtype_lower in ("string", "sz"):
        return str(value), winreg.REG_SZ
    if vtype_lower in ("expandstring", "expand_sz"):
        return str(value), winreg.REG_EXPAND_SZ
    if vtype_lower in ("multistring", "multi_sz"):
        if isinstance(value, list):
            return [str(item) for item in value], winreg.REG_MULTI_SZ
        return [str(value)], winreg.REG_MULTI_SZ
    if vtype_lower == "binary":
        if isinstance(value, bytes):
            return value, winreg.REG_BINARY
        cleaned = str(value).replace(" ", "").replace(",", "")
        return bytes.fromhex(cleaned), winreg.REG_BINARY
    raise ValueError(f"Tipe registry tidak didukung: {vtype}")


def set_registry_value(item: RegistryValue) -> None:
    hive, subkey = split_full_key(item.full_key)
    if item.remove:
        try:
            with winreg.OpenKey(
                HIVE_CONST[hive], subkey, 0, winreg.KEY_SET_VALUE
            ) as handle:
                try:
                    winreg.DeleteValue(handle, item.name)
                except FileNotFoundError:
                    pass
        except FileNotFoundError:
            # Kunci atau nilai sudah tidak ada; tidak ada yang perlu dihapus.
            pass
        return

    data, data_type = _coerce_value(item.value, item.vtype)
    with winreg.CreateKeyEx(HIVE_CONST[hive], subkey, 0, winreg.KEY_SET_VALUE) as handle:
        winreg.SetValueEx(handle, item.name, 0, data_type, data)
