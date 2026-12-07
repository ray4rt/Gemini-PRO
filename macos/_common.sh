#!/bin/bash
# _common.sh —— logika startup umum versi mac (di-source oleh tiap file .command, jangan diklik dua kali sendiri)
#
# Mengatasi tiga masalah lama saat dijalankan dengan klik ganda di macOS:
#   1. Shell yang dijalankan Finder hanya membawa PATH yang sangat minimal, sehingga python3 / adb hasil instalasi brew tidak ditemukan
#   2. Nama file berbahasa Mandarin dan path yang mengandung spasi harus dilokalisasi berdasarkan direktori skrip itu sendiri, bukan direktori saat ini
#   3. Jendela langsung tertutup setelah selesai sehingga pesan error tidak terlihat, jadi semua diberi "tekan tombol apa saja untuk menutup" yang seragam

set -u

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR" || exit 1

# Pelengkapan PATH saat dijalankan Finder (Apple Silicon memakai /opt/homebrew, Intel memakai /usr/local)
export PATH="/opt/homebrew/bin:/opt/homebrew/sbin:/usr/local/bin:/usr/local/sbin:$HOME/.local/bin:/opt/homebrew/share/android-commandlinetools/platform-tools:$PATH"

# Path adb yang ditulis pemeriksaan terakhir (versi mac memakai .sh, bukan .bat)
if [ -f "$DIR/_env.local.sh" ]; then
  # shellcheck disable=SC1091
  . "$DIR/_env.local.sh"
fi

export PYTHONIOENCODING=utf-8
export PYTHONUTF8=1
export PYTHONDONTWRITEBYTECODE=1

BANNER_WIDTH=62

banner() {
  local title="$1"
  local line
  line="$(printf "%${BANNER_WIDTH}s" "" | tr ' ' '=')"
  echo "$line"
  echo "  $title"
  echo "$line"
}

pause_end() {
  echo
  if [ -t 0 ]; then
    read -r -n 1 -s -p "Tekan tombol apa saja untuk menutup jendela ..." || true
    echo
  fi
}

# Cari python3 >=3.9; base_python mencetak hasilnya ke stdout
base_python() {
  local c
  for c in /opt/homebrew/bin/python3.13 /opt/homebrew/bin/python3.12 /opt/homebrew/bin/python3.11 \
           /opt/homebrew/bin/python3.10 /opt/homebrew/bin/python3 \
           /usr/local/bin/python3.13 /usr/local/bin/python3.12 /usr/local/bin/python3.11 \
           /usr/local/bin/python3.10 /usr/local/bin/python3 \
           python3.13 python3.12 python3.11 python3.10 python3; do
    if command -v "$c" >/dev/null 2>&1; then
      if "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1; then
        command -v "$c"
        return 0
      fi
    fi
  done
  return 1
}

# Utamakan .venv bawaan proyek (frida 16.x terpasang di lingkungan terisolasi, tidak mengotori python sistem)
find_python() {
  if [ -x "$DIR/.venv/bin/python" ]; then
    echo "$DIR/.venv/bin/python"
    return 0
  fi
  base_python
}

# Jika belum ada .venv, buat satu (frida dipasang ke dalamnya oleh pro_trials.py --fix / setup_env.py)
ensure_venv() {
  if [ -x "$DIR/.venv/bin/python" ]; then
    return 0
  fi
  local base
  if ! base="$(base_python)"; then
    echo "[X] python3 tidak ditemukan (butuh 3.9 atau lebih baru)"
    echo "    Pasang dulu satu: xcode-select --install   atau   brew install python@3.12"
    return 1
  fi
  echo "[..] Membuat lingkungan terisolasi .venv (pertama kali sekitar 10 detik, hanya sekali)"
  if ! "$base" -m venv "$DIR/.venv" >/dev/null 2>&1; then
    echo "[X] Gagal membuat .venv: $base -m venv .venv"
    echo "    Coba perbaiki pip dulu: $base -m ensurepip --upgrade"
    return 1
  fi
  echo "[OK] Lingkungan terisolasi siap: $DIR/.venv"
  return 0
}

# Jalur keluar seragam untuk "dependensi tidak ditemukan, lalu keluar"
die() {
  echo
  echo "[X] $*"
  pause_end
  exit 1
}
