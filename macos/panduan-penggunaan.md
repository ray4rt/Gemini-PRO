# Google AI Pro Uji Coba Gratis Berlapis · versi macOS

> Dimigrasikan dari versi Windows (`.bat` + `adb.exe`), lalu diperbaiki satu per satu berdasarkan pengujian langsung di macOS.
> Direktori root repo adalah direktori root tool ini, klik ganda file `.command` untuk menjalankannya.

## Untuk apa

Memindai semua uji coba gratis Pro yang masih bisa dipakai di akun, mengurutkannya berdasarkan durasi (yang pendek di depan, yang panjang di belakang), lalu memasukkannya sekaligus ke dalam satu halaman checkout Play, dan mengaktifkan semuanya bersama-sama.

**Yang dibayar hari ini: US$0.00**

**Uji coba Pro 15 bulan otomatis dibuang** —— paket itu gagal saat membuka halaman checkout, dan kalau dibiarkan akan membuat seluruh order gagal.

Untuk mengaktifkan promo langganan bulanan seperti ini, pakai hanya akunmu sendiri, emulator milikmu sendiri, dan metode pembayaranmu sendiri; setelah masa gratis berakhir, tiap paket gratis diperpanjang sendiri-sendiri, jadi kalau tidak mau diperpanjang, batalkan satu per satu sebelum tanggal berakhir di `Play → Pembayaran dan langganan → Langganan` (pembatalan tidak memengaruhi benefit yang sudah didapat, tetap bisa dipakai sampai tanggal berakhir paket tersebut).

---

## Tiga langkah

```
Langkah 1   Klik ganda  instalasi-lingkungan-satu-klik.command        Membuat .venv, memasang frida, mencari adb, menghubungkan emulator
Langkah 2   Klik ganda  00_pemeriksaan-lingkungan-dan-perbaikan.command    Memeriksa ulang, lanjutkan hanya setelah semuanya [OK]
Langkah 3   Klik ganda  aktifkan-uji-coba-pro-berlapis.command      Memindai uji coba + membuka halaman checkout
(opsional)  Klik ganda  hanya-pindai-tanpa-order.command        Hanya melihat uji coba yang ada, tidak pernah membuka halaman checkout
```

Penulisan setara di baris perintah:

```bash
cd ~/google-ai-pro-trial-macos
./instalasi-lingkungan-satu-klik.command
./00_pemeriksaan-lingkungan-dan-perbaikan.command
./hanya-pindai-tanpa-order.command
./aktifkan-uji-coba-pro-berlapis.command
```

**Kalau klik ganda pertama menampilkan "tidak dapat dibuka karena pengembang tidak dapat diverifikasi"**: klik kanan file itu → Buka → lalu klik "Buka".
Atau hapus penanda karantina sekaligus:

```bash
xattr -dr com.apple.quarantine ~/google-ai-pro-trial-macos
chmod +x ~/google-ai-pro-trial-macos/*.command
```

---

## Struktur direktori

```
google-ai-pro-trial-toolkit/
  README.md                    Gambaran umum dua platform
  macos/                       ← direktori ini
    instalasi-lingkungan-satu-klik.command        Langkah 1: membuat .venv + frida + adb
    00_pemeriksaan-lingkungan-dan-perbaikan.command    Langkah 2: pemeriksaan mandiri
    aktifkan-uji-coba-pro-berlapis.command      Program utama (sekalian caffeinate anti-tidur)
    hanya-pindai-tanpa-order.command        Pemindaian hanya-baca
    _common.sh                 Melengkapi PATH / mencari python / pause
    pro_trials.py              Inti: pemeriksaan mandiri, pemindaian, daftar harga, pembukaan checkout, pembacaan layar, pemeriksaan ulang
    setup_env.py               .venv / frida / adb / koneksi perangkat
    requirements.txt           frida==16.5.9
    panduan-penggunaan.md
    _plan_a_lib/               Library bridge penagihan Frida
      multiline_ultra.py
      plan_a_device.py
      plan_a_envcheck.py
      modules/                 Modul penagihan diletakkan di sini (tidak masuk repo)
    ── dibuat otomatis saat runtime ──
    .venv/                     frida 16.5.9
    _env.local.sh              Mengingat path adb
    multiline-ultra-report/    Cache pemeriksaan ulang langganan
  windows/                     Versi Windows (.bat)
  docs/                        Pembayaran dan pembatalan, perbedaan dua platform
```

