# ProjectX - eksekusi rencana: backup lebih dulu, lalu jalankan aksi satu per satu.

from __future__ import annotations

import time
import traceback
from dataclasses import dataclass, field
from pathlib import Path

from . import config, registry, ui
from .actions import (
    Action,
    collect_backup_keys,
    plan_needs_explorer_restart,
    plan_needs_reboot,
    plan_needs_registry,
)
from .system import run_command, run_powershell


class Logger:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = path.open("w", encoding="utf-8")

    def write(self, text: str = "") -> None:
        self._handle.write(text + "\n")
        self._handle.flush()

    def close(self) -> None:
        try:
            self._handle.close()
        except Exception:
            pass


@dataclass
class RunOutcome:
    results: list[tuple[Action, bool, str]] = field(default_factory=list)
    backup_dir: str = ""
    log_path: str = ""
    aborted: bool = False
    aborted_reason: str = ""
    explorer_restarted: bool = False
    needs_reboot: bool = False


def _log_output(logger: Logger, title: str, result) -> None:
    logger.write(f"--- {title} (exit={result.code}, ok={result.ok}) ---")
    output = result.output.strip()
    if output:
        logger.write(output[:200_000])
    logger.write("")


def _run_winget(action: Action, logger: Logger):
    probe = run_command(["where.exe", "winget"], timeout=30)
    if not probe.ok:
        return False, "winget tidak ditemukan. Instal App Installer dari Microsoft Store."
    command = [
        "winget.exe",
        "install",
        "--id",
        action.winget_id,
        "--exact",
        "--silent",
        "--accept-package-agreements",
        "--accept-source-agreements",
        "--disable-interactivity",
    ]
    logger.write("$ " + " ".join(command))
    result = run_command(command, timeout=action.timeout)
    _log_output(logger, "winget " + action.winget_id, result)
    if not result.ok:
        lowered = result.output.lower()
        if "already installed" in lowered or "sudah terpasang" in lowered:
            return True, result.output
    return result.ok, result.output


def _service_script(action: Action) -> str:
    lines = ["$ErrorActionPreference = 'Stop'"]
    for service in action.services:
        name = service.name.replace("'", "''")
        startup = service.startup.replace("'", "''")
        original = service.original.replace("'", "''")
        lines.append(f"$svc = Get-Service -Name '{name}' -ErrorAction SilentlyContinue")
        lines.append("if ($svc) {")
        if original:
            lines.append(f"  if ([string]$svc.StartType -eq '{original}') {{")
            lines.append(f"    Set-Service -Name '{name}' -StartupType {startup} -ErrorAction Stop")
            if startup.lower() == "disabled":
                lines.append(
                    f"    Stop-Service -Name '{name}' -Force -ErrorAction SilentlyContinue"
                )
            lines.append("  } else {")
            lines.append(
                f"    Write-Host \"Layanan {name} tidak diubah karena startup-nya bukan {original}.\""
            )
            lines.append("  }")
        else:
            lines.append(f"  Set-Service -Name '{name}' -StartupType {startup} -ErrorAction Stop")
            if startup.lower() == "disabled":
                lines.append(
                    f"  Stop-Service -Name '{name}' -Force -ErrorAction SilentlyContinue"
                )
        lines.append("}")
    return "\n".join(lines)


def _run_winutil(action: Action, logger: Logger):
    script_parts: list[str] = []
    if action.services:
        service_script = _service_script(action)
        script_parts.append(service_script)
        logger.write("layanan: " + ", ".join(
            f"{svc.name}->{svc.startup}" for svc in action.services
        ))

    for item in action.registry:
        verb = "hapus" if item.remove else f"{item.value!r} ({item.vtype})"
        logger.write(f"registry: {item.full_key} :: {item.name} = {verb}")
        try:
            registry.set_registry_value(item)
        except Exception as exc:
            logger.write("GAGAL: " + repr(exc))
            return False, f"{item.full_key}\\{item.name}: {exc}"

    if action.powershell:
        script_parts.append(action.powershell)

    if script_parts:
        script = "\n\n".join(script_parts)
        logger.write("$ powershell " + script)
        result = run_powershell(script, timeout=action.timeout)
        _log_output(logger, "powershell", result)
        if not result.ok:
            return False, result.output or "Perintah PowerShell gagal."
    return True, ""


