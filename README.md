# ProjectX

Konsol kontrol Windows berbasis Python untuk PowerShell. Semua tindakan dipilih
lewat menu checkbox dua tingkat: centang dulu sebanyak yang diinginkan, lalu
jalankan bersama. Tidak ada item yang dieksekusi tanpa dicentang dan tanpa
konfirmasi `YA`. Nilai registry yang ditulis langsung oleh ProjectX selalu
didahului backup per-kunci; tweak berbasis skrip tertentu dapat menulis nilai di
luar daftar kunci tersebut (lihat **Backup dan restore**).

Versi ini menggabungkan katalog tweak, aplikasi, fitur, perbaikan, AppX, panel,
preset, DNS, dan utilitas yang diturunkan dari konfigurasi publik winutil. UI
ProjectX tidak menampilkan branding pihak ketiga; notice lisensi tetap disertakan
sesuai kewajiban MIT (lihat **Lisensi dan atribusi**).

## Instal satu perintah

Buka **PowerShell sebagai Administrator**, lalu:

```powershell
irm https://github.com/eskastacy/ProjectX/releases/latest/download/ProjectX-Setup.ps1 | iex
```

Installer mengekstrak aplikasi ke `%LOCALAPPDATA%\ProjectX\app`, memakai Python
64-bit yang sudah ada, atau mengunduh Python 3.13.1 portabel dengan verifikasi
SHA256, lalu langsung menjalankan ProjectX. Seluruh katalog dan bahan `.reg`
sudah tertanam di installer; tidak ada folder bahan yang perlu diunduh manual.

## Sorotan versi 2.0

- **406 item katalog** dalam 13 kategori, dengan pencarian, centang semua,
  kosongkan, dan pilihan yang tetap tersimpan saat berpindah kategori.
- **239 aplikasi winget** dalam 10 kategori.
- **69 tweak upstream** dipetakan ke menu tweak/preferensi/rencana daya,
  termasuk registry, service, skrip pendukung, dan opsi kombinasi (MPO).
- **34 paket AppX** untuk dihapus, plus preset AppX default.
- **Fitur Windows**: .NET, Hyper-V, media lama, WSL, NFS, Windows Sandbox,
  backup registry harian, dan menu F8.
- **Perbaikan & update**: reset Windows Update, reset jaringan, DISM/SFC,
  repair winget, sinkronisasi NTP, Autologon, dan tiga kebijakan update.
- **Panel Windows klasik** dan **Windows Features** untuk akses fitur manual.
- **DNS** 8 penyedia + DHCP, DoH bila didukung.
- **Utilitas**: O&O ShutUp10++, profil PowerShell, OpenSSH Server, flush DNS,
  pindai disk, restart Explorer.
- **Preset cepat**: Minimal, Standar, Lanjutan, AppX Default.

## Kebutuhan

- Windows 10/11 64-bit.
- Python 3.10 atau lebih baru, 64-bit. Diuji dengan Python 3.13.
  `pasang_projectx.ps1` dapat mengunduh runtime portabel bila Python belum ada.
- PowerShell 5.1 atau PowerShell 7.
- Sesi Administrator (UAC) untuk tweak HKLM, service, fitur, dan AppX.
- Internet untuk instalasi aplikasi winget, O&O ShutUp10++, Autologon,
  OpenSSH, dan daftar host Adobe.

Tidak ada dependensi `pip`. Seluruh kode Python memakai standard library.

## Menjalankan langsung dari source

Buka PowerShell sebagai Administrator:

```powershell
git clone https://github.com/eskastacy/ProjectX.git
cd ProjectX
python projectx.py
```

Alternatif:

```powershell
py -3 projectx.py
powershell -ExecutionPolicy Bypass -File .\jalankan_projectx.ps1
powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1
```

Pemeriksaan katalog tanpa membuka menu (tidak butuh Administrator):

```powershell
python projectx.py --check
python projectx.py --check --list
```