---

## Perbedaan dengan versi Windows

| Versi Windows | Versi mac | Penjelasan |
|---|---|---|
| 4 file bat seperti `00_xxx.bat` | `.command` dengan nama yang sama | Klik ganda di Finder langsung jalan, sudah `chmod +x` |
| `chcp 65001` | Tidak perlu | Terminal secara default sudah UTF-8 |
| `pause` | `read -n 1` (fungsi `pause_end` di `_common.sh`) | Error tidak hilang sekejap |
| `adb.exe` | `adb` | Tanpa ekstensi |
| `C:\Program Files\Netease\MuMu...` | `/Applications/MuMuPlayer.app/.../tools/adb` | adb MuMu Pro tersembunyi cukup dalam, sudah ada di daftar kandidat |
| `platform-tools-latest-windows.zip` | `platform-tools-latest-darwin.zip` | Setelah unduh otomatis, `chmod 755 adb` |
| frida dipasang ke python sistem | Dipasang ke `.venv` di dalam proyek | Menghindari `externally-managed-environment` milik Homebrew |
| `_env.local.bat` | `_env.local.sh` (`export ADB_PATH=...`) | Di-source otomatis oleh `_common.sh` |
| Menghubungkan 6 port emulator sekaligus | Berhenti begitu satu terhubung | Menghindari satu mesin muncul sebagai `emulator-5554` + `127.0.0.1:5555` + `127.0.0.1:16384` (tiga alias) |
| Tidak memeriksa perangkat duplikat | Deduplikasi berdasarkan `ro.serialno` | Beberapa alias dihitung sebagai satu perangkat |
| Tidak ada | `caffeinate` anti-tidur | Mac yang tertidur selama 15 detik proses transaksi akan membuat order batal |
| Tidak ada | Fallback `pip --user` / `--break-system-packages` | Python sistem pun tetap bisa dipasangi |
| Tidak ada | `fix_permissions()` | Bit eksekusi yang hilang setelah diambil dari arsip/penyimpanan cloud bisa pulih sendiri |

---

## Prasyarat

```
macOS 12+ (Apple Silicon / Intel sama-sama bisa)
Python 3.9+            xcode-select --install   atau   brew install python@3.12
adb                    brew install --cask android-platform-tools (atau pakai bawaan emulator)
Emulator Android, sudah ROOT, sudah login akun Google, sudah terpasang Play Store + Google One
Jaringan yang stabil untuk mengakses Google (terutama selama 15 detik proses transaksi)
Akun harus [tidak punya langganan Google One aktif sama sekali]
```

Emulator yang bisa dipakai di mac:

| Emulator | Port adb | Tempat mengaktifkan root |
|---|---|---|
| MuMu Pro for Mac | `127.0.0.1:16384` (juga muncul sebagai `emulator-5554`) | Pengaturan → Lainnya → Izin ROOT, setelah itu restart emulator |
| Android Studio AVD | Otomatis menjadi `emulator-5554` | Tambahkan parameter startup `-writable-system`, pilih image `google_apis`, lalu `adb root` |
| BlueStacks Air / Genymotion | `5555` / `6555` | Aktifkan root di pengaturannya masing-masing (Genymotion memakai `adb root`) |

---

## Dua langkah yang kamu lakukan sendiri saat aktivasi

```
1. Periksa halaman checkout "yang harus dibayar hari ini US$0.00"
2. Ketuk [Berlangganan]
3. Muncul halaman konfirmasi akhir (durasi tiap paket + "Batalkan sebelum XX")
4. Ketuk [Berlangganan] sekali lagi
5. Tunggu "Sedang diproses" selesai —— selama 15 detik ini jangan putuskan internet, jangan kunci layar, jangan biarkan Mac tidur
```

Skrip otomatis menjalankan `caffeinate -dimsu` saat mulai, dan kebijakan tidur pulih sendiri setelah jendela ditutup.

---

## Lalu bagaimana dengan tagihan setelahnya

Setiap paket gratis itu **dua tahap**: `masa gratis (0 rupiah)` → `setelah berakhir otomatis berubah menjadi langganan berbayar, US$19.99 per bulan`.
Bukan "N bulan total $0, urusan nanti", melainkan mulai hari berakhirnya, Google langsung menagih $19,99/bulan sampai kamu membatalkannya.