def _run_action(action: Action, logger: Logger):
    if action.kind == "winutil":
        return _run_winutil(action, logger)
    if action.kind == "regfile":
        if not action.path:
            return False, "Path file tidak tersedia."
        logger.write(f"$ reg import \"{action.path}\"")
        result = registry.apply_reg_file(action.path)
        _log_output(logger, "reg import " + action.path.name, result)
        return result.ok, result.output
    if action.kind == "winget":
        return _run_winget(action, logger)
    if action.kind in ("powershell", "feature", "appx", "panel"):
        logger.write("$ powershell " + action.powershell)
        result = run_powershell(action.powershell, timeout=action.timeout)
        _log_output(logger, action.kind, result)
        return result.ok, result.output
    if action.kind == "ram_selector":
        return False, "Aksi pemilih RAM tidak boleh dieksekusi langsung."
    if action.kind == "preset":
        return False, "Preset harus diperluas sebelum eksekusi."
    return False, f"Jenis aksi tidak dikenal: {action.kind}"


def execute_plan(plan: list[Action]) -> RunOutcome:
    stamp = time.strftime("%Y%m%d_%H%M%S")
    log_path = config.LOG_DIR / f"projectx_{stamp}.log"
    counter = 1
    while log_path.exists():
        counter += 1
        log_path = config.LOG_DIR / f"projectx_{stamp}_{counter}.log"

    logger = Logger(log_path)
    outcome = RunOutcome(log_path=str(log_path))
    outcome.needs_reboot = plan_needs_reboot(plan)

    try:
        logger.write("ProjectX " + config.APP_VERSION)
        logger.write("Waktu: " + time.strftime("%Y-%m-%d %H:%M:%S"))
        logger.write("")
        logger.write("RENCANA:")
        for action in plan:
            logger.write(f"- [{action.kind}] {action.label}")
            if action.path:
                logger.write(f"  file: {action.path}")
        logger.write("")

        needs_registry = plan_needs_registry(plan)
        if needs_registry:
            keys = collect_backup_keys(plan)
            logger.write(f"BACKUP: {len(keys)} kunci")
            ui.step_start(0, len(plan), "Membuat backup registry")
            backup = registry.backup_keys(keys, config.BACKUP_DIR)
            if backup.directory:
                outcome.backup_dir = str(backup.directory)
            if not backup.ok:
                logger.write("BACKUP GAGAL:")
                for failure in backup.failures:
                    logger.write("  " + failure)
                outcome.aborted = True
                outcome.aborted_reason = (
                    "Backup registry gagal; tidak ada perubahan yang dijalankan. "
                    "Periksa hak akses dan coba lagi."
                )
                ui.step_result(False, outcome.aborted_reason)
                return outcome
            logger.write(f"Backup dibuat: {backup.directory}")
            logger.write(f"Kunci diekspor: {backup.exported}; tidak ada: {backup.absent}")
            ui.step_result(True, f"{backup.exported} kunci diekspor")
            logger.write("")

        explorer_needed = plan_needs_explorer_restart(plan)

        total = len(plan)
        for index, action in enumerate(plan, start=1):
            ui.step_start(index, total, action.label)
            logger.write(f"[{index}/{total}] {action.label} ({action.kind})")
            started = time.monotonic()
            try:
                ok, detail = _run_action(action, logger)
            except Exception:
                ok, detail = False, traceback.format_exc()
                logger.write("EXCEPTION:\n" + detail)
            duration = time.monotonic() - started
            logger.write(f"HASIL: {'OK' if ok else 'GAGAL'} ({duration:.1f}s)")
            logger.write("")
            outcome.results.append((action, ok, detail))
            ui.step_result(ok, detail)

        # Jalankan restart Explorer bila ada aksi yang memintanya, termasuk
        # saat aksi tersebut gagal setelah mematikan Explorer (mis. OneDrive).
        if explorer_needed:
            ui.step_start(total, total, "Restart Explorer")
            result = run_powershell(
                "Stop-Process -Name explorer -Force -ErrorAction SilentlyContinue; "
                "Start-Sleep -Seconds 2; "
                "if (-not (Get-Process -Name explorer -ErrorAction SilentlyContinue)) "
                "{ Start-Process explorer.exe }",
                timeout=120,
            )
            _log_output(logger, "restart explorer", result)
            if result.ok:
                outcome.explorer_restarted = True
                ui.step_result(True, "taskbar dimuat ulang")
            else:
                ui.step_result(False, result.output or "Gagal me-restart Explorer")

        return outcome
    finally:
        logger.close()
