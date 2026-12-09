# ProjectX - label dan penjelasan Bahasa Indonesia untuk katalog.
# ID mengikuti katalog asal agar mudah ditelusuri; teks tampilan sepenuhnya
# ditulis ulang dalam Bahasa Indonesia.

from __future__ import annotations

APP_CATEGORY_ORDER = (
    "Browsers",
    "Communications",
    "Development",
    "Document",
    "Games",
    "Microsoft Tools",
    "Multimedia Tools",
    "Pro Tools",
    "Selfhosted Tools",
    "Utilities",
)

APP_CATEGORY_TITLES = {
    "Browsers": "Peramban",
    "Communications": "Komunikasi",
    "Development": "Pengembangan",
    "Document": "Dokumen",
    "Games": "Permainan",
    "Microsoft Tools": "Alat Microsoft",
    "Multimedia Tools": "Multimedia",
    "Pro Tools": "Alat Profesional",
    "Selfhosted Tools": "Server Mandiri",
    "Utilities": "Utilitas",
}

TWEAK_LABELS: dict[str, tuple[str, str]] = {
    # Essential Tweaks
    "WPFTweaksActivity": (
        "Matikan riwayat aktivitas",
        "Hentikan publikasi dan unggahan riwayat aktivitas ke Microsoft. Clipboard history tetap aktif.",
    ),
    "WPFTweaksHiber": (
        "Matikan hibernasi",
        "Matikan hibernasi dan hapus hiberfil.sys untuk menghemat disk. Aktifkan lagi dengan: powercfg /hibernate on",
    ),
    "WPFTweaksWidget": (
        "Hapus Widgets",
        "Hentikan proses Widgets dan hapus paket WebExperience. Explorer dimuat ulang setelahnya.",
    ),
    "WPFTweaksRevertStartMenu": (
        "Kembalikan Start Menu klasik",
        "Aktifkan layout Start Menu versi Windows 10 pada Windows 11. Explorer perlu dimuat ulang.",
    ),
    "WPFTweaksDisableStoreSearch": (
        "Matikan saran pencarian Microsoft Store",
        "Cabut izin akses database Store agar rekomendasi pencarian tidak muncul.",
    ),
    "WPFTweaksLocation": (
        "Matikan pelacakan lokasi",
        "Nonaktifkan layanan lokasi dan kebijakan akses lokasi untuk perangkat ini.",
    ),
    "WPFTweaksServices": (
        "Atur layanan non-esensial",
        "Ubah CscService, DiagTrack, MapsBroker, StorSvc, dan SharedAccess ke Disabled/Manual sesuai katalog. Beberapa fitur Windows bisa ikut nonaktif.",
    ),
    "WPFTweaksConsumerFeatures": (
        "Matikan fitur konsumen",
        "Hentikan saran aplikasi, tips, dan konten promosi Windows.",
    ),
    "WPFTweaksTelemetry": (
        "Matikan telemetri",
        "Matikan telemetri, iklan bertarget, pengumpulan input, dan sample submission Defender. Sebagian data diagnostik dasar tetap dikirim.",
    ),
    "WPFTweaksDeliveryOptimization": (
        "Matikan Delivery Optimization",
        "Hentikan unduhan update peer-to-peer antar komputer. Update tetap diambil dari server Microsoft.",
    ),
    "WPFTweaksRestorePoint": (
        "Buat restore point",
        "Aktifkan System Restore bila perlu, lalu buat checkpoint sebelum perubahan besar. Berguna sebagai jaring pengaman.",
    ),
    "WPFTweaksEndTaskOnTaskbar": (
        "End Task dari taskbar",
        "Tambahkan opsi End Task pada klik kanan aplikasi di taskbar.",
    ),
    "WPFTweaksWPBT": (
        "Matikan WPBT",
        "Cegah firmware menjalankan binary Windows Platform Binary Table setiap boot.",
    ),
    "WPFTweaksPreventDeviceMetadataFromNetwork": (
        "Cegah aplikasi pendamping perangkat",
        "Cegah Windows mengunduh metadata perangkat dan aplikasi pendamping dari internet.",
    ),
    "WPFTweaksDiskCleanup": (
        "Jalankan Disk Cleanup",
        "Bersihkan file sementara dan komponen Windows lama memakai cleanmgr dan DISM ResetBase. Bisa memakan waktu.",
    ),
    "WPFTweaksDeleteTempFiles": (
        "Hapus file sementara",
        "Hapus isi %TEMP% dan C:\\Windows\\Temp. File yang sedang dipakai akan dilewati.",
    ),
    # Advanced Tweaks - CAUTION
    "WPFTweaksSvcHostSplitting": (
        "Matikan pemisahan svchost",
        "Set ambang SvcHostSplitThresholdInKB sesuai total RAM fisik agar layanan tidak dipecah ke banyak proses. "
        "Nilai lama dicetak di log untuk restore manual. Perlu restart.",
    ),
    "WPFTweaksBraveDebloat": (
        "Bersihkan Brave",
        "Nonaktifkan telemetri, crypto, rewards, dan fitur latar Brave. Hanya berpengaruh jika Brave terpasang.",
    ),
    "WPFTweaksDisableWarningForUnsignedRdp": (
        "Matikan peringatan RDP tidak bertanda tangan",
        "Hilangkan dialog peringatan saat menghubungkan RDP ke server dengan sertifikat tidak tepercaya.",
    ),
    "WPFTweaksEdgeDebloat": (
        "Bersihkan Microsoft Edge",
        "Nonaktifkan telemetri, pelacakan, dan fitur latar Edge. Hanya berpengaruh jika Edge terpasang.",
    ),
    "WPFTweaksRemoveEdge": (
        "Hapus Microsoft Edge",
        "Uninstall Edge sistem secara paksa. Berisiko: Edge bisa kembali lewat update Windows atau winget.",
    ),
    "WPFTweaksDisableBitLocker": (
        "Matikan BitLocker",
        "Dekripsi drive sistem. Proses lama dan berisiko; pastikan Anda punya cadangan dan kunci pemulihan.",
    ),
    "WPFTweaksUTC": (
        "Set waktu ke UTC",
        "Ubah zona waktu sistem ke UTC. Cocok untuk server, tidak cocok untuk pengguna biasa.",
    ),
    "WPFTweaksRemoveOneDrive": (
        "Hapus OneDrive",
        "Uninstall OneDrive dan bersihkan sisa folder. File di folder OneDrive dipertahankan.",
    ),
    "WPFTweaksRemoveHomeAndGallery": (
        "Matikan Home dan Gallery Explorer",
        "Sembunyikan bagian Home dan Gallery di File Explorer.",
    ),
    "WPFTweaksDisplay": (
        "Set efek visual ke performa",
        "Matikan animasi dan efek visual untuk performa maksimal. Tampilan Windows menjadi lebih polos.",
    ),
    "WPFTweaksReservedStorage": (
        "Matikan Reserved Storage",
        "Bebaskan ruang disk yang dicadangkan Windows untuk update.",
    ),
    "WPFTweaksWindowsAI": (
        "Matikan dan hapus Windows AI",
        "Hapus Copilot, Microsoft 365 Hub, dan Recall; nonaktifkan layanan AI jika ada. Perlu restart.",
    ),
    "WPFTweaksRazerBlock": (
        "Blokir auto-install Razer",
        "Cegah Razer Synapse terpasang otomatis lewat Windows Update.",
    ),
    "WPFTweaksLogiBlock": (
        "Blokir Logitech Download Assistant",
        "Cegah Logitech Download Assistant terpasang otomatis.",
    ),
    "WPFTweaksDisableNotifications": (
        "Matikan notifikasi sistem",
        "Sembunyikan notifikasi dan kalender di system tray.",
    ),
    "WPFTweaksBlockAdobeNet": (
        "Blokir jaringan Adobe",
        "Tambahkan daftar host Adobe ke file hosts lalu flush DNS. Butuh internet saat dijalankan.",
    ),
    "WPFTweaksRightClickMenu": (
        "Kembalikan menu klik kanan klasik",
        "Aktifkan menu konteks Windows 10. Explorer dimuat ulang setelahnya.",
    ),
    "WPFTweaksIPv46": (
        "Prioritaskan IPv4",
        "Ubah preferensi prefix policy agar IPv4 dipakai lebih dulu daripada IPv6.",
    ),
    "WPFTweaksTeredo": (
        "Matikan Teredo",
        "Nonaktifkan terowongan IPv6 Teredo.",
    ),
    "WPFTweaksDisableSearchIndexing": (
        "Matikan Windows Search Indexing",
        "Nonaktifkan layanan WSearch dan indeks pencarian. Pencarian file menjadi lebih lambat.",
    ),
    "WPFTweaksDisableIPv6": (
        "Matikan IPv6",
        "Nonaktifkan binding IPv6 pada semua adaptor. Beberapa layanan dan jaringan bisa terganggu.",
    ),
    "WPFTweaksDisableBGapps": (
        "Matikan aplikasi latar belakang",
        "Cabut izin aplikasi berjalan di latar belakang untuk akun ini.",
    ),
    "WPFTweaksDisableExplorerAutoDiscovery": (
        "Matikan auto-discovery folder",
        "Hapus cache tampilan Explorer agar folder tidak otomatis dikenali tipesnya. Login ulang atau restart diperlukan.",
    ),
    "WPFTweaksStorage": (
        "Matikan Storage Sense",
        "Cegah Windows menghapus file lama secara otomatis.",
    ),
    # Customize Preferences
    "WPFToggleDetailedBSoD": (
        "BSoD verbose",
        "Tampilkan detail tambahan saat blue screen.",
    ),
    "WPFToggleBatteryPercentage": (
        "Persentase baterai di tray",
        "Tampilkan angka persentase baterai di system tray.",
    ),
    "WPFToggleDarkMode": (
        "Tema gelap Windows",
        "Aktifkan tema gelap untuk aplikasi dan antarmuka Windows.",
    ),
    "WPFToggleShowExt": (
        "Tampilkan ekstensi file",
        "Tampilkan ekstensi di File Explorer. Explorer dimuat ulang.",
    ),
    "WPFToggleHiddenFiles": (
        "Tampilkan file tersembunyi",
        "Tampilkan file dan folder tersembunyi. Explorer dimuat ulang.",
    ),
    "WPFToggleVerboseLogon": (
        "Logon verbose",
        "Tampilkan status detail saat login, logoff, dan shutdown.",
    ),
    "WPFToggleNewOutlook": (
        "Aktifkan Outlook baru",
        "Aktifkan Outlook versi baru dan matikan migrasi otomatis.",
    ),
    "WPFToggleScrollbars": (
        "Scrollbar selalu tampil",
        "Sembunyikan perilaku scrollbar otomatis agar scrollbar selalu terlihat.",
    ),
    "WPFMultiplaneOverlay": (
        "Multiplane Overlay (MPO)",
        "Atur komposisi layer grafis. Nonaktifkan jika mengalami flicker atau masalah pada GPU.",
    ),
    "WPFToggleMouseAcceleration": (
        "Aktifkan akselerasi mouse",
        "Aktifkan akselerasi pointer. Untuk gaming, biasanya akselerasi justru dimatikan.",
    ),
    "WPFToggleNumLock": (
        "Num Lock saat startup",
        "Nyalakan Num Lock otomatis saat desktop muncul.",
    ),
    "WPFToggleWindowSnapping": (
        "Window snapping",
        "Aktifkan snap jendela ke tepi layar.",
    ),
    "WPFToggleStandbyFix": (
        "Konektivitas saat sleep S0",
        "Pertahankan koneksi jaringan saat Modern Standby.",
    ),
    "WPFToggleS3Sleep": (
        "Sleep S3",
        "Paksa mode sleep S3, bukan Modern Standby. Perlu restart dan dukungan firmware.",
    ),
    "WPFToggleHideSettingsHome": (
        "Tampilkan Home Settings",
        "Set SettingsPageVisibility='show:home', yaitu kebalikan dari menyembunyikan halaman Home. "
        "ProjectX tidak menyediakan undo; untuk menyembunyikan Home, ubah nilainya menjadi 'hide:home' secara manual.",
    ),
    "WPFToggleBingSearch": (
        "Aktifkan Bing di Start Menu",
        "Aktifkan saran pencarian web Bing saat mengetik di Start Menu.",
    ),
    "WPFToggleLoginBlur": (
        "Blur layar login",
        "Aktifkan efek acrylic blur di layar login.",
    ),
    "WPFToggleDisableLockscreen": (
        "Matikan lock screen",
        "Lewati layar lock dan langsung masuk ke login.",
    ),
    "WPFToggleStartMenuRecommendations": (
        "Rekomendasi Start Menu",
        "Tampilkan bagian rekomendasi di Start Menu. Explorer dimuat ulang; Windows Spotlight di lock screen juga bisa terdampak.",
    ),
    "WPFToggleStickyKeys": (
        "Sticky Keys",
        "Aktifkan Sticky Keys (Shift ditekan 5 kali).",
    ),
    "WPFToggleTaskbarAlignment": (
        "Ikon taskbar di tengah",
        "Pusatkan ikon taskbar seperti Windows 11 default. Explorer dimuat ulang.",
    ),
    "WPFToggleTaskbarSearch": (
        "Ikon pencarian taskbar",
        "Tampilkan kotak atau ikon pencarian di taskbar.",
    ),
    "WPFToggleTaskView": (
        "Ikon Task View",
        "Tampilkan tombol Task View di taskbar.",
    ),
    "WPFToggleGameMode": (
        "Game Mode",
        "Aktifkan Game Mode Windows.",
    ),
    "WPFToggleLongPaths": (
        "Long paths",
        "Izinkan path file lebih dari 260 karakter. Perlu restart Windows.",
    ),
    # Buttons
    "WPFOOSUbutton": (
        "Jalankan O&O ShutUp10++",
        "Unduh dan jalankan alat privasi pihak ketiga. Tinjau sendiri setiap pengaturannya.",
    ),
    "WPFchangedns": (
        "Atur DNS",
        "Pilih penyedia DNS untuk semua adaptor yang aktif. Bisa dikembalikan ke DHCP.",
    ),
    "WPFAddUltPerf": (
        "Aktifkan Ultimate Performance",
        "Duplikasi dan aktifkan power plan Ultimate Performance. Tidak disarankan untuk laptop.",
    ),
    "WPFRemoveUltPerf": (
        "Hapus Ultimate Performance",
        "Hapus power plan Ultimate Performance yang dibuat oleh ProjectX.",
    ),
}