Daftar harga nyata untuk 9 paketmu (dilihat lewat `--offers`, 2026-12-06):

| Tanggal berakhir | Paket yang mulai ditagih hari itu | Kumulatif per bulan |
|---|---|---|
| 2027-02-06 | `g1.2tb.ai.2months_eft` | US$19.99 |
| 2027-03-06 | `g1.2tb.ai.3months_eft`, `g1.play.2tb.ai` | US$59.97 |
| 2027-04-06 | `g1.2tb.ai.4months_eft` | US$79.96 |
| 2027-06-06 | `g1.2tb.ai.6months_eft` | US$99.95 |
| 2027-12-06 | `g1.2tb.ai.12months_eft`, `g1.2tb.ai.subs_variant`, `g1.play.2tb.ai.student` | US$159.92 |
| 2028-06-06 | `g1.2tb.ai.18months_eft` | US$179.91 |

**Poin kunci: berlapis tidak memperpanjang masa gratis.** Benefit hanya dihitung dari paket terpanjang (18 bulan), membuka 9 paket sekaligus maupun hanya 1 paket
masa gratisnya sama-sama berakhir 2028-06-06, bedanya hanya titik penagihan bertambah dari 1 menjadi 9. Linimasa lengkap ada di
[pembayaran-dan-pembatalan.md](../docs/pembayaran-dan-pembatalan.md).

Karena itu skrip menyediakan opsi **hanya membuka paket yang paling panjang**:

```bash
./.venv/bin/python pro_trials.py --only-longest --allow-15   # Hanya membuka paket yang paling panjang (termasuk paket 15 bulan)
./.venv/bin/python pro_trials.py --offers                # Hanya melihat daftar harga, tidak order
```

Membatalkan langganan tidak memengaruhi benefit yang sudah didapat, tetap bisa dipakai sampai tanggal berakhir paket tersebut:

```
Play Store → foto profil → Pembayaran dan langganan → Langganan → pilih item yang bersangkutan → Batalkan langganan
```

Membatalkan hanya sebagian paket tidak ada gunanya, paket yang tidak dibatalkan tetap ditagih.

---

## Catatan pengujian langsung (sudah disamarkan)

Fakta-fakta kunci yang sudah diverifikasi di mesin ini, ditulis supaya orang lain tidak mengulang kesalahan yang sama:

```
Lingkungan: macOS + MuMu Pro for Mac (Android 12 / arm64) + sudah di-root
Pemeriksaan mandiri: Python 3.9.6 (.venv) / frida 16.5.9 / adb / Play Store / Google One / modul penagihan semuanya hijau
Pemindaian: 18 SKU kandidat → mengembalikan 20–22 offer → 8–9 paket gratis yang bisa dipakai
Pembukaan checkout: launchBillingFlow mengembalikan 0, halaman checkout ter-render normal
```

Beberapa kesimpulan dari jebakan yang ditemui:

- **Uji coba gratis pun tetap harus mengikat metode pembayaran**: kalau belum diikat, Play akan lebih dulu menampilkan pop-up "Tambahkan metode pembayaran ke akun Google Anda", dan halaman $0 itu tidak akan pernah muncul
- **Berhasil dibuka ≠ berhasil dibeli**: keluar sekejap berarti Play menolak di tahap render halaman checkout, sementara `launchBillingFlow` tetap bisa mengembalikan 0
- **Paket 15 bulan**: versi lama bilang akan gagal; pengujian langsung bisa dibuka, tapi ditutup di tahap konfirmasi, jadi secara default tetap dibuang (kalau mau mencoba, pakai `--allow-15`)
- **Berlapis tidak memperpanjang masa gratis**: benefit dihitung dari paket yang paling panjang, paket tambahan hanya menambah beberapa titik penagihan yang masing-masing berubah menjadi berbayar secara independen
- **Halaman langganan di klien Play mungkin tidak terbaca**: setelah membeli lewat lapisan modul Billing, daftar langganan Play di mesin ini bisa kosong untuk sementara waktu, jadikan versi web sebagai patokan

## Prinsip kerja (sama dengan versi Windows)

