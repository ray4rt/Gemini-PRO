# Google AI Pro Trial Toolkit (macOS + Windows)

Di **emulator Android yang sudah di-root**, lewat injeksi Frida ke proses Google One untuk memanggil Play BillingClient,
membaca semua paket uji coba gratis Google AI Pro di akun (termasuk hidden offer yang tidak terlihat di halaman biasa),
bisa hanya memeriksa saja, atau memasukkan beberapa paket sekaligus ke satu checkout Play yang sama.

> Gunakan hanya di akun, emulator, dan metode pembayaran Anda sendiri.
> Paket gratis akan berubah menjadi langganan berbayar saat masa berlakunya habis, **ingat untuk membatalkannya tepat waktu** — cara menghitung tanggal berakhirnya ada di [docs/pembayaran-dan-pembatalan.md](docs/pembayaran-dan-pembatalan.md).

Dua versi platform dari tool yang sama, dengan logika yang seasal:

| Platform | Direktori | Titik masuk | Status |
|---|---|---|---|
| **macOS** | [`macos/`](macos/) | Klik ganda `*.command` | Versi utama, baru-baru ini diuji dan diperbaiki satu per satu di MuMu Pro for Mac + Android 12 |
| **Windows** | [`windows/`](windows/) | Klik ganda `*.bat` | Versi asli (`.bat` + `adb.exe`), fitur belum diselaraskan dengan versi Mac |

## Apa bedanya kedua versi

Versi Mac merupakan hasil migrasi dari versi Windows sekaligus perbaikan bug, perbedaan utamanya:

| Item | Versi Windows | Versi macOS |
|---|---|---|
| adb | `adb.exe`, memindai `C:\Program Files\Netease\MuMu...` dan sejenisnya | `adb`, dari brew / Android SDK / bawaan MuMu Pro / unduh otomatis darwin platform-tools |
| frida | Diinstal ke python sistem | Diinstal ke `.venv` proyek (menghindari `externally-managed-environment` dari Homebrew) |
| Catatan lingkungan | `_env.local.bat` | `_env.local.sh` |
| Port emulator | Menghubungkan semuanya satu per satu | Berhenti begitu satu tersambung + deduplikasi berdasarkan `ro.serialno`, agar satu mesin tidak muncul dengan tiga nama berbeda |
| Penanganan jaringan | Menghentikan paksa aplikasi sejenis Clash | **Hanya membersihkan `http_proxy`, tidak pernah menyentuh VPN** (menghentikan paksa tun membuat kueri Play langsung gagal) |
| Diagnosis setelah checkout dibuka | Tidak ada | `--probe` membaca layar untuk membedakan: halaman tambah kartu / halaman kata sandi / layar pertama "akan segera ditagih" / halaman konfirmasi akhir / halaman Langganan Play |
| Daftar harga / verifikasi balik | Tidak ada | `--offers` `--offers-all` `--verify` `--plan` |
| Hanya buka paket terpanjang | Tidak ada | `--only-longest` |

> Versi Windows saat ini **belum memiliki** flag yang ditambahkan belakangan di versi Mac: `--offers / --offers-all / --only-longest / --allow-15 /
> --probe / --verify / --plan`. Untuk menyelaraskannya, lihat Roadmap di akhir dokumen.

## Mulai cepat (macOS)

```bash
git clone https://github.com/YOUYCG/google-ai-pro-trial-toolkit.git
cd google-ai-pro-trial-toolkit/macos

# Modul billing disiapkan sendiri (lihat di bawah)
mkdir -p _plan_a_lib/modules && cp /path/to/your/module_910.apk _plan_a_lib/modules/

./instalasi-lingkungan-satu-klik.command     # .venv + frida 16.5.9 + adb + hubungkan emulator
./00_pemeriksaan-lingkungan-dan-perbaikan.command # Pemeriksaan ulang
./hanya-pindai-tanpa-order.command     # Hanya pemindaian baca-saja
```

## Mulai cepat (Windows)

