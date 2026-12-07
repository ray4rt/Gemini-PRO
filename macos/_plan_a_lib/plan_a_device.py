"""Fungsi lingkungan adb, root, Frida, dan Google One yang dibutuhkan Plan A (versi macOS).

Perbedaan di mac: adb tidak berekstensi .exe, secara default dicari dari brew / Android SDK / direktori bawaan MuMu Pro;
saat menghubungkan port emulator, dicoba berurutan 16384 (MuMu Pro) → 5555 (AVD).
"""

import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PKG = "com.google.android.apps.subscriptions.red"
VENDING = "com.android.vending"
ADB = None
SERIAL = None
FRIDA_PROCESS = None

ADB_CANDIDATES = [
    os.environ.get("ADB_PATH", "").strip(),
    os.environ.get("ANDROID_HOME", "").strip() and os.path.join(
        os.environ["ANDROID_HOME"], "platform-tools", "adb"),
    os.environ.get("ANDROID_SDK_ROOT", "").strip() and os.path.join(
        os.environ["ANDROID_SDK_ROOT"], "platform-tools", "adb"),
    os.path.expanduser("~/Library/Android/sdk/platform-tools/adb"),
    "/opt/homebrew/bin/adb",
    "/usr/local/bin/adb",
    "/opt/homebrew/share/android-commandlinetools/platform-tools/adb",
    "/Applications/MuMuPlayer.app/Contents/MacOS/MuMuEmulator.app/Contents/MacOS/tools/adb",
    os.path.expanduser("~/Applications/MuMuPlayer.app/Contents/MacOS/"
                       "MuMuEmulator.app/Contents/MacOS/tools/adb"),
    str(Path(__file__).resolve().parent.parent / "platform-tools" / "adb"),
    "adb",
]


def find_adb():
    for candidate in ADB_CANDIDATES:
        if not candidate:
            continue
        if candidate in ("adb", "adb.exe") or Path(candidate).exists():
            try:
                subprocess.run([candidate, "version"], capture_output=True, timeout=5)
                return candidate
            except Exception:
                continue
    sys.exit("adb tidak ditemukan. Pasang satu di mac: brew install --cask android-platform-tools\n"
             "atau pakai bawaan MuMu Pro: /Applications/MuMuPlayer.app/Contents/MacOS/"
             "MuMuEmulator.app/Contents/MacOS/tools/adb")


def sh(*args, timeout=60, check=False):
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + list(args)
    result = subprocess.run(command, capture_output=True, timeout=timeout)
    if check and result.returncode != 0:
        raise RuntimeError(result.stderr.decode("utf-8", "ignore")[:300])
    return result.stdout.decode("utf-8", "ignore").strip()


def note(message):
    print("   %s" % message, flush=True)


def ok(message):
    print("   [OK] %s" % message, flush=True)


def warn(message):
    print("   [!] %s" % message, flush=True)


def pick_device():
    global SERIAL
    output = sh("devices")
    lines = [line for line in output.splitlines()[1:] if "\tdevice" in line]
    if not lines:
        # MuMu Pro memakai 16384, Android Studio AVD lewat emulator-5554 tidak butuh connect
        for port in ("16384", "16416", "7555", "6555", "5555", "62001", "21503"):
            try:
                sh("connect", "127.0.0.1:%s" % port, timeout=10)
            except Exception:
                pass
            output = sh("devices")
            lines = [line for line in output.splitlines()[1:] if "\tdevice" in line]
            if lines:
                note("Emulator sudah terhubung 127.0.0.1:%s" % port)
                break
    if not lines:
        sys.exit("Tidak ada perangkat yang terdeteksi; nyalakan emulator (MuMu Pro / AVD) dan aktifkan debug ADB")
    SERIAL = lines[0].split("\t")[0]
    ok("Perangkat sudah terhubung: %s" % SERIAL)


def ensure_root():
    def current_id():
        try:
            return sh("shell", "id", timeout=15)
        except Exception:
            return ""

    uid = current_id()
    if "uid=0" not in uid:
        try:
            sh("root", timeout=20)
            time.sleep(2)
            uid = current_id()
        except Exception:
            pass
    if "uid=0" not in uid:
        try:
            uid = sh("shell", "su -c id", timeout=15)
        except Exception:
            uid = ""
    if "uid=0" not in uid:
        sys.exit("Perangkat tidak punya izin root; aktifkan ROOT di pengaturan emulator (MuMu Pro: Pengaturan → Lainnya → "
                 "izin ROOT), setelah diaktifkan emulator harus di-restart")


def kill_frida_processes():
    # xargs milik toybox belum tentu mendukung -r, jadi pkill dulu lalu fallback ps|awk|xargs
    sh("shell", "pkill -9 -f frida-server 2>/dev/null; "
                "ps -A | grep frida | awk '{print $2}' | xargs kill -9 2>/dev/null")


