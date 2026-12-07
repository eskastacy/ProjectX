# ProjectX - lapisan sistem Windows
# Pemeriksaan Administrator, elevasi UAC, RAM, terminal, dan eksekusi perintah.

from __future__ import annotations

import ctypes
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

CREATE_NO_WINDOW = 0x08000000
ENABLE_PROCESSED_OUTPUT = 0x0001
ENABLE_VIRTUAL_TERMINAL_PROCESSING = 0x0004

_ansi_ok = False


def is_windows() -> bool:
    return os.name == "nt"


def is_admin() -> bool:
    if not is_windows():
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def relaunch_as_admin(script_path: Path) -> bool:
    """Buka proses Python yang sama dengan token Administrator via UAC.

    Mengembalikan False bila UAC dibatalkan atau gagal.
    """
    if not is_windows():
        return False
    params = subprocess.list2cmdline([str(script_path), *sys.argv[1:]])
    try:
        result = ctypes.windll.shell32.ShellExecuteW(
            None,
            "runas",
            sys.executable,
            params,
            str(script_path.parent),
            1,
        )
        return int(result) > 32
    except Exception:
        return False


def enable_terminal() -> bool:
    """Aktifkan UTF-8 dan ANSI/VT pada konsol Windows."""
    global _ansi_ok
    if not is_windows():
        return False

    kernel32 = ctypes.windll.kernel32
    try:
        kernel32.SetConsoleOutputCP(65001)
        kernel32.SetConsoleCP(65001)
        kernel32.SetConsoleTitleW("ProjectX")
    except Exception:
        pass

    handle = kernel32.GetStdHandle(-11)
    mode = ctypes.c_uint32()
    if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        return False
    new_mode = mode.value | ENABLE_PROCESSED_OUTPUT | ENABLE_VIRTUAL_TERMINAL_PROCESSING
    if not kernel32.SetConsoleMode(handle, new_mode):
        return False

    _ansi_ok = True
    return True


def supports_ansi() -> bool:
    return _ansi_ok


def interactive_terminal() -> bool:
    try:
        return sys.stdin.isatty() and sys.stdout.isatty()
    except Exception:
        return False


def terminal_size() -> tuple[int, int]:
    size = shutil.get_terminal_size((100, 32))
    return max(60, min(size.columns, 120)), max(18, size.lines)


def clear_screen() -> None:
    if _ansi_ok:
        sys.stdout.write("\x1b[2J\x1b[H")
        sys.stdout.flush()


def hide_cursor() -> None:
    if _ansi_ok:
        sys.stdout.write("\x1b[?25l")
        sys.stdout.flush()


def show_cursor() -> None:
    if _ansi_ok:
        sys.stdout.write("\x1b[?25h")
        sys.stdout.flush()


def pause(message: str = "Tekan Enter untuk melanjutkan...") -> None:
    try:
        input(message)
    except (EOFError, KeyboardInterrupt):
        pass


@dataclass
class CommandResult:
    ok: bool
    code: int
    output: str
    timed_out: bool = False


def _decode_output(data: bytes) -> str:
    if not data:
        return ""
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            pass
    for encoding in ("utf-8", "cp1252", "cp437"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def run_command(args: list[str], timeout: int | None = None) -> CommandResult:
    """Jalankan proses tanpa jendela baru dan tangkap stdout/stderr."""
    try:
        process = subprocess.run(
            args,
            capture_output=True,
            timeout=timeout,
            creationflags=CREATE_NO_WINDOW,
        )
    except FileNotFoundError:
        return CommandResult(False, 127, "Perintah tidak ditemukan: " + " ".join(args))
    except subprocess.TimeoutExpired as exc:
        output = _decode_output(exc.stdout or b"") + _decode_output(exc.stderr or b"")
        return CommandResult(False, 124, output, timed_out=True)

    output = _decode_output(process.stdout) + _decode_output(process.stderr)
    return CommandResult(process.returncode == 0, process.returncode, output.strip())


def run_powershell(script: str, timeout: int | None = None) -> CommandResult:
    return run_command(
        [
            "powershell.exe",
            "-NoLogo",
            "-NoProfile",
            "-NonInteractive",
            "-ExecutionPolicy",
            "Bypass",
            "-Command",
            script,
        ],
        timeout=timeout,
    )


class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def total_ram_gb() -> float:
    """Total RAM fisik dalam GB, atau 0.0 bila gagal dibaca."""
    if not is_windows():
        return 0.0
    status = _MemoryStatusEx()
    status.dwLength = ctypes.sizeof(_MemoryStatusEx)
    try:
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return 0.0
    except Exception:
        return 0.0
    return round(status.ullTotalPhys / (1024**3), 1)


def nearest_capacity(detected_gb: float, capacities: list[int]) -> int | None:
    """Cocokkan RAM terdeteksi ke kapasitas file dengan toleransi 0,6 GB."""
    if detected_gb <= 0:
        return None
    for capacity in capacities:
        if abs(detected_gb - capacity) <= 0.6:
            return capacity
    return None