DNS_LABELS = {
    "Google": "Google DNS",
    "Cloudflare": "Cloudflare",
    "Cloudflare_Malware": "Cloudflare Malware",
    "Cloudflare_Malware_Adult": "Cloudflare Family",
    "Open_DNS": "OpenDNS",
    "Quad9": "Quad9",
    "AdGuard_Ads_Trackers": "AdGuard Ads & Trackers",
    "AdGuard_Ads_Trackers_Malware_Adult": "AdGuard Family",
}

FEATURE_LABELS: dict[str, tuple[str, str]] = {
    "WPFFeaturesdotnet": (
        ".NET Framework 2/3/4",
        "Aktifkan .NET Framework 3.5 dan 4 Advanced Services. Banyak aplikasi lama membutuhkannya.",
    ),
    "WPFFeatureshyperv": (
        "Hyper-V",
        "Aktifkan Hyper-V dan seluruh komponen virtualisasinya. Perlu restart.",
    ),
    "WPFFeatureslegacymedia": (
        "Komponen media lama",
        "Aktifkan Windows Media Player, DirectPlay, dan Legacy Components. Perlu restart.",
    ),
    "WPFFeaturewsl": (
        "Windows Subsystem for Linux",
        "Aktifkan WSL dan Virtual Machine Platform. Perlu restart.",
    ),
    "WPFFeaturenfs": (
        "NFS Client",
        "Aktifkan klien NFS dan atur akses anonim. Perlu restart.",
    ),
    "WPFFeatureRegBackup": (
        "Backup registry harian",
        "Aktifkan backup registry otomatis setiap hari pukul 00:30 lewat scheduled task.",
    ),
    "WPFFeatureEnableLegacyRecovery": (
        "Aktifkan menu F8",
        "Kembalikan menu pemulihan F8 saat boot. Berguna untuk troubleshooting.",
    ),
    "WPFFeatureDisableLegacyRecovery": (
        "Matikan menu F8",
        "Kembalikan kebijakan boot menu standar Windows.",
    ),
    "WPFFeaturesSandbox": (
        "Windows Sandbox",
        "Aktifkan Windows Sandbox untuk menjalankan aplikasi di lingkungan terisolasi. Perlu restart.",
    ),
    "WPFFeatureInstall": (
        "Pasang fitur Windows",
        "Pilih fitur Windows yang ingin diaktifkan.",
    ),
    "WPFFixesNTPPool": (
        "Sinkronkan waktu ke pool.ntp.org",
        "Arahkan layanan waktu Windows ke pool.ntp.org dan paksa resync.",
    ),
    "WPFPanelAutologin": (
        "Jalankan Autologon",
        "Unduh dan jalankan Autologon Sysinternals untuk mengatur login otomatis.",
    ),
    "WPFFixesUpdate": (
        "Reset Windows Update",
        "Hentikan layanan update, bersihkan cache, daftarkan ulang DLL, dan mulai ulang layanan. Proses lama.",
    ),
    "WPFFixesNetwork": (
        "Reset jaringan",
        "Reset Winsock dan tumpukan IP. Perlu restart setelahnya.",
    ),
    "WPFPanelDISM": (
        "Pindai korupsi sistem",
        "Jalankan DISM RestoreHealth lalu SFC scannow. Bisa memakan 10-30 menit.",
    ),
    "WPFFixesWinget": (
        "Perbaiki WinGet",
        "Reset sumber WinGet dan pasang ulang App Installer bila diperlukan.",
    ),
    "WPFPanelComputer": ("Computer Management", "Buka konsol manajemen komputer."),
    "WPFPanelControl": ("Control Panel", "Buka Control Panel klasik."),
    "WPFPanelMouse": ("Properti mouse", "Buka pengaturan mouse."),
    "WPFPanelNetwork": ("Koneksi jaringan", "Buka pengaturan adaptor jaringan."),
    "WPFPanelPower": ("Opsi daya", "Buka pengaturan daya."),
    "WPFPanelPrinter": ("Printer & perangkat", "Buka panel printer dan perangkat."),
    "WPFPanelPrograms": ("Program & fitur", "Buka daftar program terpasang."),
    "WPFPanelRegion": ("Region", "Buka pengaturan region dan format."),
    "WPFPanelSecurity": ("Security & Maintenance", "Buka pusat keamanan Windows."),
    "WPFPanelSound": ("Pengaturan suara", "Buka panel suara."),
    "WPFPanelSystem": ("Properti sistem", "Buka properti sistem."),
    "WPFPanelTimedate": ("Tanggal & waktu", "Buka pengaturan tanggal dan waktu."),
    "WPFPanelFirewall": ("Windows Firewall", "Buka panel firewall."),
    "WPFPanelRestore": ("System Restore", "Buka pemulihan sistem."),
    "WPFWinUtilInstallPSProfile": (
        "Pasang profil PowerShell",
        "Pasang profil PowerShell ringan milik ProjectX untuk PowerShell 7+.",
    ),
    "WPFWinUtilUninstallPSProfile": (
        "Hapus profil PowerShell",
        "Hapus profil PowerShell yang dipasang ProjectX.",
    ),
    "WPFWinUtilSSHServer": (
        "OpenSSH Server",
        "Pasang, aktifkan, dan buka firewall untuk OpenSSH Server.",
    ),
}

