#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""setup_env.py —— menyiapkan lingkungan runtime dengan satu klik (versi macOS)

Melakukan lima hal:
  1. Memeriksa versi Python (3.9+)
  2. Membuat .venv lokal, lalu memasang frida 16.5.9 ke dalamnya (17.x menghapus Java bridge sehingga skrip tidak bisa jalan)
     —— dipasang ke .venv untuk menghindari externally-managed-environment milik Homebrew, dan tidak mengotori sistem
  3. Mencari adb: variabel lingkungan → PATH → brew / Android SDK / bawaan MuMu Pro → kalau tidak ada semua, unduh otomatis
     platform-tools-latest-darwin.zip
  4. Menghubungkan emulator (mencoba port satu per satu, berhenti begitu satu terhubung, supaya tidak muncul banyak perangkat duplikat)
  5. Menjalankan pemeriksaan mandiri pro_trials.py --env --fix dengan python di dalam .venv

Cara pakai:
    Klik ganda "instalasi-lingkungan-satu-klik.command", atau  python3 setup_env.py
"""

import os
import platform
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
VENV = BASE / ".venv"
VENV_PY = VENV / "bin" / "python"
REQUIRED_FRIDA = "16.5.9"
PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-darwin.zip"

MUMU_ADB = "/Applications/MuMuPlayer.app/Contents/MacOS/MuMuEmulator.app/Contents/MacOS/tools/adb"

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    os.environ.get("ANDROID_HOME", ""),
    os.environ.get("ANDROID_SDK_ROOT", ""),
    str(BASE / "platform-tools" / "adb"),
    str(Path.home() / "Library" / "Android" / "sdk" / "platform-tools" / "adb"),
    "/opt/homebrew/bin/adb",
    "/usr/local/bin/adb",
    "/opt/homebrew/share/android-commandlinetools/platform-tools/adb",
    MUMU_ADB,
]

ADB_SCAN_PATTERNS = ("platform-tools/adb", "*/platform-tools/adb", "*/*/platform-tools/adb")
EMU_PORTS = ("16384", "16416", "16448", "7555", "6555", "5555", "62001", "21503")


def step(msg):
    print(f"\n▶ {msg}", flush=True)


def ok(msg):
    print(f"   ✅ {msg}", flush=True)


def warn(msg):
    print(f"   ⚠️  {msg}", flush=True)


def die(msg):
    print(f"\n❌ {msg}", flush=True)
    sys.exit(1)


def run(cmd, timeout=180):
    return subprocess.run(cmd, capture_output=True, text=True, errors="ignore", timeout=timeout)


def check_python():
    step("Memeriksa Python")
    v = sys.version_info
    print(f"   {platform.python_version()}  ({platform.machine()})  {sys.executable}")
    if v < (3, 9):
        die("Versi Python terlalu rendah, pasang 3.10+: xcode-select --install  atau  brew install python@3.12")
    if platform.machine() and platform.machine() not in ("arm64", "x86_64"):
        warn(f"Arsitektur CPU yang belum dikenal: {platform.machine()}")
    ok("Python tersedia")


def ensure_venv():
    step("Menyiapkan lingkungan terisolasi .venv")
    if VENV_PY.exists():
        out = run([str(VENV_PY), "-V"]).stdout.strip()
        ok(f"Sudah ada: {VENV}  ({out})")
        return str(VENV_PY)
    print(f"   Membuat {VENV}")
    r = run([sys.executable, "-m", "venv", str(VENV)], timeout=300)
    if r.returncode != 0 or not VENV_PY.exists():
        tail = (r.stderr or r.stdout).strip().splitlines()[-2:]
        die("Gagal membuat .venv: %s\n   Perbaiki pip dulu: %s -m ensurepip --upgrade"
            % (" / ".join(tail), sys.executable))
    ok(f"Sudah dibuat: {VENV_PY}")
    return str(VENV_PY)


def venv_frida_version(py):
    code = "import frida;print(frida.__version__)"
    r = run([py, "-c", code], timeout=120)
    return r.stdout.strip() if r.returncode == 0 else ""


def install_frida(py):
    step(f"Memasang frida {REQUIRED_FRIDA} (wajib untuk injeksi)")
    ver = venv_frida_version(py)
    if ver.startswith("16."):
        ok(f"frida {ver} sudah terpasang")
        return
    if ver:
        warn(f"Saat ini frida {ver}, 17.x tidak bisa dipakai, pasang ulang 16.5.9")

    base = ["-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check",
            "--upgrade", f"frida=={REQUIRED_FRIDA}"]
    variants = [
        (base, "sumber default"),
        (base + ["-i", "https://pypi.tuna.tsinghua.edu.cn/simple"], "mirror Tsinghua"),
        (base + ["-i", "https://mirrors.aliyun.com/pypi/simple/"], "mirror Alibaba Cloud"),
    ]
    for extra, label in variants:
        print(f"   pip install frida=={REQUIRED_FRIDA} ({label})")
        r = run([py] + extra, timeout=1800)
        if r.returncode == 0:
            break
        tail = (r.stderr or r.stdout).strip().splitlines()
        if tail:
            print("   " + tail[-1][:180])
    ver = venv_frida_version(py)
    if ver.startswith("16."):
        ok(f"frida {ver} selesai dipasang")
        return
    die("Gagal memasang frida: %s\n   Jalankan manual: %s -m pip install frida==%s"
        % (ver or "tidak diketahui", py, REQUIRED_FRIDA))


def scan_for_adb():
    roots = [
        Path.home() / "Library" / "Android",
        Path.home() / "Downloads",
        Path.home() / "Documents",
        Path.home() / "Android",
        Path.home() / "dev",
        Path("/opt/homebrew/share"),
        Path("/usr/local/share"),
    ]
    for root in roots:
        if not root.is_dir():
            continue
        for pattern in ADB_SCAN_PATTERNS:
            try:
                for hit in root.glob(pattern):
                    if hit.is_file() and os.access(str(hit), os.X_OK):
                        return str(hit)
            except (OSError, ValueError):
                continue
    return ""


def download_platform_tools():
    dest = BASE / "platform-tools"
    print(f"   Mengunduh platform-tools ke {dest}")
    tmp = Path(tempfile.gettempdir()) / "platform-tools-darwin.zip"
    try:
        with urllib.request.urlopen(PLATFORM_TOOLS_URL, timeout=300) as r, open(tmp, "wb") as f:
            f.write(r.read())
    except Exception as exc:
        die("Gagal mengunduh: %s\n   Kalau di mac ada proxy, jangan lewat python urllib, langsung saja:"
            "brew install --cask android-platform-tools" % exc)
    with zipfile.ZipFile(tmp) as z:
        z.extractall(BASE)
    tmp.unlink(missing_ok=True)
    adb = dest / "adb"
    if adb.exists():
        adb.chmod(0o755)
        ok(f"platform-tools siap: {adb}")
        return str(adb)
    die("adb tidak ditemukan setelah platform-tools diekstrak")


def find_adb():
    step("Mencari adb")
    for c in ADB_CANDIDATES:
        if not c:
            continue
        p = Path(c)
        if p.is_dir():                       # ANDROID_HOME adalah direktori, tambahkan satu lapis ke bawah
            p = p / "platform-tools" / "adb"
        if p.is_file() and os.access(str(p), os.X_OK):
            ok(f"Memakai {p}")
            return str(p)
    w = shutil.which("adb")
    if w:
        ok(f"Memakai yang ada di PATH: {w}")
        return w
    hit = scan_for_adb()
    if hit:
        ok(f"Ditemukan lewat pemindaian: {hit}")
        return hit
    if Path(MUMU_ADB).is_file():
        ok(f"Memakai bawaan MuMu Pro: {MUMU_ADB}")
        return MUMU_ADB
    warn("adb tidak ditemukan, mulai mengunduh platform-tools secara otomatis")
    return download_platform_tools()


def connect_emulator(adb):
    step("Menghubungkan emulator")
    def devices():
        r = run([adb, "devices"], timeout=30)
        return [l.split("\t")[0].strip()
                for l in r.stdout.splitlines()[1:] if "\tdevice" in l]

    got = devices()
    if got:
        ok(f"Sudah terhubung: {', '.join(got)}")
        return got[0]

    for port in EMU_PORTS:
        run([adb, "connect", f"127.0.0.1:{port}"], timeout=15)
        got = devices()
        if got:
            ok(f"Sudah terhubung ke 127.0.0.1:{port}: {got[0]}")
            return got[0]
    warn("Tidak ada perangkat yang terhubung. Pastikan emulator sudah dinyalakan dan debug ADB sudah diaktifkan di pengaturan")
    print("   Kalau adb MuMu dan adb brew berebut port 5037, jalankan dulu:")
    print(f"     {adb} kill-server")
    return None


def run_check(adb, py):
    step("Menjalankan pemeriksaan mandiri lingkungan (pro_trials.py --env --fix)")
    env = dict(os.environ)
    env["ADB_PATH"] = adb
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    r = subprocess.run([py, "pro_trials.py", "--env", "--fix"], cwd=str(BASE),
                       env=env, capture_output=True, text=True, errors="ignore")
    out = (r.stdout or "") + (r.stderr or "")
    print(out.strip())
    return r.returncode == 0


def fix_permissions():
    """Memastikan file .command bisa dieksekusi dengan klik ganda (file yang diambil dari arsip/penyimpanan cloud sering kehilangan bit eksekusi)."""
    changed = []
    for f in BASE.glob("*.command"):
        mode = f.stat().st_mode
        if not mode & 0o100:
            f.chmod(mode | 0o755)
            changed.append(f.name)
    for f in (BASE / "_common.sh",):
        if f.exists() and not f.stat().st_mode & 0o100:
            f.chmod(0o755)
            changed.append(f.name)
    if changed:
        ok("Izin eksekusi sudah ditambahkan: %s" % ", ".join(changed))


def main():
    print("=" * 62)
    print("  Google AI Pro / Ultra Uji Coba Berlapis · Instalasi Lingkungan (macOS)")
    print("=" * 62)
    check_python()
    py = ensure_venv()
    install_frida(py)
    adb = find_adb()
    fix_permissions()
    serial = connect_emulator(adb)

    print()
    print("=" * 62)
    if not serial:
        print("  ⚠️  Emulator belum terhubung. Pasang emulator dan aktifkan debug ADB, lalu jalankan ulang file ini.")
        print("=" * 62)
        return 1

    good = run_check(adb, py)
    print("=" * 62)
    if good:
        print("  ✅ Lingkungan siap. Langkah berikutnya klik ganda \"00_pemeriksaan-lingkungan-dan-perbaikan.command\" untuk memeriksa ulang,")
        print("     lalu klik ganda \"aktifkan-uji-coba-pro-berlapis.command\" untuk mulai mengaktifkan.")
    else:
        print("  ⚠️  Pemeriksaan mandiri belum semuanya hijau, tangani sesuai petunjuk [X] / [!] di atas.")
    print("=" * 62)
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())