`--check` menampilkan jumlah item per bagian, jenis aksi, item berisiko tinggi,
kunci ganda, peringatan katalog, dan keberadaan notice lisensi.

## Kontrol menu

### Menu kategori

| Tombol | Fungsi |
|---|---|
| `↑` / `↓` | Pindah kategori |
| `ENTER` / `SPASI` / `→` | Buka kategori |
| `R` | Ringkasan dan jalankan semua pilihan |
| `Q` | Keluar (konfirmasi bila ada pilihan) |

### Daftar item

| Tombol | Fungsi |
|---|---|
| `↑` / `↓` | Pindah item |
| `HOME` / `END` | Ke item pertama / terakhir |
| `PGUP` / `PGDN` | Lompat 10 item |
| `SPASI` | Centang / hapus centang |
| `A` | Centang semua item yang terlihat (termasuk hasil pencarian) |
| `C` | Kosongkan item yang terlihat |
| `/` | Cari berdasarkan nama, deskripsi, kategori, ID, atau ID winget |
| `[` / `]` | Pindah kategori tanpa kembali ke menu utama |
| `ESC` / `←` | Kembali ke menu kategori; pilihan tetap disimpan |
| `ENTER` / `R` | Ringkasan dan jalankan |
| `Q` | Keluar (konfirmasi bila ada pilihan) |

Pilihan tidak pernah dijalankan otomatis. Setelah ringkasan, ketik `YA` untuk
eksekusi. Selain `YA` berarti batal.

## Bagian katalog

| Bagian | Jumlah | Isi |
|---|---:|---|
| Preset Cepat | 4 | Minimal, Standar, Lanjutan, AppX Default |
| Tweak Penting | 18 | privasi, telemetri, hibernasi, layanan, Explorer |
| Tweak Lanjutan | 23 | tweak agresif, termasuk penghapusan Edge/OneDrive/AI |
| Preferensi Tampilan | 29 | tema, taskbar, Explorer, mouse, sleep, MPO |
| Rencana Daya | 2 | pasang / hapus Ultimate Performance |
| Instal Aplikasi | 239 | winget, 10 kategori |
| Fitur Windows | 9 | komponen opsional dan backup registry |
| Perbaikan & Update | 9 | reset komponen, jaringan, update, NTP, Autologon |
| Panel Windows | 14 | panel klasik `.cpl` / `.msc` |
| Aplikasi Bawaan | 34 | paket AppX Microsoft |
| Utilitas Sistem | 17 | DNS, profil PowerShell, SSH, OOSU, disk, Explorer |
| Registry Custom | 6 | file `.reg` bawaan |
| RAM Optimization | 2 | tweak kapasitas + reset, dipilih manual |

Total 406 item. Beberapa aksi membuka dialog Windows atau mengunduh alat pihak
ketiga; aksi tersebut tetap dicentang dan dikonfirmasi seperti aksi lain.

### Aplikasi winget

239 aplikasi, dikelompokkan menjadi:

| Kategori | Jumlah |
|---|---:|
| Utilitas | 53 |
| Pengembangan | 43 |
| Alat Profesional | 24 |
| Multimedia | 21 |
| Alat Microsoft | 19 |
| Komunikasi | 18 |
| Dokumen | 17 |
| Permainan | 17 |
| Peramban | 15 |
| Server Mandiri | 12 |

Instalasi memakai:

```text
winget install --id <ID> --exact --silent --accept-package-agreements
             --accept-source-agreements --disable-interactivity
```

Jika `winget` tidak ada, langkah itu dilaporkan gagal dan langkah lain tetap
berjalan. Sebagian installer pihak ketiga mungkin mengabaikan mode silent atau
meminta restart.

### Fitur Windows

- .NET Framework 3.5/4 Advanced Services
- Hyper-V
- Windows Media Player, DirectPlay, Legacy Components
- WSL + Virtual Machine Platform
- NFS Client
- Windows Sandbox
- Backup registry harian lewat scheduled task
- Menu pemulihan F8: aktif / standar

