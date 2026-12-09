# ProjectX - konfigurasi pusat
# Semua path dapat diubah di satu tempat ini.

from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "ProjectX"
APP_VERSION = "2.0.0"
APP_SUBTITLE = "Windows Control Center"

# Root proyek: folder yang berisi projectx.py
BASE_DIR = Path(__file__).resolve().parent.parent

# Katalog utama (tweak, aplikasi, fitur, AppX, preset, DNS).
CATALOG_DIR = BASE_DIR / "assets" / "catalog"

# Bahan registry bawaan. Tidak perlu folder Downloads milik pembuat.
# Bisa diarahkan ke folder lain lewat environment variable.
_REG_OVERRIDE = os.environ.get("PROJECTX_REG_DIR")
_RAM_OVERRIDE = os.environ.get("PROJECTX_RAM_DIR")

CUSTOM_REG_DIR = (
    Path(_REG_OVERRIDE).expanduser() if _REG_OVERRIDE else BASE_DIR / "assets" / "registry"
)

# Folder tweak RAM: sensitif terhadap kapasitas RAM perangkat.
RAM_REG_DIR = (
    Path(_RAM_OVERRIDE).expanduser() if _RAM_OVERRIDE else BASE_DIR / "assets" / "ram"
)

# Output runtime. Saat dipasang lewat pasang_projectx.ps1, PROJECTX_DATA_DIR
# diarahkan ke %LOCALAPPDATA%\ProjectX\data agar backup tidak hilang saat update.
_DATA_OVERRIDE = os.environ.get("PROJECTX_DATA_DIR")
DATA_DIR = Path(_DATA_OVERRIDE).expanduser() if _DATA_OVERRIDE else BASE_DIR
BACKUP_DIR = DATA_DIR / "backups"
LOG_DIR = DATA_DIR / "logs"

# Batas waktu perintah (detik). SFC/DISM butuh waktu lama.
DEFAULT_TIMEOUT = 900
HEAVY_TIMEOUT = 3600
