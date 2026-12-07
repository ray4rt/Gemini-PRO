#!/bin/bash
# aktifkan-uji-coba-pro-berlapis.command —— jalankan dengan klik ganda di macOS
# Setara dengan versi Windows aktifkan-uji-coba-pro-berlapis.bat
set -u
cd "$(dirname "$0")" || exit 1
# shellcheck disable=SC1091
. ./_common.sh

banner "Google AI Pro · Uji Coba Gratis Berlapis (macOS)"
cat <<'TEXT'
  Yang harus dibayar hari ini: US$0.00
  Tombol [Berlangganan] di halaman checkout harus kamu ketuk sendiri dua kali
  Selama 15 detik "Sedang diproses", jangan putuskan internet, jangan kunci layar, dan jangan biarkan Mac tidur
TEXT
echo

# Mencegah Mac tertidur selama 15 detik pemrosesan itu sehingga order batal
if command -v caffeinate >/dev/null 2>&1; then
  caffeinate -dimsu -w $$ &
  CAFFEINATE_PID=$!
  trap 'kill "$CAFFEINATE_PID" 2>/dev/null' EXIT
  echo "[OK] Tidur dicegah sementara (caffeinate, proses $CAFFEINATE_PID)"
else
  echo "[!]  caffeinate tidak ditemukan, sebaiknya perpanjang durasi tidur secara manual di \"Pengaturan Sistem → Layar Terkunci\""
fi
echo

ensure_venv || die "Gagal membuat lingkungan terisolasi"
PY="$(find_python)" || die "Tidak ada python3 yang tersedia; klik ganda dulu \"instalasi-lingkungan-satu-klik.command\""
"$PY" pro_trials.py "$@"
code=$?

echo
echo "------------------------------------------------------------"
case "$code" in
  0) echo "  Halaman checkout sudah dibuka. Periksa jumlahnya di emulator lalu ketuk sendiri tombol [Berlangganan] dua kali." ;;
  1) echo "  Eksekusi terhenti: lihat petunjuk [X] / [!] di atas." ;;
  *) echo "  Kode keluar $code." ;;
esac
echo "------------------------------------------------------------"
pause_end
exit "$code"
