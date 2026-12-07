# Catatan Terjemahan — google-ai-pro-trial-toolkit (Bahasa Indonesia)

## Sumber

- Arsip yang diunggah pengguna: `google-ai-pro-trial-toolkit-main.zip`
  (folder di dalam arsip: `google-ai-pro-trial-toolkit-main/`)
- Salinan asli yang tidak diubah ada di
  `~/workspace/google-ai-pro-trial-toolkit-original/google-ai-pro-trial-toolkit-main`
  (hanya dipakai sebagai pembanding).

## Ruang lingkup

Hanya teks yang dibaca manusia yang diterjemahkan dari Mandarin (dan teks
Inggris yang tampil ke pengguna) ke Bahasa Indonesia. **Logika tidak diubah**:
identifier, nama fungsi/kelas/variabel, konstanta, SKU/ID produk, nama paket,
path file (kecuali file yang diganti nama di bawah), query SQL, URL, port,
batas versi, kunci JSON, struktur state file, nama/pilihan argumen CLI, dan
alur kontrol semuanya tetap sama.

Varian `macos/` dan `windows/` tetap terpisah dan diterjemahkan
masing-masing — keduanya tidak digabung. Perbedaannya dipertahankan
(misalnya `macos/pro_trials.py` 1170 baris, `windows/pro_trials.py`
609 baris).

## File yang diganti nama (lama → baru)

| Lama | Baru |
|---|---|
| `docs/付费与取消.md` | `docs/pembayaran-dan-pembatalan.md` |
| `macos/00_环境自检与修复.command` | `macos/00_pemeriksaan-lingkungan-dan-perbaikan.command` |
| `macos/一键安装环境.command` | `macos/instalasi-lingkungan-satu-klik.command` |
| `macos/使用说明.md` | `macos/panduan-penggunaan.md` |
| `macos/只扫描_不开单.command` | `macos/hanya-pindai-tanpa-order.command` |
| `macos/开通Pro试用叠加.command` | `macos/aktifkan-uji-coba-pro-berlapis.command` |
| `windows/00_环境自检与修复.bat` | `windows/00_pemeriksaan-lingkungan-dan-perbaikan.bat` |
| `windows/一键安装环境.bat` | `windows/instalasi-lingkungan-satu-klik.bat` |
| `windows/使用说明.md` | `windows/panduan-penggunaan.md` |
| `windows/只扫描_不开单.bat` | `windows/hanya-pindai-tanpa-order.bat` |
| `windows/开通Pro试用叠加.bat` | `windows/aktifkan-uji-coba-pro-berlapis.bat` |

Semua referensi ke nama lama di README, dokumen, dan script sudah diperbarui
ke nama baru. Tidak ada lagi referensi ke nama file Mandarin lama di repo ini.

## File yang diterjemahkan

- Dokumen: `README.md`, `docs/pembayaran-dan-pembatalan.md`,
  `macos/panduan-penggunaan.md`, `windows/panduan-penggunaan.md`,
  `macos/_plan_a_lib/modules/README.md`,
  `windows/_plan_a_lib/modules/README.md`
- Python (10 file): `macos/pro_trials.py`, `macos/setup_env.py`,
  `macos/_plan_a_lib/multiline_ultra.py`, `macos/_plan_a_lib/plan_a_device.py`,
  `macos/_plan_a_lib/plan_a_envcheck.py`, dan padanannya di `windows/`
- Script: `macos/_common.sh`, keempat `.command` di `macos/`, keempat `.bat`
  di `windows/`
- Konfigurasi: komentar `.gitignore` dan `.gitattributes`,
  komentar `macos/requirements.txt` (baris `frida==16.5.9` tidak diubah)
- Tidak diubah: `LICENSE` (tetap persis seperti aslinya).

## Cara menjalankan

Sama seperti README aslinya:

- **macOS:** buka `macos/instalasi-lingkungan-satu-klik.command` untuk
  memasang lingkungan, lalu jalankan
  `macos/aktifkan-uji-coba-pro-berlapis.command`. Untuk pemeriksaan saja:
  `macos/00_pemeriksaan-lingkungan-dan-perbaikan.command` atau
  `macos/hanya-pindai-tanpa-order.command`.
