<!-- windows-original -->
> **Ini panduan asli versi Windows** (`.bat` + `adb.exe`).
> Ringkasan dua platform lihat [README di root](../README.md); versi mac lihat [macos/panduan-penggunaan.md](../macos/panduan-penggunaan.md).

# Uji Coba Gratis Google AI Pro Berlapis

## Untuk apa

Memindai semua uji coba gratis Pro yang masih bisa dipakai di akun, mengurutkannya berdasarkan durasi (yang pendek di depan, yang panjang di belakang), lalu memasukkannya sekaligus ke satu kasir Play yang sama dan mengaktifkan semuanya sekaligus.

**Tagihan hari ini: US$0.00**

**Varian uji coba Pro 15 bulan akan dibuang otomatis** — varian itu gagal saat kasir dibuka, kalau dibiarkan seluruh pesanan ikut gagal.

---

## Pertama kali pakai: jalankan dulu pemeriksaan lingkungan

Klik dua kali **`00_pemeriksaan-lingkungan-dan-perbaikan.bat`**

Skrip ini akan memeriksa dan memperbaiki secara otomatis:

```
1. Versi Python (butuh 3.9+)
2. Apakah frida terinstal (kalau belum, frida==16.5.9 diinstal otomatis)
3. Lokasi adb (kalau tidak ditemukan, platform-tools diunduh otomatis)
4. Perangkat emulator + akun Google yang login di dalamnya
5. Izin root
6. Apakah Play Store / Google One / Google Play Services sudah terinstal
7. Apakah modul penagihan module_910.apk ada
```

Lanjutkan hanya setelah melihat **`[OK] Pemeriksaan lingkungan lolos`**.

**Jika muncul "Akun Google tidak terdeteksi"**, berarti ada masalah dengan lingkungan, periksa sesuai petunjuk:

```
1) Apakah emulator sudah login akun Google (Pengaturan → Akun)
2) Apakah Play Services / Play Store sudah terinstal dan bisa dibuka
3) Apakah emulator bisa terhubung ke internet (buka www.google.com di browser)
4) Jika baru dinyalakan, daftar akun mungkin belum selesai dimuat, tunggu 30 detik lalu jalankan ulang
```

---

## Aktivasi: klik dua kali program utama

Klik dua kali **`aktifkan-uji-coba-pro-berlapis.bat`**

Skrip akan otomatis:

```
1. Menjalankan pemeriksaan lingkungan
2. Menemukan emulator dan akun Google di dalamnya secara otomatis (tidak perlu memasukkan nomor seri)
3. Memindai 18 SKU kandidat
4. Menyaring uji coba gratis + membuang varian 15 bulan + mengurutkan berdasarkan durasi
5. Membuka kasir sekaligus
```

**Lalu kamu lanjutkan secara manual:**

```
1. Periksa kasir "Tagihan hari ini US$0.00"
2. Ketuk [Berlangganan]
3. Halaman konfirmasi akhir muncul (durasi tiap paket + "Batalkan sebelum XX")
4. Ketuk [Berlangganan] sekali lagi
5. Tunggu "Memproses" selesai — 15 detik ini jangan sampai putus internet
```

Kalau hanya ingin melihat uji coba apa saja yang ada, klik dua kali `hanya-pindai-tanpa-order.bat`.

---

## Hasil pengujian nyata (2026-12-04, akun region AS)

```
g1.play.2tb.ai.student   berakhir 2027-12-04   12 bulan
g1.2tb.ai.6months_eft    berakhir 2027-06-04    6 bulan
g1.2tb.ai.4months_eft    berakhir 2027-04-04    4 bulan
g1.play.2tb.ai           berakhir 2027-03-04    3 bulan
g1.2tb.ai.2months_eft    berakhir 2027-02-04    2 bulan
────────────────────────────────────────────────
Tagihan hari ini              US$0.00
Paket Google One saat ini     Google AI Pro (5 TB)
Kapasitas penyimpanan         5 TB (sebelumnya 15 GB)
```

---

## Cara kerja

`BillingFlowParams.setProductDetailsParamsList()` milik Play menerima **beberapa** ProductDetailsParams.