Untuk fitur opsional lain, gunakan **Utilitas → Buka Windows Features** yang
membuka dialog `optionalfeatures.exe`. Ini menggantikan submenu fitur dinamis
upstream tanpa membundel daftar fitur setiap build Windows.

### Perbaikan & update

- Reset Windows Update (layanan, cache, DLL, kebijakan).
- Reset jaringan (Winsock + TCP/IP).
- DISM `RestoreHealth` lalu `sfc /scannow`.
- Repair winget / App Installer.
- Sinkronisasi waktu ke `pool.ntp.org`.
- Autologon Sysinternals.
- Kebijakan update: rekomendasi keamanan, kembalikan default, nonaktifkan.

**Nonaktifkan update** adalah tindakan berisiko tinggi: sistem tidak menerima
perbaikan keamanan sampai kebijakan default dipulihkan.

### AppX dan preset

34 paket AppX dapat dihapus untuk semua pengguna dan dari image Windows.
Aplikasi dapat dipasang lagi dari Microsoft Store. Preset **AppX Default**
memilih 18 paket yang paling umum tidak dipakai.

### Registry custom dan RAM

Registry custom memindai `assets/registry/*.reg` saat program dijalankan. File
tidak valid ditandai `[!]` dan tidak bisa dicentang.

RAM Optimization memindai `assets/ram/*.reg` dan membaca kapasitas dari nama
file. File yang tersedia: **8, 16, 20, 24, 32, 48, 64 GB**, plus
`Reset to Default.reg`. ProjectX tidak pernah memilih file RAM otomatis:
kapasitas harus dipilih manual, dan salah kapasitas dapat membuat sistem tidak
stabil.

## Alur eksekusi

1. Animasi loading tampil sebentar; katalog dibaca dari `assets/catalog`.
2. Pilih kategori, centang item, ulangi untuk kategori lain.
3. Tekan `R` atau `ENTER` untuk ringkasan.
4. Jika aksi RAM dicentang, pilih kapasitas secara manual lebih dulu.
5. Ringkasan menampilkan aksi, item berisiko tinggi, jumlah kunci backup, dan
   kebutuhan restart Explorer/Windows.
6. Ketik `YA`. Selain `YA` tidak ada perubahan.
7. Backup registry dibuat. Jika backup kunci yang sudah ada gagal, eksekusi
   dihentikan sebelum perubahan pertama.
8. Aksi dijalankan berurutan. Kegagalan satu aksi tidak menghentikan aksi lain;
   semuanya dicatat di log.
9. Explorer di-restart satu kali bila ada aksi yang memintanya dan berhasil.

## Backup dan restore

Backup langsung dibuat untuk kunci registry yang disentuh oleh:

- aksi tweak/preferensi (registry dan service),
- aksi update/fix yang mencantumkan kunci kebijakan,
- fitur NFS dan backup registry,
- file `.reg` custom.

Lokasi:

```text
<folder ProjectX>\backups\YYYYMMDD_HHMMSS\
%LOCALAPPDATA%\ProjectX\data\backups\YYYYMMDD_HHMMSS\   # hasil installer
```

Setiap kunci yang ada diekspor dengan `reg export`; `manifest.json` mencatat
kunci yang diekspor, kunci yang belum ada, dan kegagalan. Restore satu file:

```powershell
reg import "<backup>\001_HKEY_LOCAL_MACHINE_....reg"
```

Restore semua file di satu folder backup:

```powershell
Get-ChildItem "<backup>\*.reg" | ForEach-Object { reg import $_.FullName }
```