- **Windows:** buka `windows/instalasi-lingkungan-satu-klik.bat` untuk
  memasang lingkungan, lalu jalankan
  `windows/aktifkan-uji-coba-pro-berlapis.bat`. Untuk pemeriksaan saja:
  `windows/00_pemeriksaan-lingkungan-dan-perbaikan.bat` atau
  `windows/hanya-pindai-tanpa-order.bat`.
- Detail lengkap ada di `README.md`, `macos/panduan-penggunaan.md`,
  dan `windows/panduan-penggunaan.md`.

## Verifikasi

- `python3 -m py_compile` — **lolos untuk semua 10 file Python**
  (5 di `macos/`, 5 di `windows/`).
- `bash -n` — **lolos** untuk `macos/_common.sh` dan keempat `.command`.
- Struktur `.bat` Windows utuh (label `:HAVEPY`, `:SETUPFAIL`,
  `:CHECKONLY` ada; CRLF terjaga).
- Tidak ada tool yang dijalankan ke perangkat/emulator, tidak ada
  `pip install`, dan tidak ada logika injeksi/checkout/uji coba yang
  dieksekusi — hanya pemeriksaan kompilasi/sintaks.

## Pengecualian: karakter Mandarin yang sengaja dipertahankan

Pemindaian akhir (regex U+4E00–U+9FFF) menemukan karakter Mandarin hanya di
2 file, dan keduanya disengaja karena mengubahnya akan merusak fungsi:

1. **`macos/pro_trials.py` — 43 baris.** Ini adalah konstanta pencocok teks
   layar perangkat (`PAY_HINTS`, `CARD_HINTS`, `TRIAL_HINTS`, `"开始日期"`,
   `"输入您的密码"`, `"免费试用"`, `"添加付款方式"`, dll.) beserta kutipan
   teks layar yang sama di komentar/pesan. String ini harus sama persis
   dengan teks UI berbahasa Mandarin di layar emulator — menerjemahkannya
   akan merusak deteksi layar (`probe_checkout`, `screen_timeline`,
   `read_plan`). Kalimat penjelas di sekitarnya sudah berbahasa Indonesia.
   (Varian `windows/pro_trials.py` tidak memakai pencocok ini, jadi di sana
   0 karakter Mandarin tersisa.)
2. **`.gitignore` — 1 baris (`截图/`).** Ini pola nama direktori literal,
   bukan komentar; menerjemahkannya akan merusak aturan ignore.

## Keputusan terjemahan / catatan

- "档" (tier/paket uji coba) → "paket" secara konsisten
  ("paket 15 bulan", "9 paket"); "叠加" → "berlapis".
- "收银台" → "kasir" (di `windows/`) / "checkout" (di `macos/` dan dokumen);
  "白嫖" (slang "dapat gratis") diterjemahkan netral sebagai
  "hanya mau gratis 18 bulan".
- Harga dipertahankan persis (`US$19.99`, `US$0.00`, dst. — tetap memakai
  titik, bukan koma desimal Indonesia); semua SKU, tanggal, angka, nama
  produk, `WITHOUT_PRORATION`, dan kode respons tidak diubah.
- Label mirror pip diterjemahkan (`默认` → `default`,
  `清华镜像` → `mirror Tsinghua`, `阿里云镜像` → `mirror Alibaba Cloud`);
  URL tidak berubah.
- Anomali dari sumber asli (bukan akibat terjemahan, dibiarkan apa adanya
  supaya logika tidak berubah):
  - `windows/setup_env.py` dan `windows/instalasi-lingkungan-satu-klik.bat`
    merujuk ke `pro0.py`, padahal file itu tidak ada di `windows/`
    (kemungkinan referensi usang).
  - `windows/_plan_a_lib/plan_a_envcheck.py` dan `windows/pro_trials.py`
    sempat menyebut `01_环境自检与修复.bat`, padahal file sebenarnya
    berawalan `00_`; di versi ini referensinya sudah diarahkan ke
    `00_pemeriksaan-lingkungan-dan-perbaikan.bat`.
  - Referensi `21_` di `windows/instalasi-lingkungan-satu-klik.bat`
    diarahkan ke `aktifkan-uji-coba-pro-berlapis.bat` karena tidak ada file
    berawalan `21_` di `windows/`.
  - Referensi `INSTALL.md` dipertahankan apa adanya (file itu memang tidak
    ada di repo).
