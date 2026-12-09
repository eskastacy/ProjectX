# ProjectX - antarmuka konsol: banner, animasi, menu checkbox, peringatan, ringkasan.

from __future__ import annotations

import msvcrt
import os
import sys
import textwrap
import time
from dataclasses import dataclass

from . import config
from .actions import (
    Action,
    Catalog,
    high_risk_actions,
    ram_actions_for,
    selection_summary,
)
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


def _build_section_rows(section) -> list[MenuRow]:
    rows: list[MenuRow] = []
    last_category = ""
    for action in section.actions:
        category = action.category or ""
        if category and category != last_category:
            if category.upper() != section.title.upper():
                rows.append(MenuRow(header_title=category))
            last_category = category
        elif not category:
            last_category = ""
        rows.append(MenuRow(action=action))
    return rows


def _filter_rows(rows: list[MenuRow], query: str) -> list[MenuRow]:
    if not query:
        return rows
    result: list[MenuRow] = []
    pending_header: MenuRow | None = None
    header_added = False
    for row in rows:
        if row.header_title:
            pending_header = row
            header_added = False
            continue
        if row.action and query in row.action.search:
            if pending_header and not header_added:
                result.append(pending_header)
                header_added = True
            result.append(row)
    return result


def _section_counts(catalog: Catalog, checked: set[str]) -> dict[str, tuple[int, int]]:
    stats: dict[str, tuple[int, int]] = {}
    for section in catalog.sections:
        total = sum(1 for action in section.actions if action.enabled)
        selected = sum(
            1 for action in section.actions if action.enabled and action.key in checked
        )
        stats[section.key] = (selected, total)
    return stats


def _selected_count(catalog: Catalog, checked: set[str]) -> int:
    return sum(
        1
        for section in catalog.sections
        for action in section.actions
        if action.enabled and action.key in checked
    )


def _first_selectable(rows: list[MenuRow]) -> int:
    for index, row in enumerate(rows):
        if row.action and row.action.enabled:
            return index
    return 0


def _ensure_selectable(rows: list[MenuRow], cursor: int) -> int:
    if not rows:
        return 0
    if 0 <= cursor < len(rows):
        row = rows[cursor]
        if row.action and row.action.enabled:
            return cursor
    return _first_selectable(rows)


def _move(rows: list[MenuRow], cursor: int, direction: int) -> int:
    if not rows:
        return 0
    index = cursor
    for _ in range(len(rows)):
        index = (index + direction) % len(rows)
        row = rows[index]
        if row.action and row.action.enabled:
            return index
    return cursor


def _read_key() -> str:
    key = msvcrt.getwch()
    if key in ("\x00", "\xe0"):
        code = msvcrt.getwch()
        return {
            "H": "UP",
            "P": "DOWN",
            "K": "LEFT",
            "M": "RIGHT",
            "G": "HOME",
            "O": "END",
            "I": "PGUP",
            "Q": "PGDOWN",
            "S": "DELETE",
        }.get(code, "")
    if key in ("\r", "\n"):
        return "ENTER"
    if key == " ":
        return "SPACE"
    if key == "\x1b":
        return "ESC"
    if key in ("\x08", "\x7f"):
        return "BACKSPACE"
    if key.startswith("CHAR:"):
        return "CHAR:" + key[5:].lower()
    return "CHAR:" + key


