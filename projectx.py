# ProjectX - titik masuk.
# Jalankan dari PowerShell Administrator: python projectx.py

from __future__ import annotations

import os
import sys
from pathlib import Path

if sys.version_info < (3, 10):
    print("ProjectX membutuhkan Python 3.10 atau lebih baru.")
    print("Versi saat ini:", sys.version.split()[0])
    raise SystemExit(1)

if os.name != "nt":
    print("ProjectX hanya berjalan di Windows.")
    raise SystemExit(1)

# Pastikan folder proyek ada di sys.path, termasuk saat memakai Python portabel
# yang memiliki file _pth dan tidak menambahkan folder skrip secara otomatis.
PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

from projectx import config, ui
from projectx.actions import (
    build_catalog,
    collect_backup_keys,
    expand_plan,
    plan_needs_explorer_restart,
    plan_needs_reboot,
    plan_needs_registry,
)
from projectx.runner import execute_plan
from projectx.system import (
    clear_screen,
    enable_terminal,
    hide_cursor,
    interactive_terminal,
    is_admin,
    pause,
    relaunch_as_admin,
    show_cursor,
    total_ram_gb,
)


def check_catalog(verbose: bool = False) -> int:
    """Validasi katalog tanpa menu interaktif atau hak Administrator."""
    catalog = build_catalog()
    print(f"{config.APP_NAME} {config.APP_VERSION} - pemeriksaan katalog")
    print(f"Folder katalog: {config.CATALOG_DIR}")
    total = 0
    kinds: dict[str, int] = {}
    risks = 0
    seen: dict[str, str] = {}
    duplicates: list[str] = []
    empty_desc = 0
    for section in catalog.sections:
        enabled = [action for action in section.actions if action.enabled]
        print(f"  {section.title:28} {len(enabled):>4} item  ({section.subtitle})")
        total += len(enabled)
        for action in section.actions:
            kinds[action.kind] = kinds.get(action.kind, 0) + 1
            if action.risk == "high":
                risks += 1
            if not action.description.strip():
                empty_desc += 1
            if action.key in seen:
                duplicates.append(action.key)
            else:
                seen[action.key] = action.label
            if verbose:
                print(f"    [{action.kind:12}] {action.key:48} {action.label}")
    print(f"  {'TOTAL':28} {total:>4} item")
    print("  Jenis aksi:", ", ".join(f"{key}={value}" for key, value in sorted(kinds.items())))
    print(f"  Risiko tinggi: {risks}; deskripsi kosong: {empty_desc}")
    if duplicates:
        print("  KUNCI GANDA:", ", ".join(duplicates))
    if catalog.warnings:
        print("  Peringatan katalog:")
        for warning in catalog.warnings:
            print("   - " + warning)
    license_path = config.CATALOG_DIR / "LICENSE-winutil.txt"
    license_ok = license_path.is_file()
    print(f"  Notice lisensi katalog: {'ada' if license_ok else 'TIDAK ADA'}")
    return 0 if not duplicates and not empty_desc and license_ok else 1


def _parse_flags() -> tuple[bool, bool]:
    args = {item.lower() for item in sys.argv[1:]}
    if "--help" in args or "-h" in args:
        print("Penggunaan: python projectx.py [--check] [--list]")
        print("  --check  periksa katalog tanpa membuka menu")
        print("  --list   tampilkan seluruh item katalog saat --check")
        raise SystemExit(0)
    return "--check" in args, "--list" in args


def main() -> int:
    check, verbose = _parse_flags()
    if check:
        return check_catalog(verbose)

    if not enable_terminal():
        print("Terminal ini tidak mendukung mode ANSI/VT yang dibutuhkan ProjectX.")
        print("Gunakan Windows Terminal atau PowerShell 7 di Windows 10/11.")
        return 1
    if not interactive_terminal():
        print("Jalankan ProjectX dari sesi PowerShell interaktif, bukan dari pipe.")
        return 1

    ram_gb = total_ram_gb()
    clear_screen()
    ui.banner(is_admin(), ram_gb)

    if not is_admin():
        print("  " + ui.paint("HAK AKSES DIBUTUHKAN", ui.PALETTE.warn, bold=True))
        print("  ProjectX harus berjalan sebagai Administrator untuk mengubah registry HKLM.")
        print()
        try:
            answer = input("  Jalankan ulang dengan UAC sekarang? [Y/n] ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            answer = "n"

        if answer in ("", "y", "ya"):
            print()
            print("  Membuka prompt UAC...")
            if relaunch_as_admin(Path(__file__).resolve()):
                return 0
            print("  UAC dibatalkan atau gagal dibuka. Tidak ada perubahan yang dijalankan.")
        else:
            print()
            print("  Jalankan PowerShell sebagai Administrator, lalu ulangi:")
            print("    cd " + str(Path(__file__).resolve().parent))
            print("    python projectx.py")
        pause("  Tekan Enter untuk keluar...")
        return 1

    ui.loading_animation()
    catalog = build_catalog()
    ui.startup_warnings(catalog.warnings, ram_gb)

    selected = ui.select_actions(catalog, True, ram_gb)
    if selected is None:
        clear_screen()
        print("  Dibatalkan. Tidak ada perubahan yang dijalankan.")
        return 0
    if not selected:
        clear_screen()
        print("  Tidak ada item yang dipilih.")
        return 0

    ram_selected = any(action.kind == "ram_selector" for action in selected)
    ram_actions = ui.choose_ram(catalog) if ram_selected else []
    plan = expand_plan(selected, ram_actions, catalog)
    if not plan:
        clear_screen()
        print("  Tidak ada aksi yang bisa dijalankan. Pilihan RAM dibatalkan.")
        pause("  Tekan Enter untuk keluar...")
        return 0

    backup_keys = collect_backup_keys(plan)
    needs_registry = plan_needs_registry(plan)
    needs_explorer = plan_needs_explorer_restart(plan)
    needs_reboot = plan_needs_reboot(plan)
    if not ui.show_summary(
        plan,
        ram_gb,
        backup_key_count=len(backup_keys),
        needs_registry=needs_registry,
        needs_explorer=needs_explorer,
        needs_reboot=needs_reboot,
    ):
        clear_screen()
        print("  Dibatalkan. Tidak ada perubahan yang dijalankan.")
        return 0

    clear_screen()
    ui.banner(True, ram_gb)
    print("  " + ui.paint("EKSEKUSI", ui.PALETTE.accent, bold=True))
    print("  " + ui.dim("Backup registry dibuat sebelum perubahan pertama."))
    print()

    outcome = execute_plan(plan)
    if outcome.aborted:
        clear_screen()
        print()
        ui.warning_box("EKSEKUSI DIHENTIKAN", [outcome.aborted_reason])
        print()
        print("  Log: " + outcome.log_path)
        pause("  Tekan Enter untuk menutup ProjectX...")
        return 1

    ui.print_results(
        outcome.results,
        outcome.backup_dir,
        outcome.log_path,
        needs_reboot=outcome.needs_reboot,
        explorer_restarted=outcome.explorer_restarted,
    )
    return 0


if __name__ == "__main__":
    hide_cursor()
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        show_cursor()
        clear_screen()
        print("  Dihentikan oleh pengguna. Periksa log dan backup registry.")
        raise SystemExit(130)
    except Exception as exc:
        show_cursor()
        clear_screen()
        print("  Terjadi kesalahan tak terduga:", exc)
        import traceback

        traceback.print_exc()
        pause("  Tekan Enter untuk keluar...")
        raise SystemExit(1)
    finally:
        show_cursor()
