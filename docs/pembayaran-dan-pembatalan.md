# Kalender berakhirnya uji coba dan tanggal penagihan

> **Terakhir diperbarui: 2026-12-06**
> Paket gratis `g1.2tb.ai.18months_eft` sudah ditarik dari akun — produknya masih ada, tetapi hanya tersisa offer dasar `US$19.99/bulan`,
> tanpa masa gratis. Masa gratis terpanjang yang saat ini bisa didapatkan adalah **15 bulan** (`g1.2tb.ai.15months_eft`, teruji bisa dibuka):
>
> | Paket | Gratis sampai | Setelah itu | Tanggal pembatalan yang perlu diingat |
> |---|---|---|---|
> | `g1.2tb.ai.15months_eft` (memerlukan `--allow-15`) | **2028-03-06** | US$19.99/bulan | Sebelum 2028-03-03 |
> | `g1.2tb.ai.12months_eft` / `subs_variant` / `student` | 2027-12-06 | US$19.99/bulan | Sebelum 2027-12-03 |
>
> Kalender 9 paket di bawah ini adalah snapshot pukul 02:20, dipertahankan sebagai pembanding.

> Data berasal dari kueri nyata `pro_trials.py --offers` pada 2026-12-06 terhadap akun you@example.com.
> Ke-9 paket semuanya "gratis N bulan → setelah itu US$19.99 per bulan", **selama masa gratis dikenakan biaya US$0.00**.

## Kesimpulan satu kalimat

Menggabungkan 9 paket **tidak menjumlahkan durasi gratisnya** (manfaat hanya dihitung berdasarkan paket terpanjang = 18 bulan),
tetapi **menanam 9 titik penagihan langganan berbayar yang masing-masing berdiri sendiri**. Kalau semuanya lupa dibatalkan → US$179.91 per bulan.

## Linimasa penagihan (urut tanggal)

| Tanggal berakhir | Paket yang mulai ditagih pada hari itu | Sekali bayar | Kumulatif per bulan | Batas akhir pembatalan |
|---|---|---|---|---|
| 2027-02-06 | `g1.2tb.ai.2months_eft` | US$19.99 × 1 | US$19.99 | Sebelum 2027-02-03 |
| 2027-03-06 | `g1.2tb.ai.3months_eft`<br>`g1.play.2tb.ai` | US$19.99 × 2 | US$59.97 | Sebelum 2027-03-03 |
| 2027-04-06 | `g1.2tb.ai.4months_eft` | US$19.99 × 1 | US$79.96 | Sebelum 2027-04-03 |
| 2027-06-06 | `g1.2tb.ai.6months_eft` | US$19.99 × 1 | US$99.95 | Sebelum 2027-06-03 |
| 2027-12-06 | `g1.2tb.ai.12months_eft`<br>`g1.2tb.ai.subs_variant`<br>`g1.play.2tb.ai.student` | US$19.99 × 3 | US$159.92 | Sebelum 2027-12-03 |
| 2028-06-06 | `g1.2tb.ai.18months_eft` | US$19.99 × 1 | US$179.91 | Sebelum 2028-06-03 |

## Cara paling praktis kalau hanya mau gratis 18 bulan

| Paket yang dibuka | Gratis sampai | Setelah itu per bulan | Yang perlu diingat |
|---|---|---|---|
| **Hanya `g1.2tb.ai.18months_eft` satu paket** | 2028-06-06 | US$19.99 (1 tagihan) | Batalkan sebelum 2028-06-03 |
| Semua 9 paket (perilaku default skrip saat ini) | 2028-06-06 (sama!) | Hingga US$179.91 (9 tagihan) | Batalkan masing-masing pada 6 tanggal berbeda |

Durasi gratisnya sama panjang, risikonya 9 kali lipat.

## Cara membatalkan (tidak memengaruhi manfaat yang sudah didapatkan)

```
Di emulator: Play Store → ketuk foto profil di kanan atas → Pembayaran dan langganan → Langganan
           → pilih item yang sesuai → Batalkan langganan → pilih alasan → Konfirmasi
```

- Setelah dibatalkan, paket **tetap bisa dipakai sampai tanggal berakhirnya**, hanya saja tidak lagi diperpanjang otomatis
- Google biasanya mengirim email pengingat sekitar 7 hari sebelum uji coba berakhir; pastikan email yang diisi bisa menerima pesan
- Membatalkan hanya beberapa paket tidak ada gunanya — paket yang tidak dibatalkan tetap ditagih

## Prasyarat: wajib menautkan metode pembayaran dulu

Play mewajibkan uji coba gratis pun memiliki metode pembayaran yang valid (kartu / PayPal / kode penukaran).
Begitu ditautkan, "lupa membatalkan" benar-benar akan memotong uang, jadi pikirkan dulu baik-baik sebelum menempuh jalur ini:

```
Bersedia mencatat + memasang 6 pengingat  → buka hanya paket 18 bulan, paling menguntungkan
Hanya mau mencoba satu bulan dulu         → buka hanya g1.2tb.ai.2months_eft, paling cepat berakhir dan paling mudah diingat
Sama sekali tidak mau tertagih             → jangan menautkan kartu, jangan buka satu paket pun (ini kondisi saat ini)
```