def _quit_confirm(checked: set[str]) -> bool:
    if not checked:
        return True
    show_cursor()
    clear_screen()
    try:
        answer = input("  Keluar tanpa menjalankan pilihan? [y/N] ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        answer = "n"
    finally:
        hide_cursor()
        print()
    return answer in ("y", "ya")


def _ask_search(current: str) -> str:
    show_cursor()
    clear_screen()
    try:
        hint = f" (sekarang: {current})" if current else ""
        answer = input(f"  Cari item{hint}\n  Kata kunci (kosong = tampilkan semua): ").strip()
    except (EOFError, KeyboardInterrupt):
        answer = current
    finally:
        hide_cursor()
    return answer


def _render_main(
    catalog: Catalog,
    checked: set[str],
    cursor: int,
    top: int,
    admin: bool,
    ram_gb: float,
    message: str,
) -> None:
    width, height = terminal_size()
    width = min(width, 104)
    rows = catalog.sections
    available = max(4, height - 12)
    # Jendela daftar kategori mengikuti kursor; top dari pemanggil hanya
    # menjadi titik awal, bukan state yang harus diperbarui di luar.
    top = 0
    if cursor >= available:
        top = cursor - available + 1
    top = max(0, min(top, max(0, len(rows) - available)))
    stats = _section_counts(catalog, checked)

    lines = [""]
    lines.append("  " + brand_line(f"{'ADMIN' if admin else 'BUKAN ADMIN'} · RAM {ram_gb:.1f} GB"))
    lines.append("  " + dim("─" * (width - 4)))
    lines.append("")
    lines.append("  " + paint("PILIH KATEGORI", PALETTE.accent, bold=True))
    lines.append("  " + dim("Centang item di dalam kategori; pilihan tetap tersimpan saat berpindah."))
    lines.append("")

    visible = rows[top : top + available]
    for offset, section in enumerate(visible):
        index = top + offset
        selected, total = stats.get(section.key, (0, 0))
        is_cursor = index == cursor
        prefix = paint("▸", PALETTE.accent, bold=True) if is_cursor else " "
        box = paint("[x]", PALETTE.ok, bold=True) if selected else dim("[ ]")
        title = paint(section.title, PALETTE.text, bold=is_cursor)
        count = paint(f"{selected:>3}/{total:<3}", PALETTE.ok if selected else PALETTE.muted)
        lines.append(f"  {prefix} {box} {title}  {count}  {dim(section.subtitle)}")

    if len(rows) > available:
        page = f"{top + 1}-{min(len(rows), top + available)}/{len(rows)}"
        lines.append("  " + dim(f"kategori {page}"))
    lines.append("")
    lines.append("  " + dim("─" * (width - 4)))
    total_selected = _selected_count(catalog, checked)
    status = paint(f"{total_selected} item dicentang", PALETTE.ok if total_selected else PALETTE.muted)
    lines.append("  " + status + dim("  ·  tidak ada yang dijalankan tanpa centang"))
    lines.append("  " + "↑↓ kategori   ENTER buka   R ringkasan & jalankan   Q keluar")
    if message:
        lines.append("  " + paint(message, PALETTE.warn))

    clear_screen()
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def _render_section(
    catalog: Catalog,
    section,
    rows: list[MenuRow],
    checked: set[str],
    cursor: int,
    top: int,
    admin: bool,
    ram_gb: float,
    filter_text: str,
    message: str,
) -> None:
    width, height = terminal_size()
    width = min(width, 104)
    available = max(4, height - 14)
    if cursor < top:
        top = cursor
    elif cursor >= top + available:
        top = cursor - available + 1
    top = max(0, min(top, max(0, len(rows) - available)))

    stats = _section_counts(catalog, checked)
    selected, total = stats.get(section.key, (0, 0))
    lines = [""]
    lines.append(
        "  "
        + brand_line(f"{selected}/{total} · total {_selected_count(catalog, checked)} dipilih")
    )
    lines.append("  " + dim("─" * (width - 4)))
    lines.append(
        "  "
        + paint(section.title, PALETTE.accent, bold=True)
        + dim("  ·  " + section.subtitle)
    )
    if filter_text:
        result_count = sum(1 for row in rows if row.action)
        lines.append(
            "  "
            + paint("CARI", PALETTE.warn, bold=True)
            + f": {filter_text!r}  "
            + dim(f"({result_count} hasil · ESC kembali · / untuk mengganti filter)")
        )
    lines.append("")

    visible = rows[top : top + available]
    for offset, row in enumerate(visible):
        index = top + offset
        if row.header_title:
            lines.append("  " + paint("── " + row.header_title + " ", PALETTE.accent))
            continue
        action = row.action
        if action is None:
            continue
        is_cursor = index == cursor
        prefix = paint("▸", PALETTE.accent, bold=True) if is_cursor else " "
        if not action.enabled:
            lines.append(f"  {prefix} {paint('[!]', PALETTE.error)} {dim(action.label + '  (tidak dapat dipakai)')}")
            continue
        box = paint("[x]", PALETTE.ok, bold=True) if action.key in checked else dim("[ ]")
        if action.risk == "high":
            badge = paint("[RISIKO]", PALETTE.error, bold=True)
            label = paint(action.label, PALETTE.warn, bold=is_cursor)
        else:
            badge = ""
            label = paint(action.label, PALETTE.text, bold=is_cursor) if is_cursor else action.label
        extra = f" {badge}" if badge else ""
        lines.append(f"  {prefix} {box}{extra} {label}")

    if len(rows) > available:
        page = f"{top + 1}-{min(len(rows), top + available)}/{len(rows)}"
        lines.append("  " + dim(f"baris {page}  ·  scroll mengikuti kursor"))
    if not rows:
        lines.append("  " + paint("Tidak ada item yang cocok.", PALETTE.warn))

    current = rows[cursor].action if 0 <= cursor < len(rows) else None
    description = current.description if current else ""
    lines.append("")
    wrapped: list[str] = []
    if description:
        wrapped = textwrap.wrap(description, width=max(30, width - 8))[:3]
        for chunk in wrapped:
            lines.append("  " + dim("↳ " + chunk))
    while len(wrapped) < 3:
        lines.append("")
        wrapped.append("")

    lines.append("  " + dim("─" * (width - 4)))
    selected_here = sum(
        1 for row in rows if row.action and row.action.enabled and row.action.key in checked
    )
    status = paint(f"{selected_here} di bagian ini", PALETTE.ok if selected_here else PALETTE.muted)
    lines.append("  " + status + dim(f"  ·  total {_selected_count(catalog, checked)} item"))
    lines.append(
        "  "
        + "↑↓ navigasi   SPASI centang   A centang semua   C kosongkan   / cari"
    )
    lines.append(
        "  "
        + "ESC kembali   [ dan ] pindah kategori   ENTER ringkasan   Q keluar"
    )
    if message:
        lines.append("  " + paint(message, PALETTE.warn))

    clear_screen()
    sys.stdout.write("\n".join(lines) + "\n")
    sys.stdout.flush()


def select_actions(catalog: Catalog, admin: bool, ram_gb: float) -> list[Action] | None:
    """Menu dua tingkat. Mengembalikan aksi terpilih atau None bila keluar."""
    if not any(action.enabled for section in catalog.sections for action in section.actions):
        return []

    checked: set[str] = set()
    mode = "main"
    section_index = 0
    cursor = 0
    top = 0
    filter_text = ""
    message = ""

    hide_cursor()
    try:
        while True:
            if mode == "main":
                _render_main(
                    catalog, checked, section_index, 0, admin, ram_gb, message
                )
                message = ""
                key = _read_key()
                if key == "UP":
                    section_index = (section_index - 1) % len(catalog.sections)
                elif key == "DOWN":
                    section_index = (section_index + 1) % len(catalog.sections)
                elif key in ("ENTER", "SPACE", "RIGHT"):
                    mode = "section"
                    cursor = _first_selectable(
                        _build_section_rows(catalog.sections[section_index])
                    )
                    top = 0
                    filter_text = ""
                    message = "SPASI untuk mencentang item."
                elif key == "CHAR:r":
                    if not checked:
                        message = "Pilih minimal satu item terlebih dahulu."
                        continue
                    return [
                        action
                        for section in catalog.sections
                        for action in section.actions
                        if action.enabled and action.key in checked
                    ]
                elif key == "CHAR:q":
                    if _quit_confirm(checked):
                        return None
                continue

            section = catalog.sections[section_index]
            base_rows = _build_section_rows(section)
            rows = _filter_rows(base_rows, filter_text.lower())
            if not rows and filter_text:
                # Biarkan pengguna melihat pesan lalu menghapus filter.
                rows = []
            cursor = _ensure_selectable(rows, min(cursor, max(0, len(rows) - 1)) if rows else 0)
            _render_section(
                catalog,
                section,
                rows,
                checked,
                cursor,
                top,
                admin,
                ram_gb,
                filter_text,
                message,
            )
            message = ""
            key = _read_key()

            if key == "UP":
                cursor = _move(rows, cursor, -1)
            elif key == "DOWN":
                cursor = _move(rows, cursor, 1)
            elif key == "HOME":
                cursor = _first_selectable(rows)
            elif key == "END":
                cursor = _move(rows, len(rows) - 1, -1)
            elif key == "PGUP":
                cursor = _move(rows, max(0, cursor - 10), -1)
            elif key == "PGDOWN":
                cursor = _move(rows, min(len(rows) - 1, cursor + 10), 1)
            elif key in ("ESC", "LEFT"):
                mode = "main"
                filter_text = ""
                message = ""
            elif key in ("CHAR:[", "CHAR:]"):
                section_index = (
                    section_index + (-1 if key == "CHAR:[" else 1)
                ) % len(catalog.sections)
                cursor = _first_selectable(
                    _build_section_rows(catalog.sections[section_index])
                )
                top = 0
                filter_text = ""
                message = ""
            elif key == "SPACE":
                action = rows[cursor].action if 0 <= cursor < len(rows) else None
                if action and action.enabled:
                    if action.key in checked:
                        checked.remove(action.key)
                    else:
                        checked.add(action.key)
            elif key == "CHAR:a":
                targets = [row.action for row in rows if row.action and row.action.enabled]
                for action in targets:
                    checked.add(action.key)
                message = f"{len(targets)} item di bagian ini dicentang."
            elif key == "CHAR:c":
                targets = [row.action for row in rows if row.action and row.action.enabled]
                for action in targets:
                    checked.discard(action.key)
                message = f"{len(targets)} item di bagian ini dikosongkan."
            elif key == "CHAR:/":
                filter_text = _ask_search(filter_text)
                filtered = _filter_rows(base_rows, filter_text.lower())
                cursor = _ensure_selectable(filtered, 0)
                top = 0
                message = "Filter diterapkan." if filter_text else "Filter dihapus."
            elif key in ("ENTER", "CHAR:r"):
                if not checked:
                    message = "Pilih minimal satu item dengan SPASI."
                    continue
                return [
                    action
                    for section_item in catalog.sections
                    for action in section_item.actions
                    if action.enabled and action.key in checked
                ]
            elif key == "CHAR:q":
                if _quit_confirm(checked):
                    return None
    finally:
        show_cursor()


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
    risky = high_risk_actions(plan)
    if risky:
        print(
            "  "
            + paint(f"PERHATIAN: {len(risky)} tindakan berisiko tinggi", PALETTE.error, bold=True)
        )
        for action in risky[:8]:
            print("   " + paint("•", PALETTE.error) + " " + action.label)
        if len(risky) > 8:
            print("   " + dim(f"… dan {len(risky) - 8} lainnya."))
        print()
    if len(plan) > 40:
        print(
            "  "
            + paint("Rencana besar", PALETTE.warn)
            + f": {len(plan)} item. Proses bisa memakan waktu lama; jangan tutup jendela."
        )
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
