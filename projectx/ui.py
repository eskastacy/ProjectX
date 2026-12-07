# ProjectX - antarmuka konsol: banner, animasi, menu checkbox, peringatan, ringkasan.

from __future__ import annotations

import msvcrt
import os
import sys
import textwrap
import time
from dataclasses import dataclass

from . import config
from .actions import Action, Catalog, ram_actions_for, selection_summary
from .system import (
    clear_screen,
    hide_cursor,
    interactive_terminal,
    nearest_capacity,
    show_cursor,
    supports_ansi,
    terminal_size,
)

RESET = "\x1b[0m"
BOLD = "\x1b[1m"
DIM = "\x1b[2m"


@dataclass(frozen=True)
class Palette:
    accent: tuple[int, int, int]
    accent2: tuple[int, int, int]
    ok: tuple[int, int, int]
    warn: tuple[int, int, int]
    error: tuple[int, int, int]
    muted: tuple[int, int, int]
    text: tuple[int, int, int]


PALETTE = Palette(
    accent=(205, 66, 76),
    accent2=(255, 138, 92),
    ok=(122, 198, 142),
    warn=(240, 178, 88),
    error=(255, 94, 94),
    muted=(118, 104, 102),
    text=(235, 226, 216),
)

_NO_COLOR = bool(os.environ.get("NO_COLOR"))


def _rgb(color: tuple[int, int, int]) -> str:
    if _NO_COLOR or not supports_ansi():
        return ""
    return f"\x1b[38;2;{color[0]};{color[1]};{color[2]}m"


def paint(text: str, color: tuple[int, int, int], bold: bool = False) -> str:
    prefix = _rgb(color)
    if not prefix:
        return text
    return f"{prefix}{BOLD if bold else ''}{text}{RESET}"


def dim(text: str) -> str:
    if _NO_COLOR or not supports_ansi():
        return text
    return f"{DIM}{text}{RESET}"


def brand_line(right: str = "") -> str:
    width, _ = terminal_size()
    width = min(width, 104) - 4
    left = paint("PROJECTX", PALETTE.accent, bold=True) + dim("  ·  " + config.APP_SUBTITLE)
    if not right:
        return left
    visible_left = len("PROJECTX  ·  " + config.APP_SUBTITLE)
    pad = max(1, width - visible_left - len(right))
    return left + " " * pad + paint(right, PALETTE.muted)


def banner(admin: bool, ram_gb: float) -> None:
    width, _ = terminal_size()
    box_width = min(width - 4, 62)
    inner = box_width - 2

    status = "ADMIN" if admin else "BUKAN ADMIN"
    summary = f"{status}  ·  RAM {ram_gb:.1f} GB"
    box = [
        paint("╭" + "─" * (box_width - 2) + "╮", PALETTE.accent),
        paint("│", PALETTE.accent)
        + " " * inner
        + paint("│", PALETTE.accent),
        paint("│", PALETTE.accent)
        + "  "
        + paint("P R O J E C T X", PALETTE.accent, bold=True)
        + " " * max(1, inner - 2 - len("P R O J E C T X"))
        + paint("│", PALETTE.accent),
        paint("│", PALETTE.accent)
        + "  "
        + dim(config.APP_SUBTITLE)
        + " " * max(1, inner - 2 - len(config.APP_SUBTITLE))
        + paint("│", PALETTE.accent),
        paint("│", PALETTE.accent)
        + " " * inner
        + paint("│", PALETTE.accent),
        paint("╰" + "─" * (box_width - 2) + "╯", PALETTE.accent),
    ]
    lines = [""] + ["  " + line for line in box] + ["  " + dim(summary), ""]
    sys.stdout.write("\n".join(lines) + "\n")


