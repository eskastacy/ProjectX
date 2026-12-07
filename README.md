# ProjectX

Console tweak Windows berbasis Python untuk PowerShell. Semua tweak dan utilitas dipilih lewat menu checkbox; tidak ada item yang dijalankan tanpa dicentang. Perubahan registry selalu didahului backup per-kunci.

## Instal satu perintah

Buka **PowerShell sebagai Administrator**, lalu:

```powershell
irm https://github.com/eskastacy/ProjectX/releases/latest/download/ProjectX-Setup.ps1 | iex
```

Installer mengekstrak aplikasi ke `%LOCALAPPDATA%\ProjectX\app`, memakai Python 64-bit yang ada, atau mengunduh Python 3.13.1 portabel dengan verifikasi SHA256, lalu langsung menjalankan ProjectX. Semua bahan `.reg` sudah tertanam di installer; tidak ada yang perlu diunduh manual.

## Struktur file

```text
ProjectX/
├─ projectx.py                  # titik masuk, alur utama, cek Administrator
├─ pasang_projectx.ps1          # pemasang portabel: Python + paket + jalankan
├─ jalankan_projectx.ps1        # launcher cepat untuk Python yang sudah ada
├─ build_package.ps1            # membuat dist/ProjectX.zip
├─ projectx/
│  ├─ __init__.py
│  ├─ config.py                 # path bahan, folder data, timeout
│  ├─ system.py                 # admin/UAC, RAM, terminal, eksekusi perintah
│  ├─ registry.py               # baca .reg, backup per-kunci, reg import, winreg
│  ├─ winutil.py                # 15 port winutil + 1 tweak ProjectX
│  ├─ actions.py                # katalog, pemindaian folder, perluasan rencana
│  ├─ ui.py                     # banner, animasi ASCII, menu checkbox, ringkasan
│  └─ runner.py                 # backup + eksekusi + log
├─ assets/
│  ├─ registry/                 # 6 file .reg custom, sudah dibundel
│  └─ ram/                      # 8 file RAM (7 kapasitas + reset)
├─ dist/                        # hasil build: ProjectX.zip + ProjectX-Setup.ps1
├─ requirements.txt
├─ README.md
├─ backups/                     # dibuat otomatis
└─ logs/                        # dibuat otomatis
```

## Kebutuhan

- Windows 10/11 64-bit.
- Python 3.10 atau lebih baru, versi 64-bit. Diuji dengan Python 3.13.1. Jika tidak ada, `pasang_projectx.ps1` mengunduh runtime portabel secara otomatis.
- PowerShell 5.1 atau PowerShell 7.
- Sesi Administrator (UAC).
- `winget` hanya untuk bagian **INSTAL APLIKASI**.

Tidak ada dependensi `pip`. Seluruh kode memakai standard library Python.

## Menjalankan dari PowerShell

### Cara termudah — satu perintah

Dari folder ProjectX:

```powershell
powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1
```

Skrip ini:

- memakai bahan `.reg` yang sudah dibundel di `assets/`;
- memakai Python 64-bit yang sudah terpasang, atau mengunduh Python 3.13.1 portabel (±11 MB) dan memverifikasi SHA256;
- memasang aplikasi ke `%LOCALAPPDATA%\ProjectX\app`;
- menyimpan backup/log di `%LOCALAPPDATA%\ProjectX\data`;
- langsung menjalankan ProjectX.

Jika ProjectX sudah di-host, pengguna lain cukup menjalankan satu baris:

```powershell
irm https://<host>/ProjectX-Setup.ps1 | iex
```

`ProjectX-Setup.ps1` adalah installer satu file yang sudah berisi seluruh aplikasi dan bahan `.reg`. Tidak ada folder `Downloads\aa` atau `RAM Optimization` yang perlu diunduh manual. Detail hosting ada di bagian **Distribusi**.

### Menjalankan langsung dari source

Buka PowerShell sebagai Administrator:

`Win + X` → **Terminal (Admin)** atau **Windows PowerShell (Admin)**.

Verifikasi sesi:

```powershell
([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator
)
```

