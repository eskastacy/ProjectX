# ProjectX - port tweak dari winutil (config/tweaks.json).
# Setiap entri menyimpan ID WPF aslinya agar mudah ditelusuri.
# Nilai registry mengacu pada upstream; toggle diarahkan ke keadaan nonaktif
# sesuai label menu (misalnya akselerasi mouse dan Bing Search).

from __future__ import annotations

from dataclasses import dataclass, field

from .registry import RegistryValue


def rv(hive: str, path: str, name: str, value: object, vtype: str = "DWord") -> RegistryValue:
    return RegistryValue(hive=hive, path=path, name=name, value=value, vtype=vtype)


@dataclass(frozen=True)
class Tweak:
    wpft_id: str
    label: str
    description: str
    registry: tuple[RegistryValue, ...] = field(default_factory=tuple)
    powershell: str = ""
    restart_explorer: bool = False
    reboot: bool = False


TELEMETRY = (
    rv("HKCU", r"Software\Microsoft\Windows\CurrentVersion\AdvertisingInfo", "Enabled", 0),
    rv(
        "HKCU",
        r"Software\Microsoft\Windows\CurrentVersion\Privacy",
        "TailoredExperiencesWithDiagnosticDataEnabled",
        0,
    ),
    rv(
        "HKCU",
        r"Software\Microsoft\Speech_OneCore\Settings\OnlineSpeechPrivacy",
        "HasAccepted",
        0,
    ),
    rv("HKCU", r"Software\Microsoft\Input\TIPC", "Enabled", 0),
    rv("HKCU", r"Software\Microsoft\InputPersonalization", "RestrictImplicitInkCollection", 1),
    rv("HKCU", r"Software\Microsoft\InputPersonalization", "RestrictImplicitTextCollection", 1),
    rv("HKCU", r"Software\Microsoft\InputPersonalization\TrainedDataStore", "HarvestContacts", 0),
    rv("HKCU", r"Software\Microsoft\Personalization\Settings", "AcceptedPrivacyPolicy", 0),
    rv(
        "HKLM",
        r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\DataCollection",
        "AllowTelemetry",
        0,
    ),
    rv("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced", "Start_TrackProgs", 0),
    rv("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities", 0),
    rv("HKCU", r"Software\Microsoft\Siuf\Rules", "NumberOfSIUFInPeriod", 0),
)