_EYE_OPEN = (
    "        ###%%%%%%###",
    "     ##%%#::::::::::#%%##",
    "   #%#::::::::::oooo::::::::::#%#",
    "  %#::::::::::o@@@@@o::::::::::#%",
    "  %#:::::::::oo.@@@@oo:::::::::#%",
    "  %#::::::::::o@@@@@o::::::::::#%",
    "   #%::::::::::oooo::::::::::%#",
    "     ##::::::::::::::##",
    "        ###%%%%%%###",
)

_EYE_HALF = (
    "     ##%%#::::::::::#%%##",
    "   #%#::::::::::oooo::::::::::#%#",
    "  %#::::::::::o@@@@@o::::::::::#%",
    "   #%::::::::::oooo::::::::::%#",
    "     ##::::::::::::::##",
)

_EYE_CLOSED = ("        ###%%%%%%###",)

_EYE_GLYPHS = {
    "#": "█",
    "%": "▓",
    ":": "░",
    "o": "▒",
    "@": "█",
    ".": "·",
}

_EYE_OUTLINE = (208, 188, 172)
_EYE_LID = (158, 128, 122)
_EYE_SCLERA = (108, 94, 92)
_EYE_PUPIL = (20, 9, 11)
_EYE_GLINT = (245, 235, 222)


def _centered_eye(mask: tuple[str, ...], total_rows: int = 9, width: int = 35) -> list[str]:
    rows = [row.center(width) for row in mask]
    pad = max(0, total_rows - len(rows))
    top = pad // 2
    bottom = pad - top
    return [" " * width] * top + rows + [" " * width] * bottom