Hasil `True` berarti sudah Administrator. Jika masih `False`, tutup PowerShell dan buka ulang lewat menu Admin.

Masuk ke folder proyek dan jalankan:

```powershell
git clone https://github.com/eskastacy/ProjectX.git
cd ProjectX
python projectx.py
```

Alternatif:

```powershell
py -3 projectx.py
```

Atau memakai launcher yang juga mengecek Python dan meminta UAC:

```powershell
powershell -ExecutionPolicy Bypass -File .\jalankan_projectx.ps1
```

### Jika Python tidak tersedia

Gejala: `python : The term 'python' is not recognized`, atau `python` membuka Microsoft Store.

```powershell
winget install -e --id Python.Python.3.13
```

Setelah instalasi, tutup dan buka kembali PowerShell, lalu cek:

```powershell
python --version
py --version
```

Jika `python` masih membuka Microsoft Store, matikan alias:

**Settings → Apps → Advanced app settings → App execution aliases** → matikan `python.exe` dan `python3.exe`.

Tanpa `winget`, unduh installer dari <https://www.python.org/downloads/windows/> dan centang **Add python.exe to PATH**.

### Jika izin Administrator tidak tersedia

ProjectX menampilkan pesan dan menawarkan prompt UAC. Jika UAC ditolak:

1. Tutup jendela ProjectX.
2. Buka PowerShell lewat **Run as administrator**.
3. Jalankan lagi `python projectx.py`.

Tanpa Administrator, tweak HKLM dan `reg import` akan gagal. ProjectX tidak melanjutkan perubahan registry bila hak akses tidak cukup.

## Distribusi

### Installer satu file (paling mudah untuk pengguna lain)

```powershell
powershell -ExecutionPolicy Bypass -File .\build_package.ps1
```

Hasilnya:

```text
dist\ProjectX-Setup.ps1   # satu file, sudah berisi seluruh aplikasi + bahan .reg
dist\ProjectX.zip         # paket terpisah untuk distribusi manual
```

`ProjectX-Setup.ps1` menanam paket aplikasi sebagai base64, jadi penerima **tidak perlu mengunduh bahan apa pun** dan tidak perlu mengatur URL ZIP.

Unggah **hanya** `ProjectX-Setup.ps1` ke hosting statis (raw GitHub, Gist, atau server sendiri), lalu bagikan satu baris:

```powershell
irm https://<host>/ProjectX-Setup.ps1 | iex
```

Installer akan:

- mengekstrak aplikasi ke `%LOCALAPPDATA%\ProjectX\app`;
- memakai Python 64-bit yang ada, atau mengunduh Python 3.13.1 portabel (±11 MB) dengan verifikasi SHA256;
- menyimpan backup/log di `%LOCALAPPDATA%\ProjectX\data`;
- langsung menjalankan ProjectX.

Jalankan dari **PowerShell sebagai Administrator**.

### Installer + ZIP terpisah

Cara lama tetap didukung bila ingin meng-host ZIP sendiri:

1. Unggah `dist\ProjectX.zip` ke hosting (release GitHub, server sendiri, atau arsip repo).
2. Unggah juga `pasang_projectx.ps1`.
3. Buka `pasang_projectx.ps1`, ganti `$PackageUrl` di bagian atas dengan URL ZIP publik.

Contoh untuk GitHub:

```powershell
# Release asset:
https://github.com/<user>/<repo>/releases/latest/download/ProjectX.zip

# Atau arsip branch main:
https://github.com/<user>/<repo>/archive/refs/heads/main.zip
```

4. Bagikan:

```powershell
irm https://raw.githubusercontent.com/<user>/<repo>/main/pasang_projectx.ps1 | iex
```

### Tes di jaringan lokal

Untuk mencoba alur `irm ... | iex` tanpa hosting publik, jalankan server statis dari folder `dist`:

```powershell
cd <folder ProjectX>\dist
python -m http.server 8000
```

Lalu dari komputer lain di jaringan yang sama:

```powershell
irm http://<IP-komputer-anda>:8000/ProjectX-Setup.ps1 | iex
```