Kirim beberapa SKU uji coba gratis sekaligus, Play menerima semuanya, total harga $0.00, dan semua uji coba berlaku bersamaan.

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

Offer uji coba punya **dua phase** (periode gratis + periode berbayar berikutnya), bukan 1:

```python
phases = row.get("phases")
if phases and int(phases[0].get("micros") or -1) == 0:
    # phases[0] adalah periode gratis, phases[1] barulah $19.99
    picked.append(...)
```

Kalau ditulis `len(phases) == 1`, tidak satu pun akan tersaring.

---

## Jebakan umum

| Gejala | Penyebab | Penanganan |
|---|---|---|
| "Akun Google tidak terdeteksi" | Emulator belum login / Play Services belum terinstal / tidak ada internet | Periksa sesuai petunjuk |
| Kasir menampilkan "dan N lainnya" | Normal, hanya 3 yang ditampilkan terbuka | Abaikan saja, semuanya sudah terpilih |
| Setelah ketuk Berlangganan muncul lagi "Berlangganan" | Itu halaman konfirmasi akhir | Ketuk sekali lagi |
| "Memproses" → "Tidak terhubung ke internet" | **Internet putus saat transaksi, pesanan batal** | Ulangi dari awal, pastikan 15 detik ini stabil |
| "Terjadi masalah di pihak kami" | Pop-up sisa dari kegagalan sebelumnya | Tutup dengan tombol kembali lalu coba lagi |
| Halaman langganan menampilkan "Batalkan sebelum XX" | Tanggal batas pembatalan dihitung dari paket **terpendek** | Normal |
| Beranda One masih menampilkan "Total 15 GB" | Cache aplikasi | Paksa berhenti + hapus StorageDetailsCache lalu buka lagi |

---

## Pengelolaan selanjutnya

Setiap uji coba **diperpanjang sendiri-sendiri**, tanggal kedaluwarsanya berbeda. Contoh:

```
2027-02-04  g1.2tb.ai.2months_eft     →  mulai dikenakan $19.99/bulan
2027-03-04  g1.play.2tb.ai            →  mulai dikenakan $19.99/bulan
2027-04-04  g1.2tb.ai.4months_eft     →  mulai dikenakan $19.99/bulan
2027-06-04  g1.2tb.ai.6months_eft     →  mulai dikenakan $19.99/bulan
2027-12-04  g1.play.2tb.ai.student    →  mulai dikenakan $19.99/bulan
```

Supaya tidak dikenakan biaya: sebelum tiap paket kedaluwarsa, batalkan paket yang bersangkutan satu per satu di `Play → Pembayaran dan langganan → Langganan`.

**Membatalkan langganan ≠ langsung kehilangan manfaat**, manfaat tetap bisa dipakai sampai tanggal kedaluwarsa paket itu.

---

## Prasyarat

```
Windows + Python 3.9+
Emulator Android (MuMu / LDPlayer / BlueStacks), sudah ROOT
Emulator sudah login akun Google
Emulator sudah terinstal Play Store + Google One
Jaringan yang stabil untuk mengakses Google (15 detik transaksi itu sangat penting)
Akun harus [tidak punya langganan Google One aktif sama sekali]
```

---

## Struktur direktori

```
windows\
  00_pemeriksaan-lingkungan-dan-perbaikan.bat   jalankan ini dulu
  aktifkan-uji-coba-pro-berlapis.bat           program utama
  hanya-pindai-tanpa-order.bat               hanya melihat uji coba yang ada
  instalasi-lingkungan-satu-klik.bat          instalasi lingkungan saja (entry point setup_env.py)
  pro_trials.py                logika inti + pemeriksaan lingkungan
  setup_env.py                 instalasi otomatis adb / frida
  panduan-penggunaan.md
  _plan_a_lib\                 Library bridge penagihan Frida (jangan diubah)
    multiline_ultra.py
    plan_a_device.py
    plan_a_envcheck.py
    modules\module_910.apk     Billing 9.1.0, wajib
```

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

**Sudah dibuang: varian 15 bulan** (`g1.2tb.ai.15months_eft`) — varian ini gagal saat kasir dibuka.

Kombinasi yang bisa didapat tiap akun berbeda — yang sudah pernah dipakai tidak akan ditemukan, skrip akan melewatinya otomatis.