def stop_frida_server():
    global FRIDA_PROCESS
    if FRIDA_PROCESS and FRIDA_PROCESS.poll() is None:
        try:
            FRIDA_PROCESS.terminate()
            FRIDA_PROCESS.wait(timeout=3)
        except Exception:
            try:
                FRIDA_PROCESS.kill()
            except Exception:
                pass
    FRIDA_PROCESS = None
    kill_frida_processes()


def ensure_frida_server(port=27042):
    """Memakai versi yang sama persis dengan host, dan menjaga layanan tetap hidup lewat sesi ADB yang menetap."""
    global FRIDA_PROCESS
    stop_frida_server()
    try:
        import frida
        version = frida.__version__
    except Exception:
        sys.exit("frida belum terpasang di komputer; klik ganda dulu \"instalasi-lingkungan-satu-klik.command\", atau "
                 "pip install --user frida==16.5.9")
    remote = "/data/local/tmp/frida-server-%s" % version
    if not sh("shell", "ls %s 2>/dev/null" % remote):
        abi = sh("shell", "getprop ro.product.cpu.abi") or "arm64-v8a"
        arch = {
            "arm64-v8a": "arm64", "armeabi-v7a": "arm", "armeabi": "arm",
            "x86_64": "x86_64", "x86": "x86",
        }.get(abi, "arm64")
        import lzma
        import urllib.request
        url = (
            "https://github.com/frida/frida/releases/download/%s/"
            "frida-server-%s-android-%s.xz" % (version, version, arch)
        )
        note("Mengunduh %s" % url)
        packed = Path(tempfile.gettempdir()) / "plan-a-frida-server.xz"
        raw = Path(tempfile.gettempdir()) / "plan-a-frida-server"
        with urllib.request.urlopen(url, timeout=120) as response, open(packed, "wb") as target:
            target.write(response.read())
        with lzma.open(packed, "rb") as source, open(raw, "wb") as target:
            target.write(source.read())
        sh("push", str(raw), remote, timeout=180, check=True)
        sh("shell", "chmod 755 %s" % remote, check=True)
    command = [ADB] + (["-s", SERIAL] if SERIAL else []) + [
        "shell", "%s -l 0.0.0.0:%d" % (remote, port),
    ]
    FRIDA_PROCESS = subprocess.Popen(
        command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for _ in range(30):
        listening = sh("shell", "ss -ltn 2>/dev/null | grep :%d || "
                               "netstat -ltn 2>/dev/null | grep :%d" % (port, port))
        if ":%d" % port in listening:
            ok("frida-server %s sudah mendengarkan di %d" % (version, port))
            return
        if FRIDA_PROCESS.poll() is not None:
            break
        time.sleep(0.5)
    stop_frida_server()
    sys.exit("frida-server gagal dinyalakan; periksa root perangkat dan status port")


def ensure_vending():
    if sh("shell", "pidof %s" % VENDING):
        return
    sh("shell", "monkey -p %s -c android.intent.category.LAUNCHER 1" % VENDING, timeout=30)
    for _ in range(20):
        time.sleep(1)
        if sh("shell", "pidof %s" % VENDING):
            time.sleep(2)
            return
    warn("Play Store belum berjalan; buka Play Store secara manual lalu coba lagi")


def ensure_network():
    """Hanya membersihkan proxy HTTP, tidak pernah menyentuh VPN / aplikasi proxy.

    Jebakan yang pernah dialami: saat emulator memakai mode tun Clash untuk akses internet,
    sekali `am force-stop` sama saja dengan mencabut kabel jaringan, dan Play langsung
    QUERY_ERROR (An internal error occurred).
    Jadi di sini hanya dilakukan satu hal — kalau perangkat mengatur http_proxy, hapus
    pengaturan itu; selebihnya tidak disentuh sama sekali.
    """
    proxy = sh("shell", "settings get global http_proxy")
    if proxy and proxy not in ("null", ":0"):
        sh("shell", "settings put global http_proxy :0")
        warn("Proxy HTTP perangkat sudah dibersihkan (sebelumnya %s)" % proxy)

    tun = sh("shell", "ip -o link show 2>/dev/null | grep tun")
    if tun:
        note("Terowongan tun terdeteksi, jaringan lewat VPN, dibiarkan apa adanya")
    else:
        note("Tidak ada terowongan tun, jaringan lewat koneksi langsung")


def launch_app():
    sh("shell", "am force-stop %s" % PKG)
    time.sleep(1)
    sh("shell", "monkey -p %s -c android.intent.category.LAUNCHER 1" % PKG)
    for attempt in range(25):
        time.sleep(1)
        pid = sh("shell", "pidof %s" % PKG)
        if pid.strip().isdigit():
            if attempt >= 3:
                time.sleep(2)
            return int(pid)
    sh("shell", "am start -n %s/%s.LauncherActivity" % (PKG, PKG))
    for _ in range(10):
        time.sleep(1)
        pid = sh("shell", "pidof %s" % PKG)
        if pid.strip().isdigit():
            time.sleep(2)
            return int(pid)
    return 0