### Paket ZIP manual

ZIP sudah berisi source, `assets/registry`, `assets/ram`, dan pemasang. Penerima cukup mengekstrak lalu menjalankan:

```powershell
powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1
```

Installer memakai Python yang ada atau mengunduh runtime portabel. Tidak ada bahan `.reg` yang perlu diunduh terpisah.

> `irm ... | iex` menjalankan kode dari internet. Host di repositori yang jelas dan minta pengguna memeriksa isi skrip sebelum menjalankannya.

## Alur pemakaian

1. Banner dan animasi loading ASCII muncul ±2 detik lalu berhenti sendiri. Animasi mata crimson memakai palet hitam–merah, tekstur dither, dan scanline dari video referensi `TikTok - Make Your Day.mp4`.
2. Katalog dibaca dari folder bahan dan dari daftar tweak bawaan.
3. Menu checkbox muncul. Centang item dengan `SPASI`.
4. `ENTER` membuka ringkasan. Jika item RAM dicentang, ProjectX lebih dulu menampilkan peringatan kapasitas dan meminta pilihan manual.
5. Ringkasan menampilkan seluruh aksi, jumlah kunci backup, dan efek samping (restart Explorer / restart Windows).
6. Ketik `YA` untuk mengeksekusi. Ketik selain `YA` untuk membatalkan tanpa perubahan.
7. Backup registry dibuat. Jika backup gagal, eksekusi dihentikan sebelum satu pun perubahan.
8. Aksi dijalankan berurutan; hasil dan log ditampilkan di akhir.

## Kontrol menu

| Tombol | Fungsi |
|---|---|
| `↑` / `↓` | Pindah item |
| `SPASI` | Centang / hapus centang |
| `ENTER` | Lanjut ke ringkasan |
| `Q` | Keluar (dengan konfirmasi bila ada pilihan) |

## Bagian menu

### TWEAK WINDOWS (winutil + ProjectX)

Lima belas entri dari `config/tweaks.json` upstream, ditambah satu tweak ProjectX. Total 16 item:

| ID winutil | Item | Catatan |
|---|---|---|
| `WPFTweaksTelemetry` | Telemetri dan data diagnostik | Registry + `POWERSHELL_TELEMETRY_OPTOUT=1` |
| `WPFTweaksActivity` | Riwayat aktivitas | Publikasi/upload aktivitas dimatikan |
| `WPFTweaksConsumerFeatures` | Fitur konsumen dan saran konten | Saran aplikasi/tips dimatikan |
| `WPFTweaksDeliveryOptimization` | Delivery Optimization | Download peer-to-peer dimatikan |
| `WPFTweaksHiber` | Hibernasi | Registry + `powercfg /hibernate off` |
| `ProjectXPowerThrottling` | Matikan Power Throttling | Tambahan ProjectX; perlu restart Windows |
| `WPFToggleShowExt` | Tampilkan ekstensi file | Explorer di-restart otomatis |
| `WPFToggleHiddenFiles` | Tampilkan file tersembunyi | Explorer di-restart otomatis |
| `WPFToggleDarkMode` | Tema gelap Windows | Aplikasi + antarmuka |
| `WPFTweaksStorage` | Storage Sense | Auto-cleanup dimatikan |
| `WPFTweaksDisableBGapps` | Aplikasi latar belakang | Izin background dimatikan |
| `WPFToggleLongPaths` | Aktifkan long paths | Perlu restart Windows |
| `WPFToggleMouseAcceleration` | Matikan akselerasi mouse | Nilai string `0` |
| `WPFToggleNumLock` | Num Lock saat startup | HKU `.DEFAULT` + HKCU |
| `WPFTweaksEndTaskOnTaskbar` | End Task dari klik kanan taskbar | Explorer mungkin perlu restart |
| `WPFToggleBingSearch` | Hasil web Bing di Start Menu | `BingSearchEnabled=0` |

GUI PowerShell/WPF winutil tidak dibundel; yang diintegrasikan adalah fungsi tweak di atas. Entri lain dapat ditambahkan di `projectx/winutil.py` dengan pola yang sama.