`BillingFlowParams.setProductDetailsParamsList()` milik Play menerima **beberapa** ProductDetailsParams.
Masukkan beberapa SKU uji coba gratis sekaligus, Play menerima semuanya, total harga $0.00, dan beberapa uji coba aktif bersamaan.

```python
items = [
    {"product": "g1.2tb.ai.2months_eft",  "offerToken": T1, "keep": False},
    {"product": "g1.play.2tb.ai",         "offerToken": T2, "keep": False},
    {"product": "g1.2tb.ai.4months_eft",  "offerToken": T3, "keep": False},
    {"product": "g1.2tb.ai.6months_eft",  "offerToken": T4, "keep": False},
    {"product": "g1.play.2tb.ai.student", "offerToken": T5, "keep": False},
]
bridge.launch({"action": "launch", "items": items, ...})
```

### Syarat yang benar untuk menyaring uji coba

Offer uji coba punya **dua phase** (masa gratis + masa berbayar setelahnya), bukan 1:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah masa gratis, phases[1] barulah $19,99
    picked.append(...)
```

Kalau ditulis `len(phases) == 1`, tidak satu pun akan tersaring.

---

## Kalau "tidak otomatis terbuka", lihat dulu tiga baris ini

Setelah skrip selesai berjalan, skrip akan mencetak "✅ launchBillingFlow mengembalikan 0", lalu **otomatis membaca layar** untuk memberitahumu status sebenarnya dari halaman checkout.
Ada tiga hasil:

```
✅ Halaman checkout ada di foreground, dan terlihat tulisan uji coba/langganan         → Periksa US$0.00 di emulator, ketuk [Berlangganan] dua kali
⚠️ Terhenti di [Tambahkan metode pembayaran]                      → Akun ini belum mengikat metode pembayaran, ikat dulu lalu jalankan ulang
⚠️ Foreground bukan halaman checkout Play                      → Google One berpindah ke background, pindahkan kembali ke foreground atau jalankan ulang
```

`launchBillingFlow` hanya bekerja saat Google One punya Activity di foreground; kalau mengembalikan nilai bukan 0, skrip langsung mencetak
arti ResponseCode dari Play (1 dibatalkan / 2 layanan tidak tersedia / 3 tidak didukung / 4 paket tidak tersedia / 5 parameter ditolak / 7 sudah dimiliki).

Kapan saja bisa membaca layar saja, tanpa menyentuh frida dan tanpa order:

```bash
./.venv/bin/python pro_trials.py --probe
```

> **Uji coba gratis pun tetap butuh metode pembayaran yang valid**. Order $0 pun sama: Play akan lebih dulu menahan di "Tambahkan metode pembayaran",
> kartu / PayPal / kode penukaran semuanya bisa, tapi harus kamu ikat sendiri di emulator. Skrip tidak menyentuh informasi pembayaran apa pun.

---

## Jebakan di mac

| Gejala | Penyebab | Penanganan |
|---|---|---|
| Klik ganda `.command` hanya berkedip lalu hilang | Shell yang dijalankan Finder punya PATH yang sangat minimal, python3 tidak ditemukan | Sudah dilengkapi `/opt/homebrew/bin` dan `/usr/local/bin` oleh `_common.sh`; kalau benar-benar tidak ada, jalankan `xcode-select --install` |
| `command not found: adb` | platform-tools dari brew belum terpasang / tidak ada di PATH | `brew install --cask android-platform-tools`, atau klik ganda "instalasi-lingkungan-satu-klik.command" untuk mengunduh otomatis |
| `adb devices` tidak menampilkan satu pun perangkat, padahal emulator menyala | adb bawaan MuMu dan adb brew berebut port 5037 | Jalankan `adb kill-server` lalu jalankan ulang; atau samakan pemakaian ke satu adb saja |
| Satu emulator muncul dengan 3 nama perangkat | Port 16384 / 5555 / emulator-5554 semuanya dihubungkan | Versi mac sudah diubah menjadi "berhenti begitu satu terhubung" + deduplikasi berdasarkan `ro.serialno`; membersihkan manual: `adb disconnect 127.0.0.1:5555` |
| `error: externally-managed-environment` | Python Homebrew melarang pemasangan pip langsung | Klik ganda "instalasi-lingkungan-satu-klik.command" untuk memakai `.venv`; atau `brew install frida` (versi harus 16.x) |
| Jumlah di halaman checkout bukan US$0.00 | Akun ini tidak punya paket gratis tersebut / order sebelumnya masih diproses | Tutup halaman checkout, jalankan ulang "hanya-pindai-tanpa-order" untuk memastikan paketnya, jangan ketuk Berlangganan dalam kondisi bukan $0 |
| Skrip bilang "sudah dibuka" tapi layar tidak bereaksi | Foreground berpindah / terhenti di "Tambahkan metode pembayaran" / Play mengembalikan nilai bukan 0 | Versi ini membaca layar dan melaporkan statusnya; jalankan dulu `--probe` untuk melihat |
| Halaman checkout menampilkan "Tambahkan metode pembayaran ke akun Google Anda" | Akun belum mengikat metode pembayaran (uji coba gratis pun tetap harus diikat) | Ikat sendiri kartu / PayPal / kode penukaran di emulator, lalu jalankan ulang |
| "Sedang diproses" → "Tidak terhubung ke internet" | Internet putus saat transaksi, order batal | Ulangi dari awal, pastikan 15 detik itu stabil; versi ini sudah memakai caffeinate anti-tidur |
| Beranda One masih menampilkan "total 15 GB" | Cache aplikasi | Paksa berhenti + bersihkan StorageDetailsCache lalu buka lagi |
| Halaman langganan menampilkan "Batalkan sebelum XX" | Batas akhir pembatalan dihitung dari paket yang **paling pendek** | Normal |

---

## Daftar SKU uji coba yang sudah terverifikasi

```
g1.2tb.ai.18months_eft      18 bulan
g1.2tb.ai.12months_eft      12 bulan
g1.2tb.ai.9months_eft        9 bulan
g1.2tb.ai.6months_eft        6 bulan
g1.2tb.ai.4months_eft        4 bulan
g1.2tb.ai.3months_eft        3 bulan
g1.2tb.ai.2months_eft        2 bulan
g1.2tb.ai.1month_eft         1 bulan
g1.2tb.ai.subs_variant      12 bulan
g1.play.2tb.ai               3 bulan
g1.play.2tb.ai.student      12 bulan
g1.5tb.ai.12months_eft      12 bulan
g1.5tb.ai.6months_eft        6 bulan
g1.30tb.ai.12months_eft     12 bulan
```

**Paket 15 bulan** (`g1.2tb.ai.15months_eft`) secara default tidak masuk kandidat (versi lama bilang pembukaannya akan gagal),
tapi pada 2026-12-06 pengujian langsung di mesin ini **bisa dibuka normal** (uji coba gratis 15 bulan → 2028-03-06).
Paket ini baru ikut kalau memakai `--allow-15`.

> Pemeriksaan ulang 2026-12-06 02:30: paket gratis `g1.2tb.ai.18months_eft` sudah ditarik dari akun (yang tersisa hanya offer berbayar dasar),
> masa gratis terpanjang yang saat ini bisa didapat adalah **15 bulan**.

Kombinasi yang bisa didapat tiap akun berbeda —— yang sudah pernah dipakai tidak akan ditemukan, skrip otomatis melewatinya.

---

## Parameter yang sering dipakai

```bash
cd ~/google-ai-pro-trial-macos

# Hanya memeriksa perangkat
./.venv/bin/python pro_trials.py --list-devices

# Menentukan perangkat (saat ada beberapa emulator)
./.venv/bin/python pro_trials.py --serial 127.0.0.1:16384

# Hanya memindai 3 SKU ini
./.venv/bin/python pro_trials.py --scan --skus g1.2tb.ai.6months_eft,g1.play.2tb.ai

# Hanya memeriksa daftar harga: tiap paket setelah berakhir ditagih bagaimana
./.venv/bin/python pro_trials.py --offers

# Hanya membuka paket yang paling panjang (mengurangi 8 titik penagihan)
./.venv/bin/python pro_trials.py --only-longest

# Hanya membaca layar untuk melihat status halaman checkout (tidak menyentuh frida / tidak order)
./.venv/bin/python pro_trials.py --probe

# Hanya melakukan pemeriksaan mandiri lingkungan
./.venv/bin/python pro_trials.py --env

# Menghapus lingkungan lalu mulai dari awal
rm -rf .venv _env.local.sh
./instalasi-lingkungan-satu-klik.command
