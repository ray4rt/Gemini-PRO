#!/bin/bash
# instalasi-lingkungan-satu-klik.command —— jalankan dengan klik ganda di macOS
# Setara dengan versi Windows instalasi-lingkungan-satu-klik.bat
# Cara pakai: klik ganda = instalasi lengkap; tambah parameter check di baris perintah = hanya memeriksa
set -u
cd "$(dirname "$0")" || exit 1
# shellcheck disable=SC1091
. ./_common.sh

banner "Google AI Pro · Instalasi Lingkungan Satu Klik (macOS)"
cat <<'TEXT'
  [1] Memeriksa Python (3.9+)
  [2] Membuat .venv lokal dan memasang frida 16.5.9
  [3] Mencari adb (brew / Android SDK / bawaan MuMu / unduh otomatis)
  [4] Menghubungkan emulator
  [5] Pemeriksaan lingkungan
TEXT
echo

PY="$(base_python)" || die "python3 tidak ditemukan, jalankan dulu: xcode-select --install"
echo "[1/5] Python: $PY"
"$PY" -V 2>&1 | sed 's/^/      /'
echo

if [ "${1:-}" = "check" ]; then
  echo "[mode check] Hanya memeriksa, tidak memasang"
  echo
  if ! PY2="$(find_python)"; then die "Tidak ada interpreter yang tersedia"; fi
  "$PY2" pro_trials.py --env
  pause_end
  exit $?
fi

# Langkah-langkah berikutnya dilakukan di dalam .venv (agar tidak menimpa frida 17.x yang sudah ada di python sistem)
export PLAN_A_PY_BASE="$PY"
"$PY" setup_env.py
code=$?

echo
echo "------------------------------------------------------------"
if [ "$code" -eq 0 ]; then
  echo "  Lingkungan siap. Langkah berikutnya klik ganda \"00_pemeriksaan-lingkungan-dan-perbaikan.command\" untuk memeriksa ulang,"
  echo "  lalu klik ganda \"aktifkan-uji-coba-pro-berlapis.command\" untuk memulai."
else
  echo "  Instalasi belum selesai, lihat petunjuk di atas. Penyebab umum:"
  echo "    1. Emulator belum dinyalakan / debug ADB belum diaktifkan (MuMu: Pengaturan → Lainnya → aktifkan ADB)"
  echo "    2. Emulator belum di-root (MuMu: Pengaturan → Lainnya → izin ROOT, setelah diaktifkan emulator harus di-restart)"
  echo "    3. Unduhan frida terhalang jaringan: coba jaringan lain lalu jalankan ulang, atau brew install frida"
  echo "    4. Play Store / Google One belum terpasang di emulator"
fi
echo "------------------------------------------------------------"
pause_end
exit "$code"