### INSTAL APLIKASI

Instalasi melalui `winget install --exact --silent`:

7-Zip, VLC, Notepad++, Brave, Discord, PowerToys, Git, Everything.

Butuh internet dan paket App Installer. Jika `winget` tidak ada, langkah tersebut dilaporkan gagal dan langkah lain tetap berjalan.

### UTILITAS SISTEM

- **Bersihkan file sementara** — `%TEMP%` dan `C:\Windows\Temp` (file yang sedang dipakai dilewati).
- **Bersihkan cache DNS** — `ipconfig /flushdns`.
- **Pemeriksaan file sistem** — `DISM /RestoreHealth` lalu `sfc /scannow`, bisa 10–30 menit.

### REGISTRY CUSTOM

Semua `.reg` di folder bawaan:

```text
<folder ProjectX>\assets\registry
```

Jika dipasang lewat `pasang_projectx.ps1`, lokasinya:

```text
%LOCALAPPDATA%\ProjectX\app\assets\registry
```

File dipindai ulang setiap program dijalankan. File yang tidak valid atau tidak memiliki kunci registry ditandai `[!]` dan tidak bisa dicentang. Isi folder saat ini:

- `CPU Priority.reg`
- `Disable GameDVR 1.reg`
- `Disable Printer Services.reg`
- `Disable Unnecessary Services.reg`
- `Disable Xbox Services.reg`
- `Win32PrioritySeperation.reg`

File `.reg` diimpor dengan `reg import` setelah backup kunci-kunci yang tercantum di dalamnya. Tidak perlu mengunduh folder dari komputer pembuat.

### RAM OPTIMIZATION

Folder:

```text
<folder ProjectX>\assets\ram
```

Jika dipasang lewat `pasang_projectx.ps1`:

```text
%LOCALAPPDATA%\ProjectX\app\assets\ram
```

File kapasitas yang tersedia: **8, 16, 20, 24, 32, 48, 64 GB**, plus `Reset to Default.reg`.

Alur:

1. Centang **Terapkan tweak RAM sesuai kapasitas**.
2. Peringatan kapasitas tampil; ProjectX **tidak** memilih file secara otomatis.
3. ProjectX menampilkan RAM terdeteksi (mis. `15.8 GB → file 16 GB`).
4. Pilih nomor kapasitas secara manual. Hanya file dengan angka kapasitas itu yang dipakai.
5. Jika RAM terdeteksi tidak cocok dengan file mana pun, pilih manual; jangan menebak.
6. `Reset to Default.reg` dapat dicentang terpisah. Jika dicentang bersama tweak kapasitas, reset dijalankan lebih dulu.

File RAM mengubah `SvcHostSplitThresholdInKB` di `HKLM\SYSTEM\ControlSet001\Control`. Salah kapasitas dapat membuat alokasi svchost tidak sesuai untuk perangkat. Backup kunci dibuat sebelum impor, seperti tweak registry lainnya.

## Backup dan restore

Sebelum perubahan registry pertama:

- ProjectX mengumpulkan semua kunci yang akan disentuh.
- Setiap kunci yang sudah ada diekspor dengan `reg export`.
- Hasil disimpan di:

```text
<folder ProjectX>\backups\YYYYMMDD_HHMMSS\
```

Jika dipasang lewat `pasang_projectx.ps1`:

```text
%LOCALAPPDATA%\ProjectX\data\backups\YYYYMMDD_HHMMSS\
```

- `manifest.json` mencatat kunci yang diekspor, kunci yang belum ada, dan kegagalan.
- Bila satu kunci yang sudah ada gagal diekspor, seluruh eksekusi dibatalkan.
- Folder `data` tidak dihapus saat ProjectX diperbarui.

Restore satu kunci:

```powershell
# Instalasi lewat pemasang:
$backup = "$env:LOCALAPPDATA\ProjectX\data\backups\20261207_210000"
# Menjalankan langsung dari source:
# $backup = "<folder ProjectX>\backups\20261207_210000"

reg import "$backup\001_HKEY_LOCAL_MACHINE_....reg"
```