def _eye_style(symbol: str, y: int, frame: int, scan_row: int) -> tuple[tuple[int, int, int], bool] | None:
    pulse = (230, 84, 90) if (frame // 10) % 2 == 0 else (198, 58, 70)
    if symbol == "@":
        return _EYE_PUPIL, False
    if symbol == ".":
        return _EYE_GLINT, True
    if symbol == "o":
        color = PALETTE.accent2 if y == scan_row and frame > 12 else pulse
        return color, False
    if symbol in ("#", "%"):
        if y == scan_row and frame > 12:
            return PALETTE.accent2, symbol == "#"
        return (_EYE_OUTLINE if symbol == "#" else _EYE_LID), symbol == "#"
    if symbol == ":":
        color = (150, 118, 110) if y == scan_row and frame > 12 else _EYE_SCLERA
        return color, False
    return _EYE_LID, False


def _render_eye_row(
    row: str,
    y: int,
    frame: int,
    scan_row: int,
) -> str:
    parts: list[str] = []
    run_color: tuple[int, int, int] | None = None
    run_bold = False
    run_text: list[str] = []

    def flush() -> None:
        nonlocal run_color, run_bold, run_text
        if run_text and run_color is not None:
            parts.append(paint("".join(run_text), run_color, bold=run_bold))
        run_text = []

    for symbol in row:
        if symbol == " ":
            flush()
            run_color = None
            parts.append(" ")
            continue
        glyph = _EYE_GLYPHS.get(symbol, " ")
        style = _eye_style(symbol, y, frame, scan_row)
        if style is None:
            flush()
            run_color = None
            parts.append(glyph)
            continue
        color, bold = style
        if run_color != color or run_bold != bold:
            flush()
            run_color = color
            run_bold = bold
        run_text.append(glyph)
    flush()
    return "".join(parts)


def loading_animation() -> None:
    """Mata ASCII crimson, terinspirasi video referensi; selesai otomatis."""
    if _NO_COLOR or not supports_ansi() or not interactive_terminal():
        return

    frames = 60
    bar_width = 24
    statuses = (
        (0.00, "MEMBUKA MATA"),
        (0.22, "MEMINDAI KATALOG"),
        (0.52, "MEMERIKSA IZIN"),
        (0.82, "MENYIAPKAN MENU"),
    )

    hide_cursor()
    sys.stdout.write("\n" * 11)
    sys.stdout.flush()
    try:
        for frame in range(frames + 1):
            progress = frame / frames
            if progress < 0.09:
                mask = _EYE_CLOSED
            elif progress < 0.23:
                mask = _EYE_HALF
            else:
                mask = _EYE_OPEN

            eye_rows = _centered_eye(mask)
            scan_row = (frame // 3) % 9 if frame > 12 else -1
            status = statuses[0][1]
            for threshold, label in statuses:
                if progress >= threshold:
                    status = label

            filled = int(progress * bar_width)
            bar = ""
            if filled:
                bar += paint("█" * filled, PALETTE.accent, bold=True)
            if filled < bar_width:
                bar += dim("░" * (bar_width - filled))
            percent = f"{int(progress * 100):3d}%"
            status_line = (
                "  "
                + paint("PROJECTX", PALETTE.accent, bold=True)
                + "  "
                + dim("//")
                + "  "
                + paint(status.ljust(18), PALETTE.text)
                + "  "
                + bar
                + "  "
                + paint(percent, PALETTE.accent, bold=True)
            )

            sys.stdout.write("\x1b[11A")
            for y, row in enumerate(eye_rows):
                line = "  " + _render_eye_row(row, y, frame, scan_row)
                sys.stdout.write("\x1b[2K" + line + "\n")
            sys.stdout.write("\x1b[2K\n")
            sys.stdout.write("\x1b[2K" + status_line + "\n")
            sys.stdout.flush()
            time.sleep(0.03)
    finally:
        show_cursor()
    sys.stdout.write("\n")
    sys.stdout.flush()


def warning_box(title: str, lines: list[str]) -> None:
    width, _ = terminal_size()
    box_width = min(width - 4, 86)
    print()
    title_bar = "╭─ " + title + " " + "─" * max(0, box_width - len(title) - 5) + "╮"
    print("  " + paint(title_bar, PALETTE.warn))
    for raw in lines:
        for chunk in textwrap.wrap(raw, width=box_width - 5) or [""]:
            print(
                "  "
                + paint("│", PALETTE.warn)
                + " "
                + chunk.ljust(box_width - 3)
                + paint("│", PALETTE.warn)
            )
    print("  " + paint("╰" + "─" * (box_width - 2) + "╯", PALETTE.warn))


def startup_warnings(warnings: list[str], ram_gb: float) -> None:
    if not warnings:
        return
    clear_screen()
    banner(True, ram_gb)
    warning_box("CATATAN KATALOG", warnings)
    print()
    input("  Tekan Enter untuk melanjutkan...")


@dataclass
class MenuRow:
    header_title: str = ""
    header_subtitle: str = ""
    action: Action | None = None


def _build_rows(catalog: Catalog) -> list[MenuRow]:
    rows: list[MenuRow] = []
    for section in catalog.sections:
        rows.append(MenuRow(header_title=section.title, header_subtitle=section.subtitle))
        for action in section.actions:
            rows.append(MenuRow(action=action))
    return rows


def _section_stats(rows: list[MenuRow], checked: set[str]) -> dict[str, tuple[int, int]]:
    stats: dict[str, tuple[int, int]] = {}
    current = ""
    for row in rows:
        if row.header_title:
            current = row.header_title
            stats[current] = (0, 0)
        elif row.action and row.action.enabled:
            selected, total = stats[current]
            stats[current] = (selected + (1 if row.action.key in checked else 0), total + 1)
    return stats


def _summary_for(action: Action) -> str:
    return action.description


def select_actions(catalog: Catalog, admin: bool, ram_gb: float) -> list[Action] | None:
    """Menu checkbox. Mengembalikan aksi terpilih atau None bila keluar."""
    rows = _build_rows(catalog)
    selectable = [index for index, row in enumerate(rows) if row.action and row.action.enabled]
    if not selectable:
        return []

    checked: set[str] = set()
    cursor = selectable[0]
    top = 0
    message = ""

    hide_cursor()
    try:
        while True:
            width, height = terminal_size()
            width = min(width, 104)
            available = max(4, height - 12)
            if cursor < top:
                top = cursor
            elif cursor >= top + available:
                top = cursor - available + 1
            top = max(0, min(top, max(0, len(rows) - available)))

            stats = _section_stats(rows, checked)
            lines: list[str] = []
            lines.append("")
            lines.append("  " + brand_line("ADMIN" if admin else "BUKAN ADMIN"))
            lines.append("  " + dim("─" * (width - 4)))
            lines.append("")

            visible = rows[top : top + available]
            for offset, row in enumerate(visible):
                index = top + offset
                if row.header_title:
                    selected, total = stats.get(row.header_title, (0, 0))
                    left = f"  ── {row.header_title} "
                    subtitle = f" {row.header_subtitle} "
                    right = f" {selected}/{total} "
                    fill = max(0, width - 5 - len(left) - len(subtitle) - len(right))
                    lines.append(
                        "  "
                        + paint("── " + row.header_title + " ", PALETTE.accent, bold=True)
                        + dim(subtitle)
                        + dim("─" * fill)
                        + dim(right)
                    )
                    continue

                action = row.action
                if action is None:
                    continue
                is_cursor = index == cursor
                marker = "▸" if is_cursor else " "
                if not action.enabled:
                    badge = paint("[!]", PALETTE.error)
                    text = dim(f"{action.label}  (tidak dapat dipakai)")
                    lines.append(f"  {marker} {badge} {text}")
                    continue

                box = paint("[x]", PALETTE.ok, bold=True) if action.key in checked else dim("[ ]")
                label = paint(action.label, PALETTE.text, bold=is_cursor) if is_cursor else action.label
                prefix = paint("▸", PALETTE.accent, bold=True) if is_cursor else " "
                lines.append(f"  {prefix} {box} {label}")

            if len(rows) > available:
                page = f"{top + 1}-{min(len(rows), top + available)}/{len(rows)}"
                lines.append("  " + dim(f"baris {page}  ·  scroll mengikuti kursor"))

            current = rows[cursor].action if 0 <= cursor < len(rows) else None
            description = _summary_for(current) if current else ""
            lines.append("")
            if description:
                wrapped = textwrap.wrap(description, width=max(30, width - 8))[:2]
                for chunk in wrapped:
                    lines.append("  " + dim("↳ " + chunk))
                if len(wrapped) < 2:
                    lines.append("")
            else:
                lines.append("")

            lines.append("  " + dim("─" * (width - 4)))
            count = len(checked)
            status = paint(f"{count} item dicentang", PALETTE.ok if count else PALETTE.muted)
            hint = "↑↓ navigasi   SPASI centang   ENTER ringkasan   Q keluar"
            lines.append("  " + hint)
            if message:
                lines.append("  " + paint(message, PALETTE.warn))
            else:
                lines.append("  " + status + dim("  ·  tidak ada yang dijalankan tanpa centang"))

            clear_screen()
            sys.stdout.write("\n".join(lines) + "\n")
            sys.stdout.flush()
            message = ""

            key = msvcrt.getwch()
            if key in ("\x00", "\xe0"):
                key = msvcrt.getwch()
                if key == "H":
                    cursor = _move(rows, cursor, -1)
                elif key == "P":
                    cursor = _move(rows, cursor, 1)
                continue
            if key == " ":
                action = rows[cursor].action
                if action and action.enabled:
                    if action.key in checked:
                        checked.remove(action.key)
                    else:
                        checked.add(action.key)
                continue
            if key in ("\r", "\n"):
                if not checked:
                    message = "Pilih minimal satu item dengan SPASI."
                    continue
                return [
                    rows[index].action
                    for index in range(len(rows))
                    if rows[index].action and rows[index].action.key in checked
                ]
            if key.lower() == "q":
                if checked:
                    show_cursor()
                    clear_screen()
                    answer = input("  Keluar tanpa menerapkan perubahan? [y/N] ").strip().lower()
                    if answer not in ("y", "ya"):
                        hide_cursor()
                        continue
                return None
    finally:
        show_cursor()


def _move(rows: list[MenuRow], cursor: int, direction: int) -> int:
    index = cursor
    for _ in range(len(rows)):
        index = (index + direction) % len(rows)
        row = rows[index]
        if row.action and row.action.enabled:
            return index
    return cursor


def choose_ram(catalog: Catalog) -> list[Action]:
    """Peringatan + pemilihan kapasitas RAM. Mengembalikan aksi file terpilih."""
    capacities = sorted(catalog.ram_capacities)
    if not capacities:
        return []
    detected = catalog.detected_ram_gb
    default_capacity = nearest_capacity(detected, capacities)

    while True:
        clear_screen()
        banner(True, detected)
        warning_box(
            "PERINGATAN — FILE SENSITIF RAM",
            [
                "File di folder ini dituning untuk kapasitas RAM tertentu. Salah pilih "
                "kapasitas dapat membuat sistem tidak stabil.",
                "ProjectX tidak menerapkan file RAM secara otomatis. Pilih kapasitas "
                "perangkat ini secara manual; hanya file yang cocok yang akan dipakai.",
            ],
        )
        print()
        if detected > 0:
            if default_capacity:
                print(
                    "  RAM terdeteksi: "
                    + paint(f"{detected:.1f} GB", PALETTE.accent, bold=True)
                    + dim(f"  (cocok dengan file {default_capacity} GB)")
                )
            else:
                print(
                    "  RAM terdeteksi: "
                    + paint(f"{detected:.1f} GB", PALETTE.accent, bold=True)
                    + dim("  (tidak ada file yang cocok persis)")
                )
        else:
            print("  RAM tidak dapat dideteksi otomatis.")
        print()
        print("  Pilih kapasitas RAM:")
        for index, capacity in enumerate(capacities, start=1):
            files = catalog.ram_capacities[capacity]
            names = ", ".join(path.name for path in files)
            mark = paint(" ← terdeteksi", PALETTE.ok) if capacity == default_capacity else ""
            print(
                f"   {index:>2}. "
                + paint(f"{capacity:>3} GB", PALETTE.text, bold=True)
                + dim(f"  → {names}")
                + mark
            )
        print()
        if default_capacity:
            print(dim("   Enter = pilih kapasitas terdeteksi · Q = batalkan"))
        else:
            print(dim("   Q = batalkan"))
        print()
        try:
            raw = input("  Nomor pilihan: ").strip()
        except (EOFError, KeyboardInterrupt):
            return []

        if raw.lower() in ("q", "quit", "batal"):
            return []
        if not raw:
            if default_capacity:
                capacity = default_capacity
            else:
                continue
        elif raw.isdigit() and 1 <= int(raw) <= len(capacities):
            capacity = capacities[int(raw) - 1]
        else:
            continue

        actions = ram_actions_for(capacity, catalog)
        if not actions:
            continue
        valid = [action for action in actions if action.enabled]
        if not valid:
            warning_box(
                "FILE TIDAK VALID",
                [f"File untuk {capacity} GB tidak dapat dibaca. Pilih kapasitas lain."],
            )
            input("  Tekan Enter...")
            continue
        print()
        print("  File yang akan dipakai:")
        for action in valid:
            print("   " + paint("•", PALETTE.accent) + f" {action.path.name if action.path else action.label}")
        print()
        input("  Enter untuk memakai file ini...")
        return valid


def show_summary(
    plan: list[Action],
    ram_gb: float,
    backup_key_count: int,
    needs_registry: bool,
    needs_explorer: bool,
    needs_reboot: bool,
) -> bool:
    clear_screen()
    banner(True, ram_gb)
    width, _ = terminal_size()
    width = min(width, 96)
    print("  " + paint("RINGKASAN EKSEKUSI", PALETTE.accent, bold=True))
    print("  " + dim("─" * (width - 4)))
    print()

    for title, items in selection_summary(plan):
        print("  " + paint(title, PALETTE.text, bold=True) + dim(f"  ({len(items)})"))
        for item in items:
            wrapped = textwrap.wrap(item, width=width - 8)
            for index, chunk in enumerate(wrapped):
                prefix = "   • " if index == 0 else "     "
                print("  " + prefix + chunk)
        print()

    print("  " + dim("─" * (width - 4)))
    if any(action.section == "ram" for action in plan):
        print(
            "  "
            + paint("Peringatan RAM", PALETTE.warn)
            + ": file dipilih manual; pastikan kapasitasnya sesuai perangkat."
        )
    if needs_registry:
        print(
            "  "
            + paint("Backup registry", PALETTE.ok)
            + f": otomatis, {backup_key_count} kunci sebelum perubahan."
        )
    else:
        print("  " + dim("Tidak ada perubahan registry langsung."))
    if needs_explorer:
        print("  " + paint("Explorer", PALETTE.warn) + ": akan di-restart setelah tweak.")
    if needs_reboot:
        print("  " + paint("Restart Windows", PALETTE.warn) + ": diperlukan agar tweak ini aktif.")
    print("  " + dim("File .reg diimpor setelah backup selesai. Aplikasi memakai winget."))
    print()
    print("  " + paint("Ketik YA untuk mengeksekusi, atau N untuk membatalkan.", PALETTE.warn, bold=True))
    try:
        answer = input("  Konfirmasi: ").strip().upper()
    except (EOFError, KeyboardInterrupt):
        return False
    return answer == "YA"


def step_start(index: int, total: int, label: str) -> None:
    prefix = f"  [{index:>2}/{total}] "
    print(prefix + paint(label, PALETTE.text) + dim(" ..."))


def step_result(ok: bool, detail: str = "") -> None:
    status = paint("OK", PALETTE.ok, bold=True) if ok else paint("GAGAL", PALETTE.error, bold=True)
    suffix = ""
    if detail:
        first = detail.strip().splitlines()[0] if detail.strip() else ""
        if first:
            suffix = dim("  " + first[:120])
    print("         " + status + suffix)


def print_results(
    results: list[tuple[Action, bool, str]],
    backup_dir: str,
    log_path: str,
    needs_reboot: bool,
    explorer_restarted: bool,
) -> None:
    clear_screen()
    width, _ = terminal_size()
    width = min(width, 96)
    print()
    print("  " + paint("HASIL EKSEKUSI", PALETTE.accent, bold=True))
    print("  " + dim("─" * (width - 4)))
    print()
    for action, ok, detail in results:
        status = paint("OK   ", PALETTE.ok, bold=True) if ok else paint("GAGAL", PALETTE.error, bold=True)
        print(f"  {status}  {action.label}")
        if not ok and detail:
            for line in detail.strip().splitlines()[:3]:
                print("         " + dim(line[:width - 10]))
    success = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - success
    print()
    print(
        "  "
        + paint(f"{success} berhasil", PALETTE.ok, bold=True)
        + dim("  ·  ")
        + paint(f"{failed} gagal", PALETTE.error if failed else PALETTE.muted, bold=False)
    )
    print()
    if backup_dir:
        print("  Backup registry : " + backup_dir)
    print("  Log lengkap     : " + log_path)
    if explorer_restarted:
        print("  Explorer        : sudah di-restart")
    if needs_reboot:
        print("  " + paint("Restart Windows diperlukan agar semua tweak aktif.", PALETTE.warn))
    print()
    input("  Tekan Enter untuk menutup ProjectX...")


def confirmation_prompt(text: str) -> bool:
    try:
        return input(text).strip().lower() in ("y", "ya")
    except (EOFError, KeyboardInterrupt):
        return False
