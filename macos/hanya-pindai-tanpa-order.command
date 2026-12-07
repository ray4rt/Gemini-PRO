#!/bin/bash
# hanya-pindai-tanpa-order.command —— jalankan dengan klik ganda di macOS
# Setara dengan versi Windows hanya-pindai-tanpa-order.bat
# Hanya memeriksa uji coba gratis apa saja yang ada di akun, tidak pernah membuka halaman checkout
set -u
cd "$(dirname "$0")" || exit 1
# shellcheck disable=SC1091
. ./_common.sh

banner "Hanya Pindai · Tanpa Order (macOS)"
echo "Kueri hanya-baca: tidak akan membuka halaman checkout, tidak akan menghasilkan order apa pun."
echo

ensure_venv || die "Gagal membuat lingkungan terisolasi"
PY="$(find_python)" || die "python3 tidak ditemukan, klik ganda dulu \"instalasi-lingkungan-satu-klik.command\""
"$PY" pro_trials.py --scan
code=$?
echo
pause_end
exit "$code"