Restore semua file backup di folder tersebut (urutan tidak penting untuk kunci yang berbeda):

```powershell
$backup = "$env:LOCALAPPDATA\ProjectX\data\backups\20261207_210000"
Get-ChildItem "$backup\*.reg" | ForEach-Object { reg import $_.FullName }
```

Untuk instalasi lewat pemasang, gunakan `$env:LOCALAPPDATA\ProjectX\data\backups\...` sebagai `$backup`.

ProjectX memakai backup per-kunci, bukan System Restore Point. Ini menghindari kegagalan/hang `Checkpoint-Computer` dan memberi rollback yang lebih sempit serta jelas.

## Log

Setiap eksekusi menulis log ke:

```text
<folder ProjectX>\logs\projectx_YYYYMMDD_HHMMSS.log
```

Instalasi lewat pemasang:

```text
%LOCALAPPDATA%\ProjectX\data\logs\projectx_YYYYMMDD_HHMMSS.log
```

Log berisi rencana, perintah, output perintah, status, durasi, dan path backup.

## Catatan teknis

- File `.reg` dibaca sebagai UTF-16/UTF-8; header `Windows Registry Editor Version 5.00` dan `REGEDIT4` didukung.
- `reg import` berjalan pada view registry 64-bit karena Python yang dipakai 64-bit.
- Tweak yang membutuhkan Explorer restart akan memicu satu restart Explorer di akhir eksekusi.
- Long paths dan Power Throttling memerlukan restart Windows; ProjectX tidak melakukan reboot otomatis.
- Hibernasi dapat diaktifkan lagi dengan `powercfg /hibernate on`.
- Power Throttling memakai `PowerThrottlingOff=1` di `HKLM\SYSTEM\CurrentControlSet\Control\Power\PowerThrottling`; nilai `0` mengaktifkannya kembali.
- Perubahan registry hanya dilakukan setelah konfirmasi `YA`; item yang tidak dicentang tidak disentuh.
- Aplikasi winget dapat menulis registry sendiri di luar cakupan backup ProjectX.
- Path folder bahan diatur di `projectx/config.py`; default-nya `assets/registry` dan `assets/ram`. Bisa dioverride dengan environment variable `PROJECTX_REG_DIR` dan `PROJECTX_RAM_DIR`.
- Backup dan log bisa dipindahkan dengan `PROJECTX_DATA_DIR`. Pemasang mengarahkannya ke `%LOCALAPPDATA%\ProjectX\data`.

## Troubleshooting

| Gejala | Tindakan |
|---|---|
| `python` tidak dikenal | Jalankan `pasang_projectx.ps1`; installer mengunduh Python portabel |
| `python` membuka Microsoft Store | Matikan App Execution Alias `python.exe`, atau pakai installer |
| `pasang_projectx.ps1` diblokir execution policy | `powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1` |
| Unduhan Python gagal | Cek internet/proxy; installer memverifikasi SHA256 dan mencoba lagi |
| `irm` diblokir | Unduh ZIP secara manual lalu jalankan `pasang_projectx.ps1` |
| UAC ditolak | Buka PowerShell dengan **Run as administrator** |
| Karakter kotak/ANSI rusak | Gunakan Windows Terminal; jalankan `chcp 65001` |
| Backup gagal | Pastikan Administrator; cek antivirus/EDR yang mengunci `reg export` |
| `reg import` access denied | Jalankan sebagai Administrator; periksa policy registry |
| Winget gagal | `winget --version`; instal **App Installer** dari Microsoft Store |
| SFC/DISM lama | Jangan tutup jendela; batas waktu internal 60 menit |
| RAM tidak terdeteksi | Pilih kapasitas manual; cocokkan dengan RAM fisik perangkat |

## Batas cakupan

ProjectX menggabungkan tweak winutil terpilih, file `.reg` yang dibundel di `assets/registry`, file RAM Optimization di `assets/ram`, menu checkbox, backup, dan konfirmasi. Bahan tidak lagi bergantung pada folder `Downloads` komputer pembuat.
