#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pemeriksaan mandiri dan perbaikan otomatis lingkungan Plan A.

Dipanggil oleh 00_pemeriksaan-lingkungan-dan-perbaikan.bat. Item yang diperiksa:
  Versi Python, frida 16.x, adb, koneksi emulator/perangkat fisik, root, Play Store, Google One,
  Modul Billing 9.1.0 lokal, frida-server (pra-unduh opsional), izin tulis direktori kerja.

Yang bisa diperbaiki otomatis langsung diperbaiki: jika versi frida salah, instal 16.x (termasuk fallback ke mirror Tsinghua),
jika adb tidak ditemukan, daftarkan ADB_PATH dari jalur instalasi umum; jika perangkat belum tersambung, jalankan adb connect otomatis,
jika frida-server hilang, pra-unduh dan kirim sesuai ABI perangkat.

Penggunaan:
  python plan_a_envcheck.py            hanya memeriksa
  python plan_a_envcheck.py --fix      memeriksa dan memperbaiki otomatis
  python plan_a_envcheck.py --fix --prefetch-frida-server
"""

import argparse
import lzma
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile
from pathlib import Path

BASE = Path(__file__).resolve().parent
REPORT_DIR = BASE / "multiline-ultra-report"
RUNTIME_DIR = BASE / ".runtime"
ENV_LOCAL = BASE / "_env.local.bat"
MODULE_APK = BASE / "modules" / "module_910.apk"

PKG_ONE = "com.google.android.apps.subscriptions.red"
PKG_PLAY = "com.android.vending"
FRIDA_SPEC = "frida>=16,<17"
FRIDA_MAJOR = 16

EMULATOR_PORTS = ("16384", "7555", "16416", "62001", "21503", "5555")

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", ""),
    os.path.expandvars(r"%LOCALAPPDATA%\Android\Sdk\platform-tools\adb.exe"),
    r"E:\MuMu\MuMuPlayer\nx_main\adb.exe",
    r"E:\MuMu\MuMuPlayer\nx_device\12.0\shell\adb.exe",
    r"E:\MuMu\MuMuPlayer\nx_device\15.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMuPlayerGlobal-12.0\shell\adb.exe",
    r"C:\Program Files\Netease\MuMu\emulator\nemu\vmonitor\bin\adb_server.exe",
    r"C:\Program Files\Netease\MuMu\nx_main\adb.exe",
    r"C:\Program Files (x86)\Netease\MuMuPlayer-12.0\shell\adb.exe",
    r"C:\LDPlayer\LDPlayer9\adb.exe",
    r"C:\LDPlayer\LDPlayer4.0\adb.exe",
    r"C:\Program Files\Nox\bin\adb.exe",
    r"C:\Program Files (x86)\Nox\bin\adb.exe",
]

ADB = None
SERIAL = None
FAILS = []
WARNS = []


# --------------------------------------------------------------------------- Output

def ok(msg):
    print("   [OK] %s" % msg, flush=True)


def warn(msg):
    print("   [!]  %s" % msg, flush=True)
    WARNS.append(msg)


def bad(msg):
    print("   [X]  %s" % msg, flush=True)
    FAILS.append(msg)


def note(msg):
    print("   ... %s" % msg, flush=True)


def head(msg):
    print("\n== %s ==" % msg, flush=True)


# --------------------------------------------------------------------------- Utilitas

def run(cmd, timeout=120):
    try:
        proc = subprocess.run(cmd, capture_output=True, timeout=timeout)
        return (
            proc.returncode,
            proc.stdout.decode("utf-8", "ignore").strip(),
            proc.stderr.decode("utf-8", "ignore").strip(),
        )
    except FileNotFoundError:
        return 127, "", "Perintah tidak ada: %s" % cmd[0]
    except subprocess.TimeoutExpired:
        return 124, "", "Perintah kehabisan waktu: %s" % " ".join(cmd)
    except Exception as exc:  # noqa: BLE001
        return 1, "", str(exc)


def sh(*args, timeout=60):
    if not ADB:
        return ""
    cmd = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    code, out, _err = run(cmd, timeout=timeout)
    return out if code == 0 else ""


# --------------------------------------------------------------------------- Masing-masing pemeriksaan

def check_python():
    head("Python")
    version = "%d.%d.%d" % sys.version_info[:3]
    if sys.version_info < (3, 9):
        bad("Python %s terlalu rendah (butuh 3.9+): %s" % (version, sys.executable))
        return False
    ok("Python %s (%s)" % (version, sys.executable))
    if "WindowsApps" in sys.executable:
        warn("Saat ini memakai Python placeholder dari Microsoft Store, disarankan ganti ke versi instalasi lokal; jika frida gagal terinstal, ubah urutan PATH")
    return True


def frida_version():
    code, out, _err = run([sys.executable, "-c", "import frida;print(frida.__version__)"], timeout=120)
    if code != 0 or not out:
        return ""
    return out.splitlines()[-1].strip()


def install_frida():
    spec = FRIDA_SPEC
    variants = [
        ([], "Sumber default"),
        (["-i", "https://pypi.tuna.tsinghua.edu.cn/simple"], "Mirror Tsinghua"),
        (["-i", "https://mirrors.aliyun.com/pypi/simple/"], "Mirror Alibaba Cloud"),
    ]
    for extra, label in variants:
        note("pip install %s (%s)" % (spec, label))
        code, out, err = run(
            [sys.executable, "-m", "pip", "install", "--disable-pip-version-check"] + extra + [spec],
            timeout=1800,
        )
        if code == 0:
            ok("Instalasi frida selesai (%s)" % label)
            return True
        tail = (err or out).splitlines()[-3:]
        warn("Instalasi gagal (%s): %s" % (label, " / ".join(tail)))
    return False


def check_frida(fix):
    head("frida (sisi komputer)")
    version = frida_version()
    if version and version.split(".")[0] == str(FRIDA_MAJOR):
        ok("frida %s, sesuai requirements (16.x)" % version)
        return version
    if version:
        bad("frida %s saat ini tidak cocok (skrip membutuhkan 16.x, versi frida-server harus sama persis dengan sisi komputer)" % version)

        if fix:
            if install_frida():
                version = frida_version()
                if version and version.split(".")[0] == str(FRIDA_MAJOR):
                    ok("Sudah diperbaiki menjadi frida %s" % version)
                    return version
        return ""
    bad("frida belum terinstal (tidak ditemukan di pip)")
    if fix:
        if install_frida():
            version = frida_version()
            if version and version.split(".")[0] == str(FRIDA_MAJOR):
                ok("frida %s sudah terinstal" % version)
                return version
            bad("Sudah terinstal tapi bukan 16.x: %s" % (version or "Tidak diketahui"))
            return ""
    return ""


def find_adb():
    global ADB
    head("adb")
    found = ""
    which = shutil.which("adb")
    if which and Path(which).is_file():
        code, _out, _err = run([which, "version"], timeout=20)
        if code == 0:
            found = which
    if not found:
        for candidate in ADB_CANDIDATES:
            if not candidate:
                continue
            path = Path(candidate)
            if not path.is_file():
                continue
            code, _out, _err = run([str(path), "version"], timeout=20)
            if code == 0:
                found = str(path)
                break
    if not found:
        bad("adb.exe yang bisa dipakai tidak ditemukan; instal Android platform-tools atau adb bawaan MuMu")
        return ""
    ADB = found
    ok("adb: %s" % found)
    if "MuMu" in found:
        warn("Saat ini memakai adb bawaan MuMu, di sebagian mesin port-nya bisa bentrok dengan layanan bawaan; jika ada platform-tools, utamakan itu")
    run([ADB, "start-server"], timeout=60)
    return found


def pick_device(fix):
    global SERIAL
    head("Koneksi perangkat")
    out = sh("devices", timeout=30)
    lines = [line for line in out.splitlines()[1:] if "\tdevice" in line]
    if not lines and fix:
        for port in EMULATOR_PORTS:
            note("Mencoba adb connect 127.0.0.1:%s" % port)
            run([ADB, "connect", "127.0.0.1:%s" % port], timeout=15)
        out = sh("devices", timeout=30)
        lines = [line for line in out.splitlines()[1:] if "\tdevice" in line]
    if not lines:
        bad("Tidak ada perangkat yang terdeteksi: jalankan MuMu dulu, lalu aktifkan \"ADB debugging\" dan \"izin ROOT\" di pengaturan")
        return False
    serials = [line.split("\t")[0] for line in lines]
    SERIAL = serials[0]
    ok("Perangkat: %s (total %d: %s)" % (SERIAL, len(serials), ", ".join(serials)))
    if len(serials) > 1:
        warn("Terdeteksi beberapa perangkat, skrip akan memakai yang pertama %s; sisakan satu saja agar tidak salah pilih perangkat" % SERIAL)
    return True


def check_root():
    head("Izin ROOT")
    uid = sh("shell", "id", timeout=20)
    if "uid=0" not in uid:
        sh("root", timeout=25)
        time.sleep(2)
        uid = sh("shell", "id", timeout=20)
    if "uid=0" not in uid:
        uid = sh("shell", "su -c id", timeout=20)
    if "uid=0" in uid:
        ok("Root sudah didapat: %s" % uid.split(" ")[0])
        return True
    bad("Perangkat tidak punya root: Pengaturan MuMu → Pengaturan lainnya → aktifkan ROOT, lalu mulai ulang emulator")
    return False


def check_packages():
    head("Play Store / Google One")
    have = sh("shell", "pm list packages", timeout=60)
    if PKG_PLAY in have:
        ok("Play Store %s sudah terinstal" % PKG_PLAY)
    else:
        bad("Play Store %s tidak ada: dibutuhkan image yang menyertakan GMS, image biasa tidak bisa login akun Google" % PKG_PLAY)
    if PKG_ONE in have:
        ok("Google One %s sudah terinstal" % PKG_ONE)
    else:
        bad(
            "Google One %s tidak ada — skrip membuka aplikasi ini, kalau belum terinstal akan langsung gagal;"
            "instal \"Google One\" dulu dari Play Store di perangkat baru jalankan lagi" % PKG_ONE
        )
        return False
    if sh("shell", "pidof %s" % PKG_PLAY, timeout=20):
        ok("Proses Play Store sedang berjalan")
    else:
        warn("Play Store saat ini tidak berjalan; skrip akan membukanya otomatis, jika gagal buka sekali secara manual")
    return True


def check_module():
    head("Modul Billing 9.1.0")
    if not MODULE_APK.is_file():
        bad("Modul lokal tidak ada: %s" % MODULE_APK)
        return False
    size = MODULE_APK.stat().st_size
    try:
        with zipfile.ZipFile(MODULE_APK) as archive:
            broken = archive.testzip()
        if broken:
            bad("APK modul rusak di dalam: %s" % broken)
            return False
    except Exception as exc:  # noqa: BLE001
        bad("APK modul tidak bisa diurai: %s" % exc)
        return False
    ok("modules/module_910.apk utuh (%d byte)" % size)
    return True


def device_abi():
    abi = sh("shell", "getprop ro.product.cpu.abi", timeout=20).strip()
    return abi or "arm64-v8a"


def prefetch_frida_server(version):
    head("frida-server (sisi perangkat, pra-unduh opsional)")
    if not version or not ADB or not SERIAL:
        warn("Dilewati: butuh versi frida dan koneksi perangkat yang normal")
        return False
    remote = "/data/local/tmp/frida-server-%s" % version
    if sh("shell", "ls %s 2>/dev/null" % remote, timeout=20):
        ok("Perangkat sudah punya %s, tidak perlu mengunduh" % remote)
        return True
    abi = device_abi()
    arch = {
        "arm64-v8a": "arm64",
        "armeabi-v7a": "arm",
        "armeabi": "arm",
        "x86_64": "x86_64",
        "x86": "x86",
    }.get(abi, "arm64")
    url = (
        "https://github.com/frida/frida/releases/download/%s/"
        "frida-server-%s-android-%s.xz" % (version, version, arch)
    )
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    packed = RUNTIME_DIR / ("frida-server-%s.xz" % version)
    raw = RUNTIME_DIR / ("frida-server-%s" % version)
    if not raw.is_file():
        note("Mengunduh %s" % url)
        try:
            with urllib.request.urlopen(url, timeout=180) as response, open(packed, "wb") as target:
                target.write(response.read())
            with lzma.open(packed, "rb") as source, open(raw, "wb") as target:
                target.write(source.read())
            packed.unlink(missing_ok=True)
            ok("Sudah diunduh dan diekstrak (%d byte)" % raw.stat().st_size)
        except Exception as exc:  # noqa: BLE001
            bad("Unduhan gagal: %s (coba lagi dengan proxy, atau letakkan frida-server secara manual ke %s)" % (exc, remote))
            return False
    code, out, err = run([ADB, "-s", SERIAL, "push", str(raw), remote], timeout=180)
    if code != 0:
        bad("Gagal mengirim ke perangkat: %s" % (err or out))
        return False
    sh("shell", "chmod 755 %s" % remote, timeout=30)
    ok("Sudah dikirim %s (%s / %s)" % (remote, abi, arch))
    return True


def check_dirs():
    head("Direktori kerja")
    try:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        probe = REPORT_DIR / ".write-probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
        ok("Direktori status bisa ditulis: %s" % REPORT_DIR)
    except Exception as exc:  # noqa: BLE001
        bad("Direktori kerja tidak bisa ditulis (%s): pindahkan seluruh folder ke Desktop atau drive D lalu jalankan lagi" % exc)
        return False
    ok("Direktori program: %s" % BASE)
    return True


def write_env_local(adb_path):
    if not adb_path:
        return
    try:
        content = (
            "@echo off\n"
            "rem generated by plan_a_envcheck.py - do not edit (ASCII only on purpose)\n"
            'set "ADB_PATH=%s"\n' % adb_path
        )
        # newline="\r\n" membuat cmd menerima CRLF standar, sekaligus mencegah mode teks menggandakan \n
        with open(ENV_LOCAL, "w", encoding="utf-8", newline="\r\n") as handle:
            handle.write(content)
        ok("Sudah ditulis %s (file bat lain akan memakai ulang jalur adb ini)" % ENV_LOCAL.name)
    except Exception as exc:  # noqa: BLE001
        warn("Gagal menulis _env.local.bat: %s" % exc)


def check_pip_health():
    head("Ketersediaan pip")
    code, out, _err = run([sys.executable, "-m", "pip", "--version"], timeout=120)
    if code == 0:
        ok(out.splitlines()[0])
        return True
    warn("pip tidak tersedia; jika frida gagal terinstal, perbaiki pip dulu: %s -m ensurepip --upgrade" % sys.executable)
    return False


# --------------------------------------------------------------------------- Alur utama

def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="Pemeriksaan mandiri dan perbaikan lingkungan Plan A")
    parser.add_argument("--fix", action="store_true", help="Memperbaiki otomatis item yang bisa diperbaiki")
    parser.add_argument("--prefetch-frida-server", action="store_true", help="Pra-unduh dan kirim frida-server")
    parser.add_argument("--skip-device", action="store_true", help="Hanya memeriksa sisi komputer, tanpa menghubungkan perangkat")
    args = parser.parse_args(argv)

    print("=" * 64)
    print("  Pemeriksaan mandiri lingkungan Plan A%s" % ("(mode perbaikan otomatis)" if args.fix else "(hanya memeriksa)"))
    print("=" * 64)

    check_python()
    check_pip_health()
    version = check_frida(args.fix)
    adb_path = find_adb()
    check_dirs()
    check_module()
    write_env_local(adb_path)

    if args.skip_device:
        warn("Pemeriksaan perangkat dilewati (--skip-device)")
    elif adb_path and pick_device(args.fix):
        check_root()
        check_packages()
        if args.prefetch_frida_server:
            prefetch_frida_server(version)
        else:
            if version and not sh("shell", "ls /data/local/tmp/frida-server-%s 2>/dev/null" % version, timeout=20):
                note("Perangkat belum punya frida-server (akan diunduh otomatis saat skrip pertama kali dijalankan, sekitar belasan MB)")

    print("\n" + "=" * 64)
    if FAILS:
        print("  %d item tidak lolos:" % len(FAILS))
        for item in FAILS:
            print("   - %s" % item)
        print("\n  Setelah memperbaiki item di atas, jalankan lagi pemeriksaan mandiri ini; mulai memesan hanya setelah semuanya [OK].")
        return 1
    if WARNS:
        print("  Lolos, tapi ada %d peringatan berikut:" % len(WARNS))
        for item in WARNS:
            print("   - %s" % item)
    print("  Lingkungan siap. Langkah berikutnya: jalankan dulu kueri hanya-baca 02 untuk memastikan Offer dan langganan akun sendiri bisa dibaca.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
