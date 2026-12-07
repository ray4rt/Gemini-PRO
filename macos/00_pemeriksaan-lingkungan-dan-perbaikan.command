#!/bin/bash
# 00_pemeriksaan-lingkungan-dan-perbaikan.command —— jalankan dengan klik ganda di macOS
# Setara dengan versi Windows 00_pemeriksaan-lingkungan-dan-perbaikan.bat
set -u
cd "$(dirname "$0")" || exit 1
# shellcheck disable=SC1091
. ./_common.sh

banner "Pemeriksaan Lingkungan dan Perbaikan (macOS)"
cat <<'TEXT'

  Skrip ini akan:
    1. Memeriksa Python (3.9+)
    2. Memeriksa / memasang frida 16.5.9 (dipasang ke .venv lokal, tidak menyentuh python sistem)
    3. Mencari adb (brew / Android SDK / bawaan MuMu / unduh otomatis platform-tools)
    4. Menemukan emulator beserta akun Google di dalamnya
    5. Memeriksa root / Play Store / Google One / modul penagihan

  Mode perbaikan sudah aktif (--fix).
TEXT
echo

ensure_venv || die "Gagal membuat lingkungan terisolasi"
PY="$(find_python)" || die "python3 tidak ditemukan"
echo "[..] Interpreter yang dipakai: $PY"
"$PY" -V 2>&1 | sed 's/^/     /'
echo

"$PY" pro_trials.py --env --fix
code=$?

echo
echo "------------------------------------------------------------"
if [ "$code" -eq 0 ]; then
  echo "  Lingkungan siap. Langkah berikutnya: klik ganda \"aktifkan-uji-coba-pro-berlapis.command\""
  echo "  Kalau hanya ingin melihat uji coba yang tersedia: klik ganda \"hanya-pindai-tanpa-order.command\""
else
  echo "  Pemeriksaan belum semuanya hijau, tangani sesuai petunjuk di atas lalu jalankan ulang file ini."
  echo "  Penyebab umum: emulator belum dinyalakan / debug ADB belum diaktifkan / belum login akun Google / belum root"
fi
echo "------------------------------------------------------------"
pause_end
exit "$code"