Aksi yang dijalankan lewat skrip sistem (fitur Windows, reset jaringan, reset
update, AppX, instalasi winget, alat pihak ketiga) dapat mengubah bagian sistem
di luar cakupan export registry di atas. Beberapa tweak berbasis skrip juga
menulis nilai langsung, misalnya `SvcHostSplitThresholdInKB` di
`HKLM\SYSTEM\CurrentControlSet\Control` dan kunci EOL paket AppX Windows AI.
Untuk tweak seperti itu, buat **System Restore point** lebih dulu bila Anda
membutuhkan rollback menyeluruh; folder backup ProjectX bukan pengganti image
sistem.

## Log

```text
<folder ProjectX>\logs\projectx_YYYYMMDD_HHMMSS.log
%LOCALAPPDATA%\ProjectX\data\logs\projectx_YYYYMMDD_HHMMSS.log   # installer
```

Log memuat rencana, perintah PowerShell, output, status, durasi, dan path
backup. Output PowerShell dibatasi 200.000 karakter per aksi.

## Distribusi

### Build installer satu file

```powershell
powershell -ExecutionPolicy Bypass -File .\build_package.ps1
```

Hasil:

```text
dist\ProjectX-Setup.ps1   # installer + ZIP tertanam sebagai base64
dist\ProjectX.zip         # paket terpisah
```

Unggah `ProjectX-Setup.ps1` ke release GitHub atau hosting statis, lalu bagikan:

```powershell
irm https://<host>/ProjectX-Setup.ps1 | iex
```

`ProjectX-Setup.ps1` tidak perlu mengunduh ZIP terpisah. Untuk mode ZIP +
installer terpisah, isi `$PackageUrl` di `pasang_projectx.ps1` dengan URL ZIP
publik; lihat komentar di bagian atas file.

### Tes lokal alur installer

```powershell
powershell -ExecutionPolicy Bypass -File .\dist\ProjectX-Setup.ps1 `
  -InstallDir "$env:TEMP\ProjectXTest" -NoLaunch
