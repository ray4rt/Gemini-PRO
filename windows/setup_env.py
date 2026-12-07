"""setup_env.py — Menyiapkan lingkungan kerja sekali klik (Python + frida + adb + koneksi emulator)

Melakukan empat hal:
  1. Memeriksa versi Python
  2. Menginstal frida 16.5.9 (wajib untuk injeksi skrip; 17.x menghapus Java bridge, jadi tidak bisa dipakai)
  3. Mencari adb: variabel lingkungan → PATH → adb bawaan MuMu → jika tidak ada, unduh platform-tools otomatis
  4. Menghubungkan emulator dan menjalankan pemeriksaan mandiri pro0.py --check

Penggunaan: klik dua kali instalasi-lingkungan-satu-klik.bat, atau python setup_env.py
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
ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"D:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"D:\Program Files\Netease\MuMu\nx_device\12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
    os.path.expandvars(r"%USERPROFILE%\AppData\Local\Android\Sdk\platform-tools\adb.exe"),
]
PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"


def step(msg):
    print(f"\n▶ {msg}", flush=True)


def ok(msg):
    print(f"   ✅ {msg}", flush=True)


def warn(msg):
    print(f"   ⚠️  {msg}", flush=True)


def die(msg):
    print(f"\n❌ {msg}", flush=True)
    sys.exit(1)


def check_python():
    step("Memeriksa Python")
    v = sys.version_info
    print(f"   {platform.python_version()}  ({platform.architecture()[0]})")
    if v < (3, 9):
        die("Versi Python terlalu rendah, instal 3.10 atau yang lebih baru: https://www.python.org/downloads/")
    ok("Python tersedia")


def install_frida():
    step("Menginstal frida 16.5.9 (wajib untuk injeksi)")
    try:
        import frida
        if frida.__version__.startswith("16."):
            ok(f"frida {frida.__version__} sudah terinstal")
            return
        warn(f"Saat ini frida {frida.__version__}, 17.x tidak bisa dipakai, sedang menurunkan versi…")
    except Exception:
        pass

    cmds = [
        [sys.executable, "-m", "pip", "install", "--no-cache-dir", "frida==16.5.9"],
        [sys.executable, "-m", "pip", "install", "--no-cache-dir",
         "-i", "https://pypi.tuna.tsinghua.edu.cn/simple", "frida==16.5.9"],
    ]
    for c in cmds:
        print("   " + " ".join(c[2:]))
        r = subprocess.run(c, capture_output=True, text=True, errors="ignore")
        if r.returncode == 0:
            break
        print("   " + (r.stderr or r.stdout).strip().splitlines()[-1][:160])
    try:
        import importlib
        import frida
        importlib.reload(frida)
        ok(f"frida {frida.__version__} selesai diinstal")
    except Exception as e:
        die(f"Instalasi frida gagal: {e}\n   Jalankan manual: pip install frida==16.5.9")


def download_platform_tools():
    dest = BASE / "platform-tools"
    print(f"   Mengunduh platform-tools ke {dest}")
    tmp = Path(tempfile.gettempdir()) / "platform-tools.zip"
    with urllib.request.urlopen(PLATFORM_TOOLS_URL, timeout=180) as r, open(tmp, "wb") as f:
        f.write(r.read())
    with zipfile.ZipFile(tmp) as z:
        z.extractall(BASE)
    tmp.unlink(missing_ok=True)
    adb = dest / "adb.exe"
    if adb.exists():
        ok(f"platform-tools siap: {adb}")
        return str(adb)
    die("adb.exe tidak ditemukan setelah platform-tools diekstrak")


def find_adb():
    step("Mencari adb")
    for c in ADB_CANDIDATES:
        if not c:
            continue
        if c in ("adb", "adb.exe"):
            continue
        if Path(c).exists():
            ok(f"Menggunakan {c}")
            return c
    w = shutil.which("adb")
    if w:
        ok(f"Menggunakan {w} dari PATH")
        return w
    warn("adb tidak ditemukan, mulai mengunduh otomatis")
    return download_platform_tools()


def connect_emulator(adb):
    step("Menghubungkan emulator")
    ports = ["16384", "7555", "16416", "21503", "62001"]
    for p in ports:
        subprocess.run([adb, "connect", f"127.0.0.1:{p}"], capture_output=True, text=True, errors="ignore")
    out = subprocess.run([adb, "devices"], capture_output=True, text=True, errors="ignore").stdout
    devices = [l.split("\t")[0] for l in out.splitlines()[1:] if "\tdevice" in l]
    if not devices:
        warn("Tidak ada perangkat yang tersambung. Pastikan MuMu sudah berjalan dan ADB debugging sudah diaktifkan di pengaturan")
        print("   " + out.strip().replace("\n", "\n   "))
        return None
    ok(f"Tersambung: {', '.join(devices)}")
    return devices[0]


def run_check(adb, serial):
    step("Menjalankan pemeriksaan mandiri lingkungan (pro0.py --check)")
    env = dict(os.environ)
    env["ADB_PATH"] = adb
    env["PYTHONIOENCODING"] = "utf-8"
    r = subprocess.run([sys.executable, "pro0.py", "--check"], cwd=str(BASE),
                       env=env, capture_output=True, encoding="utf-8", errors="ignore")
    print(r.stdout.strip() or r.stderr.strip())
    return r.returncode == 0


def main():
    print("=" * 60)
    print("  Google Ultra / Pro pesan sekali klik · Instalasi lingkungan")
    print("=" * 60)
    check_python()
    install_frida()
    adb = find_adb()
    serial = connect_emulator(adb)

    if serial:
        good = run_check(adb, serial)
        print("\n" + "=" * 60)
        if good:
            print("  ✅ Lingkungan siap, klik dua kali \"aktifkan-uji-coba-pro-berlapis.bat\" untuk mulai memesan")
        else:
            print("  ⚠️  Pemeriksaan mandiri belum semuanya lolos, tangani sesuai petunjuk di atas (biasanya Play Store belum berjalan)")
        print("=" * 60)
    else:
        print("\nSetelah MuMu terinstal dan ADB debugging diaktifkan, jalankan lagi skrip ini.")


if __name__ == "__main__":
    main()