TWEAK_CATEGORY_TITLES = {
    "Essential Tweaks": "TWEAK PENTING",
    "z__Advanced Tweaks - CAUTION": "TWEAK LANJUTAN — HATI-HATI",
    "Customize Preferences": "PREFERENSI TAMPILAN",
    "Performance Plans - NOT FOR LAPTOPS": "RENCANA DAYA",
}

TWEAK_CATEGORY_SUBTITLES = {
    "Essential Tweaks": "aman untuk sebagian besar pengguna",
    "z__Advanced Tweaks - CAUTION": "baca deskripsi sebelum mencentang",
    "Customize Preferences": "sesuaikan perilaku Windows",
    "Performance Plans - NOT FOR LAPTOPS": "khusus desktop",
}

HIGH_RISK_IDS = {
    "WPFTweaksRemoveEdge",
    "WPFTweaksDisableBitLocker",
    "WPFTweaksUTC",
    "WPFTweaksRemoveOneDrive",
    "WPFTweaksWindowsAI",
    "WPFTweaksDisableIPv6",
    "WPFTweaksDisableSearchIndexing",
    "WPFTweaksDisableBGapps",
    "WPFTweaksBlockAdobeNet",
    "WPFTweaksSvcHostSplitting",
    "WPFTweaksDisableExplorerAutoDiscovery",
    "WPFFeatureDisableLegacyRecovery",
    "WPFWinUtilUninstallPSProfile",
}

CAUTION_IDS = {
    "WPFTweaksServices",
    "WPFTweaksConsumerFeatures",
    "WPFTweaksTelemetry",
    "WPFTweaksHiber",
    "WPFTweaksDisableNotifications",
    "WPFTweaksDisplay",
    "WPFTweaksReservedStorage",
    "WPFTweaksRazerBlock",
    "WPFTweaksLogiBlock",
    "WPFTweaksRightClickMenu",
    "WPFTweaksTeredo",
    "WPFTweaksIPv46",
    "WPFTweaksStorage",
    "WPFToggleStandbyFix",
    "WPFToggleS3Sleep",
    "WPFToggleStickyKeys",
    "WPFToggleMouseAcceleration",
    "WPFToggleLongPaths",
}