python "$env:TEMP\ProjectXTest\app\projectx.py" --check
```

Hapus folder tes setelah selesai. Untuk mencoba alur `irm` di jaringan lokal:

```powershell
cd dist
python -m http.server 8000
# dari komputer lain:
irm http://<IP>:8000/ProjectX-Setup.ps1 | iex
```

`irm ... | iex` menjalankan kode dari internet. Host di repositori yang jelas
dan periksa isi skrip sebelum menjalankannya.

## Struktur file

```text
ProjectX/
├─ projectx.py                  # titik masuk, --check, alur utama
├─ projectx/
│  ├─ config.py                 # path katalog, data, timeout, versi
│  ├─ system.py                 # admin/UAC, RAM, terminal, eksekusi perintah
│  ├─ registry.py               # baca .reg, backup per-kunci, tulis/hapus nilai
│  ├─ labels.py                 # label & deskripsi Bahasa Indonesia
│  ├─ winutil_ops.py            # operasi PowerShell: DNS, update, fitur, AppX, panel
│  ├─ actions.py                # pembangun katalog dari aset JSON
│  ├─ ui.py                     # menu dua tingkat, pencarian, ringkasan, hasil
│  └─ runner.py                 # backup + eksekusi berurutan + log
├─ assets/
│  ├─ catalog/                  # tweaks/apps/features/appx/presets/dns + lisensi
│  ├─ registry/                 # 6 file .reg custom
│  └─ ram/                      # 8 file RAM
├─ tools/import_winutil.py      # pembuat ulang aset katalog (dev)
├─ dist/                        # hasil build
├─ THIRD-PARTY-NOTICES.md
├─ README.md
└─ requirements.txt
```

## Lisensi dan atribusi

Katalog dan sebagian skrip diturunkan dari
[ChrisTitusTech/winutil](https://github.com/ChrisTitusTech/winutil), yang
dilisensikan MIT, `Copyright (c) 2022 CT Tech Group LLC`.

Notice lengkap disertakan di:

- `assets/catalog/LICENSE-winutil.txt` (ikut terpasang dan terpaket),
- `THIRD-PARTY-NOTICES.md`.

Notice tersebut tidak boleh dihapus dari salinan yang didistribusikan. UI
ProjectX sendiri tidak menampilkan nama atau branding winutil. Jika Anda
memodifikasi ulang katalog, pertahankan notice yang sama.

## Batas cakupan dan peringatan

- **MicroWin / pembuat ISO** dari winutil belum diintegrasikan. Ini subsistem
  terpisah yang mengunduh ISO Windows, me-mount image, menghapus komponen, dan
  membuat ISO baru. Gunakan Media Creation Tool atau minta fase terpisah bila
  benar-benar diperlukan.
- ProjectX menerapkan pengaturan; belum ada mesin undo otomatis. Beberapa tweak
  memang tidak punya undo di katalog (mis. penghapusan Edge/OneDrive atau
  pengaturan yang hanya satu arah).
- Tindakan berisiko tinggi ditandai `[RISIKO]` dan diulang di ringkasan:
  BitLocker, Edge, OneDrive, Windows AI, IPv6, search indexing, aplikasi latar,
  host Adobe, svchost splitting, menu F8, dan nonaktifkan update.
- O&O ShutUp10++, Autologon, daftar host Adobe, dan paket AppX diambil dari
  sumber pihak ketiga. Tinjau sendiri isi alat tersebut sebelum dipakai.
- Reset jaringan dan reset update memerlukan restart agar berlaku penuh.
- `HKCU` ditulis dari proses Administrator; pada UAC dengan akun berbeda,
  pengaturan pengguna bisa tertuju ke profil akun yang menjalankan elevasi.
- Instalasi aplikasi dan fitur dapat meminta restart; ProjectX tidak melakukan
  reboot otomatis.
- Beberapa entri katalog berasal dari Windows 11 dan bisa tidak tersedia di
  Windows 10; kegagalan dicatat per aksi tanpa menghentikan sisanya.
- Backup ProjectX bukan pengganti backup sistem penuh.

## Troubleshooting

| Gejala | Tindakan |
|---|---|
| `python` tidak dikenal | Jalankan `pasang_projectx.ps1`; installer mengunduh Python portabel |
| `python` membuka Microsoft Store | Matikan App Execution Alias `python.exe`, atau pakai installer |
| `pasang_projectx.ps1` diblokir execution policy | `powershell -ExecutionPolicy Bypass -File .\pasang_projectx.ps1` |
| Unduhan Python gagal | Cek internet/proxy; installer memverifikasi SHA256 |
| `irm` diblokir | Unduh ZIP/installer manual, lalu jalankan dari file |
| UAC ditolak | Buka PowerShell **Run as administrator** |
| Karakter kotak/ANSI rusak | Gunakan Windows Terminal; jalankan `chcp 65001` |
| Backup gagal | Pastikan Administrator; cek antivirus/EDR yang mengunci `reg export` |
| `reg import` access denied | Jalankan sebagai Administrator; periksa policy registry |
| Winget gagal | `winget --version`; pasang **App Installer** dari Microsoft Store |
| SFC/DISM lama | Jangan tutup jendela; batas waktu internal 60 menit |
| RAM tidak terdeteksi | Pilih kapasitas manual; cocokkan dengan RAM fisik perangkat |
| AppX gagal dihapus | Beberapa paket dilindungi Windows; cek log dan versi Windows |
| Fitur Windows gagal | Beberapa fitur butuh parent feature atau restart; gunakan dialog Windows Features |
| Panel tidak terbuka | Panel tertentu hanya ada di edisi Windows tertentu |

## Pengembangan katalog

Aset katalog dibuat ulang dari salinan konfigurasi winutil:

```powershell
python tools/import_winutil.py --source <folder-config-winutil>
python projectx.py --check
```

Importer menormalkan path registry, nilai `<RemoveEntry>`, service, skrip,
fitur, AppX, preset, dan DNS. Jangan mengedit aset hasil impor secara manual
tanpa mencatat perubahan, karena importer berikutnya akan menimpanya.