```powershell
cd google-ai-pro-trial-toolkit\windows
# Modul billing: letakkan module_910.apk di _plan_a_lib\modules\
instalasi-lingkungan-satu-klik.bat
00_pemeriksaan-lingkungan-dan-perbaikan.bat
hanya-pindai-tanpa-order.bat
```

## Perintah (versi macOS)

```bash
P=./.venv/bin/python

$P pro_trials.py --env --fix      # Pemeriksaan lingkungan + perbaikan otomatis
$P pro_trials.py --list-devices   # Perangkat dan akun
$P pro_trials.py --scan           # Hanya memindai, tanpa membuka checkout
$P pro_trials.py --offers         # Daftar harga: berapa biaya tiap paket setelah masa berlakunya habis
$P pro_trials.py --offers-all     # Semua offer di bawah setiap produk (termasuk yang terbuang oleh deduplikasi)
$P pro_trials.py                  # Semua paket yang tersedia → buka checkout berlapis
$P pro_trials.py --only-longest   # Hanya buka paket terpanjang
$P pro_trials.py --allow-15       # Sertakan paket 15 bulan ke dalam kandidat
$P pro_trials.py --skus a,b       # Tentukan SKU
$P pro_trials.py --probe          # Hanya membaca layar untuk melihat status checkout saat ini
$P pro_trials.py --verify         # Membaca library.db Play untuk verifikasi balik langganan
$P pro_trials.py --plan           # Membaca halaman paket keanggotaan Google One
```

Versi Windows (versi asli) hanya memiliki:

```bat
python pro_trials.py --env --fix
python pro_trials.py --scan
python pro_trials.py
python pro_trials.py --serial 127.0.0.1:16384
python pro_trials.py --list-devices
python pro_trials.py --skus a,b
```

## Struktur direktori

```
google-ai-pro-trial-toolkit/
├─ README.md                      ← File ini
├─ LICENSE                        MIT
├─ .gitattributes                 .bat=CRLF / .command/.sh/.py=LF
├─ .gitignore                     Mengecualikan venv, _env.local.*, *.db, tangkapan layar, *.apk
├─ macos/
│  ├─ instalasi-lingkungan-satu-klik.command / 00_pemeriksaan-lingkungan-dan-perbaikan.command
│  ├─ hanya-pindai-tanpa-order.command / aktifkan-uji-coba-pro-berlapis.command
│  ├─ _common.sh                 Peluncuran dari Finder: melengkapi PATH, mencari python, pause
│  ├─ pro_trials.py              Inti (termasuk daftar harga, pembacaan layar, verifikasi balik)
│  ├─ setup_env.py               .venv / frida / adb / koneksi perangkat
│  ├─ requirements.txt           frida==16.5.9
│  ├─ panduan-penggunaan.md      Penjelasan lengkap: alur, perbedaan, jebakan
│  └─ _plan_a_lib/
│     ├─ multiline_ultra.py      Jembatan Frida + konstruksi BillingFlowParams
│     ├─ plan_a_device.py        adb / root / frida-server / jaringan
│     ├─ plan_a_envcheck.py      Pemeriksaan lingkungan mandiri
│     └─ modules/                Modul billing diletakkan di sini (tidak di-commit)
├─ windows/
│  ├─ instalasi-lingkungan-satu-klik.bat / 00_pemeriksaan-lingkungan-dan-perbaikan.bat
│  ├─ hanya-pindai-tanpa-order.bat / aktifkan-uji-coba-pro-berlapis.bat
│  ├─ pro_trials.py / setup_env.py
│  ├─ panduan-penggunaan.md      Penjelasan asli versi Windows
│  └─ _plan_a_lib/               Sama seperti di atas (implementasi versi Windows)
└─ docs/
   └─ pembayaran-dan-pembatalan.md  Tanggal berakhir tiap paket dan batas akhir pembatalan (contoh yang sudah dianonimkan)
```

## Tentang `module_910.apk`

`_plan_a_lib/modules/module_910.apk` adalah **Play Billing 9.1.0** (proprietary Google), **tidak disertakan** dalam repositori.
Siapkan sendiri dan letakkan di direktori yang sesuai, atau arahkan ke file Anda dengan parameter:

```bash
python _plan_a_lib/multiline_ultra.py --billing-module-source /path/to/module_910.apk --stage inspect
```

Jika tidak ada, pemeriksaan `--env` akan melaporkannya secara jelas.

## Prinsip kerja (ringkas)

`BillingFlowParams.setProductDetailsParamsList()` milik Play menerima **beberapa** `ProductDetailsParams`,
sehingga beberapa offer uji coba gratis dapat dikirim sekaligus dan Play akan memprosesnya sebagai satu pesanan.

Offer uji coba gratis memiliki **dua fase harga**:

```python
phases = row["phases"]
if phases and int(phases[0]["micros"]) == 0:      # Fase ke-0 adalah masa gratis
    months = period_to_months(phases[0]["period"])
    # phases[1] adalah harga resmi setelah uji coba berakhir
```

Menulisnya sebagai `len(phases) == 1` tidak akan menyaring satu pun.

Skrip hanya bertugas "membangun parameter + membuka checkout + memeriksa lewat pembacaan layar", **tidak pernah mengklik tombol beli**.

## Jebakan yang diketahui

| Gejala | Penyebab | Penanganan |
|---|---|---|
| Checkout menampilkan "Tambahkan metode pembayaran" | Uji coba gratis pun tetap membutuhkan metode pembayaran yang valid | Tautkan kartu / PayPal / kode penukaran sendiri di emulator; skrip tidak menyentuh informasi pembayaran |
| Checkout terbuka dengan kode kembali 0 tetapi halaman langsung tertutup | Play menolak pada tahap rendering checkout | Versi Mac memakai `--probe` untuk melihat status; paket 15 bulan diketahui berperilaku seperti ini |
| Halaman Langganan Play kosong | Pembelian lewat lapisan modul Billing, klien Play belum tersinkronisasi | Gunakan versi web `play.google.com/store/account/subscriptions` sebagai acuan |
| `An internal error occurred` | Jaringan emulator terputus (mis. tun Clash dihentikan) | Pulihkan VPN; versi Mac sudah menghapus logika "hentikan paksa aplikasi proxy" |
| Satu mesin muncul dengan beberapa nama perangkat | 16384 / 5555 / emulator-5554 semuanya terhubung | Versi Mac memakai "berhenti begitu satu tersambung" + deduplikasi berdasarkan `ro.serialno` |
| `externally-managed-environment` | Python Homebrew membatasi pip | Versi Mac memakai `.venv` di dalam proyek |

Selengkapnya lihat [macos/panduan-penggunaan.md](macos/panduan-penggunaan.md).

## Privasi dan batas perilaku

Repositori tidak berisi akun, email, nomor kartu, tangkapan layar, maupun database perangkat apa pun; file `_env.local.*` dan
`multiline-ultra-report/` yang dihasilkan saat runtime sudah tercantum di `.gitignore`.

Batas perilaku skrip:

- Tidak mengumpulkan maupun menulis kredensial apa pun; jika muncul "Masukkan kata sandi Anda / Ingat info login saya di perangkat ini", skrip akan berhenti dan meminta Anda memasukkannya sendiri
- Tidak mengklik tombol beli, tidak mengonfirmasi pesanan atas nama Anda
- Selain mengosongkan `http_proxy`, tidak mengubah pengaturan jaringan apa pun, VPN tidak pernah disentuh

## Roadmap

- [ ] Mem-porting balik flag baru versi Mac (`--offers / --offers-all / --only-longest / --allow-15 / --probe / --verify / --plan`) ke `windows/`
- [ ] Mengekstrak `core/` (pemindaian, daftar harga, dan konstruksi parameter Billing yang tidak bergantung platform), kedua platform hanya menyisakan lapisan adaptasi
- [ ] Diagnosis pembacaan layar mendukung antarmuka berbahasa Inggris (`Add payment method` / `Subscribe`)

## License

MIT, lihat [LICENSE](LICENSE). Repositori tidak berisi file proprietary Google apa pun.