ACTIVITY = (
    rv("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "EnableActivityFeed", 1),
    rv("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "PublishUserActivities", 0),
    rv("HKLM", r"SOFTWARE\Policies\Microsoft\Windows\System", "UploadUserActivities", 0),
)

TWEAKS: tuple[Tweak, ...] = (
    Tweak(
        wpft_id="WPFTweaksTelemetry",
        label="Telemetri dan data diagnostik",
        description=(
            "Matikan iklan bertarget, pengumpulan input, dan telemetri diagnostik. "
            "Juga menonaktifkan telemetri PowerShell 7 untuk mesin ini."
        ),
        registry=TELEMETRY,
        powershell=(
            "[Environment]::SetEnvironmentVariable("
            "'POWERSHELL_TELEMETRY_OPTOUT','1','Machine')"
        ),
    ),
    Tweak(
        wpft_id="WPFTweaksActivity",
        label="Riwayat aktivitas",
        description=(
            "Hentikan publikasi dan unggahan riwayat aktivitas. Clipboard history tetap aktif."
        ),
        registry=ACTIVITY,
    ),
    Tweak(
        wpft_id="WPFTweaksConsumerFeatures",
        label="Fitur konsumen dan saran konten",
        description="Matikan saran aplikasi, tips, dan konten promosi Windows.",
        registry=(
            rv(
                "HKLM",
                r"SOFTWARE\Policies\Microsoft\Windows\CloudContent",
                "DisableWindowsConsumerFeatures",
                1,
            ),
        ),
    ),
    Tweak(
        wpft_id="WPFTweaksDeliveryOptimization",
        label="Delivery Optimization",
        description=(
            "Hentikan pengunduhan update dari komputer lain (peer-to-peer). "
            "Update tetap berjalan dari server Microsoft."
        ),
        registry=(
            rv(
                "HKLM",
                r"SOFTWARE\Policies\Microsoft\Windows\DeliveryOptimization",
                "DODownloadMode",
                0,
            ),
        ),
    ),
    Tweak(
        wpft_id="WPFTweaksHiber",
        label="Hibernasi",
        description=(
            "Matikan hibernasi dan hapus hiberfil.sys untuk menghemat disk. "
            "Aktifkan lagi dengan: powercfg /hibernate on"
        ),
        registry=(
            rv(
                "HKLM",
                r"System\CurrentControlSet\Control\Session Manager\Power",
                "HibernateEnabled",
                0,
            ),
            rv(
                "HKLM",
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\FlyoutMenuSettings",
                "ShowHibernateOption",
                0,
            ),
        ),
        powershell="powercfg.exe /hibernate off",
    ),
    # Tambahan ProjectX, bukan bagian dari tweaks.json upstream.
    Tweak(
        wpft_id="ProjectXPowerThrottling",
        label="Matikan Power Throttling",
        description=(
            "Cegah Windows membatasi performa proses latar belakang. "
            "Konsumsi daya dan suhu dapat meningkat, terutama di laptop. Perlu restart."
        ),
        registry=(
            rv(
                "HKLM",
                r"SYSTEM\CurrentControlSet\Control\Power\PowerThrottling",
                "PowerThrottlingOff",
                1,
            ),
        ),
        reboot=True,
    ),
    Tweak(
        wpft_id="WPFToggleShowExt",
        label="Tampilkan ekstensi file",
        description="Tampilkan ekstensi di File Explorer. Explorer akan di-restart.",
        registry=(
            rv(
                "HKCU",
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                "HideFileExt",
                0,
            ),
        ),
        restart_explorer=True,
    ),
    Tweak(
        wpft_id="WPFToggleHiddenFiles",
        label="Tampilkan file tersembunyi",
        description="Tampilkan file dan folder tersembunyi di File Explorer. Explorer di-restart.",
        registry=(
            rv(
                "HKCU",
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced",
                "Hidden",
                1,
            ),
        ),
        restart_explorer=True,
    ),
    Tweak(
        wpft_id="WPFToggleDarkMode",
        label="Tema gelap Windows",
        description="Aktifkan tema gelap untuk aplikasi dan antarmuka Windows.",
        registry=(
            rv(
                "HKCU",
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                "AppsUseLightTheme",
                0,
            ),
            rv(
                "HKCU",
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                "SystemUsesLightTheme",
                0,
            ),
        ),
        restart_explorer=True,
    ),
    Tweak(
        wpft_id="WPFTweaksStorage",
        label="Storage Sense",
        description="Matikan Storage Sense agar Windows tidak menghapus file otomatis.",
        registry=(
            rv(
                "HKCU",
                r"SOFTWARE\Microsoft\Windows\CurrentVersion\StorageSense"
                r"\Parameters\StoragePolicy",
                "01",
                0,
            ),
        ),
    ),
    Tweak(
        wpft_id="WPFTweaksDisableBGapps",
        label="Aplikasi latar belakang",
        description="Matikan izin aplikasi berjalan di latar belakang untuk akun ini.",
        registry=(
            rv(
                "HKCU",
                r"Software\Microsoft\Windows\CurrentVersion\BackgroundAccessApplications",
                "GlobalUserDisabled",
                1,
            ),
        ),
    ),
    Tweak(
        wpft_id="WPFToggleLongPaths",
        label="Aktifkan long paths",
        description="Izinkan path file lebih dari 260 karakter. Perlu restart Windows.",
        registry=(
            rv("HKLM", r"SYSTEM\CurrentControlSet\Control\FileSystem", "LongPathsEnabled", 1),
        ),
        reboot=True,
    ),
    Tweak(
        wpft_id="WPFToggleMouseAcceleration",
        label="Matikan akselerasi mouse",
        description="Gunakan pergerakan mouse linear tanpa percepatan. Cocok untuk game.",
        registry=(
            rv("HKCU", r"Control Panel\Mouse", "MouseSpeed", "0", "String"),
            rv("HKCU", r"Control Panel\Mouse", "MouseThreshold1", "0", "String"),
            rv("HKCU", r"Control Panel\Mouse", "MouseThreshold2", "0", "String"),
        ),
    ),
    Tweak(
        wpft_id="WPFToggleNumLock",
        label="Num Lock saat startup",
        description="Nyalakan Num Lock otomatis saat Windows masuk ke desktop.",
        registry=(
            rv("HKU", r".DEFAULT\Control Panel\Keyboard", "InitialKeyboardIndicators", "2", "String"),
            rv("HKCU", r"Control Panel\Keyboard", "InitialKeyboardIndicators", "2", "String"),
        ),
    ),
    Tweak(
        wpft_id="WPFTweaksEndTaskOnTaskbar",
        label="End Task dari klik kanan taskbar",
        description="Tambahkan opsi End Task pada menu klik kanan aplikasi di taskbar.",
        registry=(
            rv(
                "HKCU",
                r"Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced"
                r"\TaskbarDeveloperSettings",
                "TaskbarEndTask",
                1,
            ),
        ),
    ),
    Tweak(
        wpft_id="WPFToggleBingSearch",
        label="Hasil web Bing di Start Menu",
        description="Matikan saran pencarian web Bing saat mengetik di Start Menu.",
        registry=(
            rv("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Search", "BingSearchEnabled", 0),
        ),
    ),
)
