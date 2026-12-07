# -*- coding: utf-8 -*-
"""Tool pengaktif uji coba Pro berlapis (versi macOS)
--------------------------------------------------------------
1. Pemeriksaan mandiri lingkungan (Python / adb / frida / perangkat / root / Google One / Play Store / modul penagihan)
2. Perbaikan otomatis kalau lingkungan belum lengkap (memasang frida, mengirim frida-server ke perangkat, menulis _env.local.sh)
3. Memindai semua SKU uji coba gratis Google AI Pro yang dikenal (paket 15 bulan otomatis dibuang)
4. Mengurutkan berdasarkan durasi uji coba (yang pendek di depan, yang panjang di belakang)
5. Memasukkan semuanya sekaligus ke satu halaman checkout Play, ketuk Berlangganan untuk mengaktifkan semuanya

Yang diubah versi mac dibanding versi Windows:
  · File executable adb bernama adb (tanpa .exe), secara default dicari dari brew / Android SDK / MuMu Pro / unduhan lokal
  · Catatan lingkungan ditulis ke _env.local.sh (sebelumnya _env.local.bat), di-source otomatis oleh _common.sh
  · Saat pip memasang frida, kompatibel dengan externally-managed-environment milik Homebrew (--user / --break-system-packages)
  · Koneksi otomatis port emulator diubah menjadi "berhenti begitu satu terhubung", tidak lagi menghubungkan 6 port sekaligus yang membuat banyak perangkat duplikat
  · Beberapa alias untuk satu perangkat yang sama (emulator-5554 / 127.0.0.1:5555 / 127.0.0.1:16384) otomatis dideduplikasi
  · Semua output memakai UTF-8, langsung bisa dibaca di Terminal macOS

Cara pakai:
    python3 pro_trials.py                   # pemeriksaan mandiri lingkungan + pemindaian + pembukaan checkout
    python3 pro_trials.py --scan            # hanya memindai, tidak membuka checkout
    python3 pro_trials.py --env             # hanya pemeriksaan mandiri dan perbaikan lingkungan
    python3 pro_trials.py --serial 127.0.0.1:16384
    python3 pro_trials.py --list-devices
"""

import argparse
import calendar
import datetime
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path


# ---------------------------------------------------------------------------
# Daftar SKU kandidat
# ---------------------------------------------------------------------------
# Uji coba Pro "15 bulan" diketahui akan gagal (ditolak Play saat dibuka), jadi langsung tidak masuk kandidat.
# Kalau durasi hasil kueri suatu SKU ternyata tepat 15 bulan, tahap scan akan membuangnya sekali lagi.
EXCLUDED_MONTHS = 15.0

CANDIDATE_SKUS = [
    "g1.2tb.ai.18months_eft",
    "g1.2tb.ai.12months_eft",
    "g1.2tb.ai.9months_eft",
    "g1.2tb.ai.6months_eft",
    "g1.2tb.ai.4months_eft",
    "g1.2tb.ai.3months_eft",
    "g1.2tb.ai.2months_eft",
    "g1.2tb.ai.1month_eft",
    "g1.2tb.ai.subs_variant",
    "g1.5tb.ai.12months_eft",
    "g1.5tb.ai.6months_eft",
    "g1.30tb.ai.12months_eft",
    "g1.play.2tb.ai",
    "g1.play.2tb.ai.student",
    "g1.play.ai",
    "g1.ai.2tb.12months_eft",
    "g1.ai.5tb.12months_eft",
    "g1.gemini.2tb.12months_eft",
]

HERE = Path(__file__).resolve().parent
LIB_DIR = HERE / "_plan_a_lib"
MODULE_APK = LIB_DIR / "modules" / "module_910.apk"
REQUIRED_FRIDA = "16.5.9"

PLATFORM_TOOLS_URL = "https://dl.google.com/android/repository/platform-tools-latest-darwin.zip"

# adb MuMu Pro tersembunyi di dalam MuMuEmulator.app, tidak ada di PATH
MUMU_ADB_PATHS = [
    "/Applications/MuMuPlayer.app/Contents/MacOS/MuMuEmulator.app/Contents/MacOS/tools/adb",
    str(Path.home() / "Applications" / "MuMuPlayer.app" / "Contents" / "MacOS"
        / "MuMuEmulator.app" / "Contents" / "MacOS" / "tools" / "adb"),
]


def _env_path(name):
    value = os.environ.get(name, "").strip()
    return value


def adb_candidates():
    home = Path.home()
    env = [os.environ.get("ADB_PATH", "").strip()]
    for key in ("ANDROID_HOME", "ANDROID_SDK_ROOT"):
        root = _env_path(key)
        if root:
            env.append(str(Path(root) / "platform-tools" / "adb"))
    fixed = [
        str(HERE / "platform-tools" / "adb"),
        str(home / "Library" / "Android" / "sdk" / "platform-tools" / "adb"),
        "/opt/homebrew/bin/adb",
        "/usr/local/bin/adb",
        "/opt/homebrew/share/android-commandlinetools/platform-tools/adb",
        "/usr/local/share/android-commandlinetools/platform-tools/adb",
    ] + MUMU_ADB_PATHS
    seen, out = set(), []
    for c in env + fixed:
        if c and c not in seen:
            seen.add(c)
            out.append(c)
    return out


# Memindai lokasi-lokasi penyimpanan yang umum (terbatas, dangkal), di mac SDK sering diekstrak sembarangan ke tempat yang aneh
ADB_SCAN_PATTERNS = (
    "platform-tools/adb",
    "*/platform-tools/adb",
    "*/*/platform-tools/adb",
)


def scan_for_adb():
    roots = [
        Path.home() / "Library" / "Android",
        Path.home() / "Downloads",
        Path.home() / "Documents",
        Path.home() / "Android",
        Path.home() / "dev",
        Path("/opt/homebrew/share"),
        Path("/usr/local/share"),
        Path("/Applications"),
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


# MuMu Pro (16384) didahulukan, Android Studio AVD lewat emulator-5554 tidak butuh connect
EMU_PORTS = ("16384", "16416", "16448", "7555", "6555", "5555", "62001", "21503")

ADB = ""
SERIAL = ""


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def ok(msg):
    print("   [OK] %s" % msg, flush=True)


def warn(msg):
    print("   [!]  %s" % msg, flush=True)


def bad(msg):
    print("   [X]  %s" % msg, flush=True)


def note(msg):
    print("   ... %s" % msg, flush=True)


def head(msg):
    print("\n== %s ==" % msg, flush=True)


# ---------------------------------------------------------------------------
# Subproses
# ---------------------------------------------------------------------------
def run(cmd, timeout=120):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           encoding="utf-8", errors="replace")
        return p.returncode, p.stdout or "", p.stderr or ""
    except FileNotFoundError:
        return 127, "", "not found"
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"
    except Exception as exc:
        return 1, "", str(exc)


def sh(*args, timeout=60):
    return run([ADB] + list(args), timeout=timeout)


# ---------------------------------------------------------------------------
# Pemeriksaan mandiri lingkungan
# ---------------------------------------------------------------------------
def in_venv():
    """sys.prefix != base_prefix adalah penentu yang paling andal (sys.executable.resolve() akan mengikuti symlink sampai tembus)."""
    if sys.prefix != getattr(sys, "base_prefix", sys.prefix):
        return True
    return (HERE / ".venv").as_posix() in Path(sys.executable).as_posix()


def check_python():
    head("Python")
    ver = "%d.%d.%d" % sys.version_info[:3]
    if sys.version_info < (3, 9):
        bad("Python %s terlalu rendah (butuh 3.9+): %s" % (ver, sys.executable))
        note("Cara tercepat di mac: xcode-select --install, atau brew install python@3.12")
        return False
    ok("Python %s" % ver)
    note("Interpreter: %s" % sys.executable)
    if in_venv():
        ok("Berjalan di dalam .venv bawaan proyek (frida tidak akan mengotori python sistem)")
    else:
        warn("Tidak memakai .venv. Python Homebrew akan menolak pip install langsung (externally-managed), "
             "sebaiknya klik ganda dulu \"instalasi-lingkungan-satu-klik.command\", file itu akan membuat .venv")
    return True


def frida_version():
    code, out, _ = run([sys.executable, "-c", "import frida;print(frida.__version__)"], timeout=120)
    if code == 0:
        return out.strip()
    return ""


def install_frida():
    base = ["-m", "pip", "install", "--no-cache-dir", "--disable-pip-version-check",
            "frida==%s" % REQUIRED_FRIDA]
    attempts = [
        (base, "default"),
        (base + ["--user"], "--user"),
        (base + ["--break-system-packages"], "--break-system-packages"),
        (base + ["-i", "https://pypi.tuna.tsinghua.edu.cn/simple"], "mirror Tsinghua"),
        (base + ["-i", "https://pypi.tuna.tsinghua.edu.cn/simple", "--break-system-packages"],
         "mirror Tsinghua + --break-system-packages"),
    ]
    for extra, label in attempts:
        note("pip install frida==%s (%s)" % (REQUIRED_FRIDA, label))
        code, out, err = run([sys.executable] + extra, timeout=900)
        if code == 0:
            ok("frida selesai dipasang (%s)" % label)
            return True
        tail = (err or out).strip().splitlines()
        if tail:
            note(tail[-1][:160])
    return False


def check_frida(fix):
    head("frida (sisi komputer)")
    ver = frida_version()
    if ver:
        ok("frida %s" % ver)
        if not ver.startswith(REQUIRED_FRIDA):
            warn("Disarankan memakai %s, saat ini %s; versi frida-server di komputer dan di emulator harus sama persis"
                 % (REQUIRED_FRIDA, ver))
        return True
    bad("frida belum terpasang")
    if not fix:
        note("Klik ganda \"00_pemeriksaan-lingkungan-dan-perbaikan.command\" akan memasangnya otomatis")
        return False
    note("Memasang frida==%s ..." % REQUIRED_FRIDA)
    if install_frida() and frida_version():
        ok("frida selesai dipasang: %s" % frida_version())
        return True
    bad("Gagal memasang frida")
    note("Jalankan manual: %s -m pip install --user frida==%s" % (sys.executable, REQUIRED_FRIDA))
    note("Kalau python mac + Homebrew melaporkan externally-managed, jalankan dulu \"instalasi-lingkungan-satu-klik.command\" untuk membuat .venv, itu yang paling aman")
    return False


def find_adb():
    global ADB
    head("adb")
    found = ""
    which = shutil.which("adb")
    if which and Path(which).is_file():
        code, _, _ = run([which, "version"], timeout=20)
        if code == 0:
            found = which
    if not found:
        for cand in adb_candidates():
            p = Path(cand)
            if not p.is_file():
                continue
            code, _, _ = run([str(p), "version"], timeout=20)
            if code == 0:
                found = str(p)
                break
    if not found:
        found = scan_for_adb()
        if found:
            ok("adb ditemukan lewat pemindaian: %s" % found)
    if not found:
        bad("adb tidak ditemukan")
        note("Pilih salah satu cara memasang:")
        note("  1) brew install --cask android-platform-tools")
        note("  2) Ekstrak platform-tools ke direktori ini: %s" % (HERE / "platform-tools" / "adb"))
        note("  3) Pakai bawaan MuMu Pro: %s" % MUMU_ADB_PATHS[0])
        note("  4) Klik ganda langsung \"instalasi-lingkungan-satu-klik.command\", file itu akan mengunduh platform-tools otomatis")
        return ""
    ADB = found
    ok("adb: %s" % found)
    if "MuMu" in found:
        warn("Yang dipakai adalah adb bawaan MuMu, saat adb server-nya berebut port 5037 dengan adb brew / SDK "
             "akan muncul \"daftar perangkat kosong\"; jalankan dulu adb kill-server lalu jalankan ulang")
    run([ADB, "start-server"], timeout=60)
    return found


def _raw_devices():
    code, out, _ = run([ADB, "devices"], timeout=20)
    if code != 0:
        return []
    devs = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line or "\t" not in line:
            continue
        serial, state = line.split("\t", 1)
        if state.strip() == "device":
            devs.append(serial.strip())
    return devs


def list_devices(connect_auto=True):
    """Lihat dulu yang sudah terhubung; baru kalau tidak ada satu pun, hubungkan port satu per satu dan berhenti begitu satu terhubung."""
    if not ADB:
        return []
    devs = _raw_devices()
    if devs or not connect_auto:
        return devs
    for port in EMU_PORTS:
        run([ADB, "connect", "127.0.0.1:%s" % port], timeout=8)
        devs = _raw_devices()
        if devs:
            note("Emulator sudah terhubung 127.0.0.1:%s" % port)
            break
    return devs


def device_account(serial):
    """Membaca akun Google yang sudah login di perangkat, kalau tidak didapat kembalikan string kosong."""
    code, out, _ = run([ADB, "-s", serial, "shell",
                        "dumpsys account 2>/dev/null | grep -o 'Account {[^}]*}'"], timeout=25)
    if code == 0 and out.strip():
        m = re.search(r"Account \{name=([^,]+), type=com\.google\}", out)
        if m:
            return m.group(1).strip()
    # Mundur selangkah: membaca database GMS
    code, out, _ = run([ADB, "-s", serial, "shell",
                        "content query --uri content://com.google.android.gms.accounts/accounts "
                        "2>/dev/null"], timeout=25)
    if code == 0 and out.strip():
        m = re.search(r"name=([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+)", out)
        if m:
            return m.group(1).strip()
    return ""


def device_ident(serial):
    """Beberapa alias dari satu perangkat yang sama (emulator-5554 / 127.0.0.1:5555) dikenali lewat ro.serialno."""
    code, out, _ = run([ADB, "-s", serial, "shell", "getprop ro.serialno"], timeout=12)
    ident = (out or "").strip()
    return ident or serial


def check_device():
    head("Perangkat emulator")
    devs = list_devices()
    if not devs:
        bad("Tidak ada perangkat online yang terdeteksi")
        note("Nyalakan dulu emulator (MuMu Pro / Android Studio AVD), "
             "lalu aktifkan \"Debug ADB / koneksi lokal\" di pengaturan")
        note("Port yang sudah dicoba hubungkan otomatis: %s" % ", ".join(EMU_PORTS))
        if shutil.which("adb") and ADB and "MuMu" in ADB:
            note("Kalau emulator jelas menyala tapi perangkat tidak terlihat, jalankan sekali: %s kill-server" % ADB)
        return None

    ok("Perangkat online %d buah" % len(devs))
    rows, seen_ident = [], {}
    for d in devs:
        ident = device_ident(d)
        if ident in seen_ident:
            note("%s dan %s adalah perangkat yang sama (serialno=%s), melewati item duplikat"
                 % (d, seen_ident[ident], ident))
            continue
        seen_ident[ident] = d
        acct = device_account(d)
        code, boot, _ = run([ADB, "-s", d, "shell", "getprop sys.boot_completed"], timeout=15)
        booted = boot.strip() == "1"
        rows.append({"serial": d, "account": acct, "booted": booted})
        print("     %-22s %s  %s" % (d, "sudah boot" if booted else "belum selesai boot",
                                     acct or "Belum login akun Google"))

    good = [r for r in rows if r["booted"] and r["account"]]
    if not good:
        bad("Akun Google tidak terdeteksi — ada masalah dengan lingkungan")
        note("Periksa secara berurutan:")
        note("  1) Apakah emulator sudah login akun Google (Pengaturan → Akun)")
        note("  2) Apakah Layanan Google Play / Play Store sudah terpasang dan bisa dibuka normal")
        note("  3) Apakah emulator bisa terhubung ke internet (buka www.google.com di browser)")
        note("  4) Kalau baru dinyalakan, daftar akun mungkin belum selesai dimuat, tunggu 30 detik lalu jalankan ulang")
        return None

    pick = good[0]
    ok("Perangkat yang dipilih: %s" % pick["serial"])
    ok("Akun: %s" % pick["account"])
    return pick["serial"]


def check_root(serial):
    head("Izin root")
    code, out, _ = sh("-s", serial, "shell", "id", timeout=20)
    out = (out or "").strip()
    if "uid=0" in out:
        ok("Sudah di-root")
        return True
    note("Mencoba menaikkan hak akses ...")
    sh("-s", serial, "root", timeout=20)
    code, out, _ = sh("-s", serial, "shell", "id", timeout=20)
    if "uid=0" in (out or ""):
        ok("Sudah di-root")
        return True
    bad("Tidak punya izin root")
    note("Aktifkan root di pengaturan emulator (MuMu Pro: Pengaturan → Lainnya → izin ROOT, setelah diaktifkan emulator harus di-restart)")
    return False


def check_packages(serial):
    head("Aplikasi yang diperlukan")
    ok_all = True
    code, out, _ = sh("-s", serial, "shell", "pm list packages", timeout=40)
    pkgs = out or ""
    for label, pkg in (("Play Store", "com.android.vending"),
                       ("Google One", "com.google.android.apps.subscriptions.red"),
                       ("Layanan Google Play", "com.google.android.gms")):
        if pkg in pkgs:
            ok("%s sudah terpasang" % label)
        else:
            bad("%s belum terpasang (%s)" % (label, pkg))
            ok_all = False
    if not ok_all:
        note("Pasang dulu Play Store + Google One di emulator, login akun, baru jalankan lagi")
    return ok_all


def check_module():
    head("Modul penagihan")
    if MODULE_APK.is_file():
        ok("module_910.apk ada (%.0f KB)" % (MODULE_APK.stat().st_size / 1024))
        return True
    bad("_plan_a_lib/modules/module_910.apk tidak ada")
    note("File ini wajib ada (Billing 9.1.0), seluruh folder harus disalin lengkap")
    return False


def write_env_local():
    head("Catatan lingkungan")
    p = HERE / "_env.local.sh"
    try:
        p.write_text(
            "# generated by pro_trials.py - do not edit\n"
            "export ADB_PATH=%s\n" % shlex.quote(ADB),
            encoding="utf-8",
        )
        ok("Sudah ditulis %s (saat startup berikutnya adb ini dipakai ulang otomatis)" % p.name)
    except Exception as exc:
        warn("Gagal menulis _env.local.sh: %s" % exc)


def env_check(fix):
    print("=" * 64)
    print("  Uji Coba Pro Berlapis · Pemeriksaan Mandiri Lingkungan%s" % (" (perbaikan otomatis)" if fix else ""))
    print("=" * 64)
    py_ok = check_python()
    fr_ok = check_frida(fix)
    adb_ok = find_adb()
    if not adb_ok:
        print("\n[X] Lingkungan belum lengkap, selesaikan dulu masalah adb\n")
        return None
    serial = check_device()
    if not serial:
        print("\n[X] Lingkungan belum lengkap, login dulu akun Google di emulator\n")
        return None
    root_ok = check_root(serial)
    pkg_ok = check_packages(serial)
    mod_ok = check_module()
    write_env_local()
    if not (py_ok and fr_ok and root_ok and pkg_ok and mod_ok):
        print("\n[X] Pemeriksaan mandiri lingkungan belum lolos, tangani sesuai petunjuk di atas lalu jalankan lagi\n")
        return None
    print("\n[OK] Pemeriksaan mandiri lingkungan lolos\n")
    return serial


# ---------------------------------------------------------------------------
# Periode → jumlah bulan
# ---------------------------------------------------------------------------
_PERIOD_RE = re.compile(r"P(?:(\d+)Y)?(?:(\d+)M)?(?:(\d+)W)?(?:(\d+)D)?")


def period_to_months(period):
    if not period:
        return 0.0
    m = _PERIOD_RE.fullmatch(str(period).strip())
    if not m:
        return 0.0
    years = int(m.group(1) or 0)
    months = int(m.group(2) or 0)
    weeks = int(m.group(3) or 0)
    days = int(m.group(4) or 0)
    return years * 12 + months + weeks * 7 / 30.0 + days / 30.0


def months_label(m):
    if m <= 0:
        return "?"
    if abs(m - round(m)) < 0.01:
        n = int(round(m))
        if n % 12 == 0 and n >= 12:
            return "%d bulan (%d tahun)" % (n, n // 12)
        return "%d bulan" % n
    return "%.1f bulan" % m


# ---------------------------------------------------------------------------
# Memuat library bridge
# ---------------------------------------------------------------------------
def load_bridge(serial):
    for p in (str(LIB_DIR), str(HERE)):
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)
    try:
        import multiline_ultra as M
    except Exception as exc:
        bad("Tidak bisa mengimpor library bridge penagihan: %s" % exc)
        note("Pastikan direktori _plan_a_lib sejajar dengan skrip ini")
        raise SystemExit(1)
    try:
        import plan_a_device as device
        device.SERIAL = serial
        device.pick_device = lambda: None
        device.ADB = ADB or device.find_adb()
    except Exception as exc:
        bad("Tidak bisa mengimpor modul perangkat: %s" % exc)
        raise SystemExit(1)
    return M


# ---------------------------------------------------------------------------
# Pemindaian
# ---------------------------------------------------------------------------
def scan_trials(bridge, candidates, exclude_15=True):
    print("[1/3] Mengkueri %d SKU kandidat ..." % len(candidates))
    try:
        offers = bridge.query(candidates)
    except Exception as exc:
        print("      ❌ Kueri gagal: %s" % exc)
        print("         Penyebab: jaringan terputus / Play belum siap / frida terputus")
        return None
    print("      Mengembalikan %d offer" % len(offers))

    trials, skipped = [], []
    seen = set()
    for row in offers:
        prod = row.get("product")
        token = row.get("token")
        if not prod or not token or prod in seen:
            continue
        phases = row.get("phases")
        if not isinstance(phases, list) or not phases:
            continue
        h = phases[0]
        try:
            micros = int(h.get("micros") or -1)
        except (TypeError, ValueError):
            continue
        if micros != 0:
            continue
        months = period_to_months(h.get("period"))
        if months <= 0:
            continue
        seen.add(prod)
        item = {"product": prod, "offerId": row.get("id") or "(base)",
                "token": token, "period": h.get("period"), "months": months}
        if exclude_15 and abs(months - EXCLUDED_MONTHS) < 0.01:
            skipped.append(item)
            continue
        trials.append(item)

    trials.sort(key=lambda x: x["months"])
    if skipped:
        print("      %d paket 15 bulan sudah dibuang (versi lama bilang akan gagal; "
              "pengujian langsung 2026-12 di mesin ini bisa dibuka, kalau mau pakai --allow-15):" % len(skipped))
        for s in skipped:
            print("        - %s" % s["product"])
    return trials


def print_trials(trials):
    if not trials:
        print("      ❌ Tidak ada uji coba gratis yang tersedia")
        return
    print("\n[2/3] Uji coba gratis yang tersedia (sudah diurutkan berdasarkan durasi, yang paling panjang di akhir):")
    print("      %-3s %-32s %-16s %s" % ("#", "SKU", "Offer", "Durasi"))
    print("      " + "-" * 70)
    for i, t in enumerate(trials, 1):
        print("      %-3d %-32s %-16s %s"
              % (i, t["product"], t["offerId"], months_label(t["months"])))
    print("      " + "-" * 70)
    print("      Total %d paket, paling panjang %s, paling pendek %s"
          % (len(trials), months_label(trials[-1]["months"]),
             months_label(trials[0]["months"])))
    print("      Benefit bisa bertahan sekitar %s (diambil dari paket yang paling panjang, bukan dijumlahkan)"
          % months_label(trials[-1]["months"]))


# ---------------------------------------------------------------------------
# Diagnosis baca layar setelah dibuka: apakah Play benar-benar menampilkan halaman checkout, dan terhenti di langkah mana
# ---------------------------------------------------------------------------
# Perhatian: hanya judul pemblokir seperti "添加付款方式" yang dihitung;
# Di halaman checkout normal juga ada penjelasan seperti "您可能会在付款方式中看到一笔临时冻结款项", itu tidak dihitung sebagai pemblokir
PAY_HINTS = ("添加付款方式", "添加 PayPal", "添加卡", "兑换代码")
CARD_HINTS = ("Mastercard", "Visa", "Discover", "American Express", "银联", "JCB")
TRIAL_HINTS = ("今天应付", "免费试用", "订阅", "试用", "Subscribe", "Trial")


def ui_texts(serial):
    """uiautomator dump menangkap semua teks yang terlihat di layar, kalau gagal kembalikan tabel kosong."""
    if not (ADB and serial):
        return []
    remote = "/sdcard/_pa_ui.xml"
    code, _out, _err = run([ADB, "-s", serial, "shell", "uiautomator dump %s" % remote],
                           timeout=30)
    if code != 0:
        return []
    local = Path(tempfile.gettempdir()) / "_pa_ui.xml"
    code, _out, _err = run([ADB, "-s", serial, "pull", remote, str(local)], timeout=30)
    if code != 0 or not local.is_file():
        return []
    try:
        root = ET.parse(str(local)).getroot()
    except Exception:
        return []
    out = []
    for node in root.iter("node"):
        text = (node.get("text") or "").strip()
        desc = (node.get("content-desc") or "").strip()
        for value in (text, desc):
            if value and value not in out:
                out.append(value)
    return out



def ui_nodes(serial):
    """Mengembalikan [(y, x, text)], diurutkan berdasarkan y. Dipakai untuk memasangkan "开始日期" dengan jumlah di sebelah kanannya menjadi satu baris."""
    if not (ADB and serial):
        return []
    remote = "/sdcard/_pa_ui.xml"
    if run([ADB, "-s", serial, "shell", "uiautomator dump %s" % remote], timeout=30)[0] != 0:
        return []
    local = Path(tempfile.gettempdir()) / "_pa_ui.xml"
    if run([ADB, "-s", serial, "pull", remote, str(local)], timeout=30)[0] != 0:
        return []
    if not local.is_file():
        return []
    try:
        root = ET.parse(str(local)).getroot()
    except Exception:
        return []
    rows = []
    for node in root.iter("node"):
        text = (node.get("text") or "").strip()
        if not text:
            continue
        bounds = node.get("bounds") or ""
        m = re.match(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]", bounds)
        if not m:
            continue
        x1, y1, x2, y2 = (int(v) for v in m.groups())
        rows.append(((y1 + y2) // 2, (x1 + x2) // 2, text))
    rows.sort()
    return rows


def screen_timeline(serial):
    """Mengurai "开始日期 → berapa per bulan setelahnya" dari halaman konfirmasi multi-paket yang bertumpuk."""
    rows = ui_nodes(serial)
    timeline, current = [], ""
    for _y, _x, text in rows:
        if text.startswith("开始日期") and "年" in text:
            current = text
        elif "US$" in text and "/month" in text and current:
            timeline.append((current.replace("开始日期：", "").strip(), text.strip()))
            current = ""
    groups = [t for _y, _x, t in rows if "以及另外" in t]
    return timeline, groups


def probe_checkout(serial):
    """Melihat sekilas status sebenarnya dari halaman checkout, mengembalikan 'payment' / 'checkout' / 'unknown'."""
    head("Pemeriksaan mandiri halaman checkout (baca layar)")
    code, out, _err = run(
        [ADB, "-s", serial, "shell",
         "dumpsys window 2>/dev/null | grep -E 'mCurrentFocus|mFocusedApp'"], timeout=20)
    focus = (out or "").strip().replace("\n", " | ")
    if focus:
        note("Foreground: %s" % focus[:180])
    on_billing = ("billing" in focus) or ("vending" in focus)

    texts = ui_texts(serial)
    joined = " ".join(texts)
    if texts:
        preview = [t for t in texts if len(t) <= 40][:10]
        note("Teks layar: %s" % (" / ".join(preview) if preview else "(kosong)"))

    # Halaman verifikasi identitas Google sebelum pembayaran: harus diisi sendiri kata sandinya, skrip tidak ikut campur
    if any(k in joined for k in ("输入您的密码", "在此设备上记住我的登录信息", "忘记了密码")):
        print("      🔐 Terhenti di [输入您的密码]: Play meminta kamu sendiri memverifikasi akun Google.")
        print("         Langkah ini harus kamu isi sendiri kata sandinya di emulator — skrip ini tidak mengumpulkan dan tidak menulis kredensial apa pun.")
        print("         Setelah diisi, ketuk [验证] → kembali ke halaman penjelasan langganan → ketuk [订阅] sekali lagi untuk menyelesaikan transaksi.")
        print("         Supaya tidak muncul lagi nanti: centang \"在此设备上记住我的登录信息\".")
        return "auth"

    trial_line = next((t for t in texts if "免费试用" in t and len(t) <= 48), "")
    price_line = next((t for t in texts if "US$" in t or "¥" in t or "month" in t.lower()), "")
    # Utamakan tanggal mulai penagihan yang sebenarnya seperti "2028年6月6日", jangan menganggap "开始日期：今天" sebagai tanggal
    date_line = next((t for t in texts if "年" in t and "月" in t and len(t) <= 24), "")
    card_line = next((t for t in texts if any(k in t for k in CARD_HINTS) and len(t) <= 40), "")

    wall = "添加付款方式" in joined
    if not wall and not trial_line:
        wall = any(h in joined for h in ("添加 PayPal", "兑换代码", "添加卡"))

    if wall and not trial_line:
        print("      ⚠️  Terhenti di [添加付款方式]: akun Google ini belum mengikat metode pembayaran.")
        print("         Aturan Play: uji coba gratis pun harus punya metode pembayaran yang valid, order $0 pun sama.")
        print("         Penanganan: ketuk \"添加卡 / 添加 PayPal / 兑换代码\" di emulator dan ikat sendiri,")
        print("               lalu jalankan ulang skrip ini, halaman konfirmasi \"今天应付 US$0.00\" akan muncul.")
        print("         Informasi pembayaran tidak disentuh skrip ini, dan memang tidak seharusnya disentuh.")
        return "payment"

    if "即将扣款" in joined:
        title = next((t for t in texts if "另外" in t and "件" in t), "") or "satu paket"
        free_items = [t for t in texts if "免费试用" in t]
        m0 = re.search(r"US\$([\d.]+)", joined)
        print("      ✅ Halaman checkout sudah siap (belum sampai halaman konfirmasi akhir): %s" % title)
        print("         Yang harus dibayar hari ini: US$%s%s" % (m0.group(1) if m0 else "0.00",
                                            " (di halaman memang tertulis US$0.00)" if m0 and m0.group(1) == "0.00" else ""))
        if free_items:
            print("         Mengandung %d item uji coba gratis, contoh: %s" % (len(free_items), free_items[0][:40]))
        print("         → Ketuk [订阅] untuk masuk ke halaman konfirmasi akhir, periksa tanggal berakhir tiap paket lalu ketuk [订阅] sekali lagi untuk menyelesaikan transaksi.")
        if card_line:
            print("         Metode pembayaran: %s" % card_line)
        return "checkout"

    timeline, groups = screen_timeline(serial)
    if timeline and not trial_line:
        count = None
        m = re.search(r"另外\s*(\d+)\s*件", joined)      # Judul "+ 另外 7 件" adalah yang paling akurat
        if m:
            count = int(m.group(1)) + 1
        label = ("Total %d paket" % count) if count else "Beberapa paket (ditampilkan terlipat, patokannya judul \"+ 另外 N 件\")"
        print("      ⚠️  Ini halaman konfirmasi akhir untuk multi-paket berlapis: %s — belum terjadi transaksi." % label)
        print("         Berdasarkan linimasa harga di halaman, setelah transaksi kamu akan ditagih seperti ini:")
        for date, amount in timeline:
            print("           Mulai %s   %s" % (date, amount))
        print("         Yang harus dibayar hari ini US$0.00, tapi tiap tanggal di atas akan ditagih satu per satu.")
        print("         → Kalau hanya mau mengambil yang paling panjang secara gratis: tekan tombol kembali untuk keluar dari order ini, "
              "jalankan pro_trials.py --only-longest (hanya memesan 1 paket, titik penagihan pun tinggal 1).")
        print("         → Kalau sudah yakin mau melapis semuanya: ketuk [订阅] di bagian bawah baru terjadi transaksi.")
        return "confirm"

    if trial_line:
        print("      ✅ Halaman checkout sudah siap, periksa satu per satu:")
        print("         Paket: %s" % trial_line)
        if date_line:
            print("         Mulai ditagih: %s" % date_line)
        if price_line:
            print("         Harga setelahnya: %s" % price_line)
        print("         Metode pembayaran: %s" % (card_line or "tidak ditampilkan (mungkin perlu di-scroll ke bawah untuk melihatnya)"))
        print("         Yang harus dibayar hari ini: selama masa uji coba gratis seharusnya US$0.00")
        print("         → Setelah diperiksa dan benar: ketuk [订阅] → di halaman konfirmasi ketuk [订阅] sekali lagi → tunggu sampai selesai diproses (jangan putuskan internet)")
        if "订阅" in joined:
            print("         Tombol [订阅] sudah ada di layar, bisa langsung diketuk.")
        return "checkout"

    if not on_billing:
        print("      ⚠️  Foreground bukan halaman checkout Play: Google One mungkin berpindah ke background.")
        print("         Pindahkan Google One kembali ke foreground, atau jalankan ulang skrip ini.")
        return "unknown"

    print("      ⚠️  Halaman checkout ada di foreground, tapi tulisan jumlah/uji coba tidak terbaca (mungkin masih dimuat).")
    print("         Tunggu dua detik lalu lihat lagi, atau jalankan ulang skrip ini.")
    return "unknown"


# ---------------------------------------------------------------------------
# Daftar harga: bagaimana tiap paket ditagih setelah masa uji cobanya berakhir
# ---------------------------------------------------------------------------
def add_months(day, months):
    total = int(round(months))
    y, m = divmod(day.month - 1 + total, 12)
    year, month = day.year + y, m + 1
    return datetime.date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def _price_of(phase):
    try:
        micros = int(phase.get("micros") or 0)
    except (TypeError, ValueError):
        micros = 0
    return micros / 1_000_000.0


def describe_pricing(rows):
    """Meratakan offers hasil query menjadi: masa gratis + tanggal berakhir + berapa per periode setelahnya."""
    today = datetime.date.today()
    items, seen = [], set()
    for row in rows:
        prod = row.get("product")
        token = row.get("token")
        if not prod or not token or prod in seen:
            continue
        phases = row.get("phases")
        if not isinstance(phases, list) or not phases:
            continue
        free = phases[0]
        if _price_of(free) != 0:
            continue
        months = period_to_months(free.get("period"))
        if months <= 0:
            continue
        seen.add(prod)
        paid = None
        for phase in phases[1:]:
            if _price_of(phase) > 0:
                paid = phase
                break
        items.append({
            "product": prod,
            "offerId": row.get("id") or "(base)",
            "months": months,
            "free_label": months_label(months),
            "end_date": add_months(today, months),
            "paid": paid,
            "paid_price": (paid or {}).get("formatted") or "-",
            "paid_period": (paid or {}).get("period") or "-",
            "paid_months": period_to_months((paid or {}).get("period")),
        })
    items.sort(key=lambda x: x["months"])
    return items, today


def print_pricing(items, today):
    print("\n[Daftar harga] Hari ini %s — selama masa gratis ditagih US$0.00, setelah berakhir tiap paket berubah menjadi langganan berbayar" % today)
    print("      %-32s %-8s %-12s %-14s %s"
          % ("SKU", "Masa gratis", "Tgl berakhir", "Harga setelahnya", "Periode setelahnya"))
    print("      " + "-" * 96)
    for it in items:
        paid_period = it["paid_period"]
        per = {"P1M": "per bulan", "P1Y": "per tahun", "P6M": "per 6 bulan", "P3M": "per 3 bulan"}.get(
            paid_period, paid_period)
        print("      %-32s %-8s %-12s %-14s %s"
              % (it["product"], it["free_label"], it["end_date"], it["paid_price"], per))
    print("      " + "-" * 96)

    monthly = [it for it in items if it["paid_period"] == "P1M" and it["paid"]]
    yearly = [it for it in items if it["paid_period"] == "P1Y" and it["paid"]]
    if monthly:
        unit = monthly[0]["paid_price"]
        print("      %d paket adalah \"per bulan %s\": kalau semuanya berakhir dan tidak ada yang dibatalkan → total per bulan %d × %s"
              % (len(monthly), unit, len(monthly), unit))
    if yearly:
        print("      %d paket adalah paket tahunan: %s" % (len(yearly), ", ".join(
            "%s=%s" % (it["product"], it["paid_price"]) for it in yearly)))
    print("      Durasi benefit = paket yang paling panjang (%s), bukan 9 paket dijumlahkan" % items[-1]["free_label"])
    print("      \"Batalkan sebelum XX\" tiap paket dihitung berdasarkan tanggal berakhirnya masing-masing; setelah dibatalkan tetap bisa dipakai sampai tanggal itu")


# ---------------------------------------------------------------------------
# Pemeriksaan ulang langganan: membaca langsung library.db milik Play untuk memastikan apakah benar-benar sudah dipesan
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Hanya-baca: membaca halaman "会员方案" di Google One untuk memastikan paket saat ini / masa uji coba / harga setelahnya
# ---------------------------------------------------------------------------
def read_plan(serial):
    head("Paket keanggotaan (Google One)")
    run([ADB, "-s", serial, "shell",
         "am start -n com.google.android.apps.subscriptions.red/"
         "com.google.android.apps.subscriptions.red.LauncherActivity"], timeout=40)
    time.sleep(5)
    rows = ui_nodes(serial)
    tab = next((x for x in rows if x[2] == "会员方案"), None)
    if tab:
        run([ADB, "-s", serial, "shell", "input tap %d %d" % (tab[1], tab[0])], timeout=20)
        time.sleep(5)
        rows = ui_nodes(serial)

    texts = [t for _y, _x, t in rows]
    joined = " ".join(texts)
    keys = ("当前方案", "试用", "US$", "月", "年", "取消", "下次付款")
    shown = [t for t in texts if any(k in t for k in keys) and len(t) <= 60]
    for t in shown[:18]:
        print("      %s" % t)
    if "试用" in joined and "US$0" in joined.replace(" ", ""):
        print("\n      ✅ Kesimpulan: saat ini dalam masa uji coba gratis, yang harus dibayar periode ini US$0")
        print("         → Cukup batalkan sebelum uji coba berakhir, pembatalan tidak memengaruhi benefit yang sudah didapat")
    elif "US$0" in joined.replace(" ", ""):
        print("\n      ✅ Yang harus dibayar periode ini US$0")
    return 0


def verify_subscription(serial):
    head("Pemeriksaan ulang langganan (library.db Play)")
    for p in (str(LIB_DIR), str(HERE)):
        if os.path.isdir(p) and p not in sys.path:
            sys.path.insert(0, p)
    try:
        import multiline_ultra as M
        import plan_a_device as device
    except Exception as exc:
        bad("Gagal mengimpor library bridge: %s" % exc)
        return 1
    device.ADB = ADB
    device.SERIAL = serial
    try:
        rows = M.query_library_purchases(device)
    except Exception as exc:
        bad("Gagal membaca library.db: %s" % exc)
        note("Butuh root; atau Play belum menulis ke database, tunggu 10 detik lalu periksa lagi")
        return 1
    if not rows:
        warn("Tidak ditemukan langganan g1.* apa pun — artinya order ini belum terbentuk")
        return 1

    import datetime
    print("      %-40s %-12s %-20s %s" % ("products", "token", "Waktu order", "state"))
    print("      " + "-" * 92)
    for row in sorted(rows, key=lambda r: int(r.get("purchaseTime") or 0), reverse=True):
        ts = int(row.get("purchaseTime") or 0) / 1000.0
        when = "-"
        if ts > 0:
            when = datetime.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M")
        print("      %-40s %-12s %-20s %s"
              % (",".join(row.get("products") or []),
                 (row.get("purchaseToken") or "")[:10] + "…", when,
                 row.get("purchaseState")))
    print("      " + "-" * 92)
    products = sorted({p for row in rows for p in (row.get("products") or [])})
    print("      Langganan yang tercatat: %s" % ", ".join(products))
    if any("18months" in p for p in products):
        print("      ✅ Paket 18 bulan tercatat")
    print("      Langkah berikutnya: Play → foto profil → Pembayaran dan langganan → Langganan, periksa \"下次付款日期\"")
    return 0


def launch_stack(bridge, trials, serial=None):
    if not trials:
        print("[X] Tidak ada uji coba yang bisa diaktifkan")
        return False
    items = [{"product": t["product"], "offerToken": t["token"], "keep": False}
             for t in trials]
    print("\n[3/3] Membuka halaman checkout, total %d paket uji coba ..." % len(items))
    try:
        launched = bridge.launch({"action": "launch", "stage": "stack-trials", "oldToken": "",
                                  "items": items,
                                  "expectedProducts": [t["product"] for t in trials]}) or {}
    except Exception as exc:
        print("      ❌ Gagal dibuka: %s" % exc)
        print("         Penyebab: jaringan terputus / order sebelumnya masih diproses / cache Play bermasalah / tidak ada Activity yang tersedia")
        return False

    code = launched.get("code")
    if code != 0:
        print("      ❌ Play menolak order ini, halaman checkout tidak akan muncul (ResponseCode=%s)" % code)
        print("         debugMessage: %s" % (launched.get("message") or "(kosong)"))
        print("         Arti yang umum:")
        print("           1  USER_CANCELED      Pop-up langkah sebelumnya ditutup")
        print("           2  SERVICE_UNAVAILABLE  Layanan Play belum berjalan / jaringan terputus")
        print("           3  BILLING_UNAVAILABLE Akun atau wilayah saat ini tidak mendukung SKU ini")
        print("           4  ITEM_UNAVAILABLE    Paket ini sudah tidak tersedia / sudah pernah diambil di akun ini")
        print("           5  DEVELOPER_ERROR     Parameter ditolak (kemungkinan besar offerToken kedaluwarsa)")
        print("           7  ITEM_ALREADY_OWNED  Sudah ada satu paket yang aktif, batalkan dulu baru lapis lagi")
        return False

    print("      ✅ launchBillingFlow mengembalikan 0 (Play menerima order ini)")
    probe_checkout(serial or SERIAL)
    return True


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main():
    global ADB, SERIAL
    ap = argparse.ArgumentParser(description="Pengaktif uji coba Pro berlapis (macOS)")
    ap.add_argument("--serial", default=None)
    ap.add_argument("--scan", action="store_true")
    ap.add_argument("--env", action="store_true", help="Hanya pemeriksaan mandiri dan perbaikan lingkungan")
    ap.add_argument("--fix", action="store_true", help="Pasang otomatis dependensi yang hilang saat pemeriksaan mandiri lingkungan")
    ap.add_argument("--list-devices", action="store_true")
    ap.add_argument("--skus", default=None)
    ap.add_argument("--probe", action="store_true", help="Hanya membaca layar untuk melihat status halaman checkout saat ini, tanpa frida")
    ap.add_argument("--offers", "--pricing", dest="offers", action="store_true",
                    help="Hanya memeriksa daftar harga: bagaimana tiap paket ditagih setelah masa uji cobanya berakhir")
    ap.add_argument("--offers-all", dest="offers_all", action="store_true",
                    help="Menampilkan semua offer di bawah tiap produk (tanpa deduplikasi per produk, jadi terlihat offer mana yang dibuang skrip)")
    ap.add_argument("--only-longest", dest="only_longest", action="store_true",
                    help="Hanya membuka uji coba yang paling panjang (yang lain tidak dibuka, titik penagihan lebih sedikit)")
    ap.add_argument("--allow-15", dest="allow_15", action="store_true",
                    help="Tidak lagi membuang paket 15 bulan (pengujian langsung apakah paket itu bisa dibuka)")
    ap.add_argument("--verify", action="store_true", help="Memeriksa ulang apakah benar-benar sudah dipesan (membaca library.db)")
    ap.add_argument("--plan", action="store_true", help="Hanya membaca halaman paket keanggotaan Google One: masa uji coba dan harga setelahnya")
    args = ap.parse_args()

    if args.plan:
        if not find_adb():
            return 1
        devs = list_devices()
        serial = args.serial or (devs[0] if devs else "")
        if not serial:
            print("Tidak ada perangkat online")
            return 1
        return read_plan(serial)

    if args.verify:
        if not find_adb():
            return 1
        devs = list_devices()
        serial = args.serial or (devs[0] if devs else "")
        if not serial:
            print("Tidak ada perangkat online")
            return 1
        ok("Perangkat: %s" % serial)
        return verify_subscription(serial)

    if args.probe:
        if not find_adb():
            return 1
        devs = list_devices()
        if not devs:
            print("Tidak ada perangkat online")
            return 1
        probe_checkout(args.serial or devs[0])
        return 0

    if args.list_devices:
        find_adb()
        devs = list_devices()
        if not devs:
            print("Tidak ada perangkat online")
            return 1
        for d in devs:
            print("%-22s %s" % (d, device_account(d) or "Belum login akun Google"))
        return 0

    # Kalau perangkat sudah ditentukan, langsung pakai itu, tapi tetap lakukan pemeriksaan dasar lingkungan
    if args.serial:
        if not find_adb():
            return 1
        if args.env:
            return 0 if env_check(args.fix) else 1
        check_python()
        if not frida_version():
            bad("frida belum terpasang")
            note("Klik ganda dulu \"00_pemeriksaan-lingkungan-dan-perbaikan.command\", atau tambahkan --fix dalam mode env")
            return 1
        if not check_module():
            return 1
        serial = args.serial
        if serial not in list_devices():
            bad("Perangkat %s tidak online" % serial)
            run([ADB, "connect", serial], timeout=10)
            if serial not in list_devices():
                return 1
        acct = device_account(serial)
        if not acct:
            bad("Akun Google tidak terdeteksi di perangkat %s — ada masalah dengan lingkungan" % serial)
            note("Pastikan emulator sudah login akun Google, sudah terpasang Play Store dan Google One, dan jaringan normal")
            return 1
        ok("Perangkat %s (%s)" % (serial, acct))
    else:
        serial = env_check(args.fix)
        if not serial:
            return 1
        SERIAL = serial
        if args.env:
            return 0

    candidates = CANDIDATE_SKUS
    if args.skus:
        candidates = [s.strip() for s in args.skus.split(",") if s.strip()]

    M = load_bridge(serial)
    try:
        with M.FridaBridge() as bridge:
            if args.offers_all:
                offers = bridge.query(candidates)
                print("\n=== Semua offer (satu produk bisa punya beberapa, skrip secara default hanya mengambil paket gratis pertama) ===")
                rows = sorted(offers, key=lambda r: (r["product"], str(r.get("id"))))
                for r in rows:
                    free = [p for p in r["phases"] if p["micros"] == "0"]
                    tag = ("Gratis %-6s" % free[0]["period"]) if free else "Tanpa paket gratis "
                    print("      %-30s %-22s %s phases=%d"
                          % (r["product"], str(r.get("id")), tag, len(r["phases"])))
                free_rows = [r for r in rows
                             if any(p["micros"] == "0" for p in r["phases"])]
                products = sorted({r["product"] for r in free_rows})
                print("\n      Offer gratis %d buah, tapi hanya %d produk berbeda — halaman checkout maksimal menampung %d paket"
                      % (len(free_rows), len(products), len(products)))
                print("      (Satu produk hanya bisa punya satu langganan, memasukkan beberapa offer dari produk yang sama tidak ada gunanya)")
                return 0

            if args.offers:
                offers = bridge.query(candidates)
                items, today = describe_pricing(offers)
                print_pricing(items, today)
                print("\n(Mode --offers, hanya membaca daftar harga, tidak membuka halaman checkout)")
                return 0
            trials = scan_trials(bridge, candidates,
                                 exclude_15=not args.allow_15)
            if trials is None:
                return 1
            print_trials(trials)
            if args.only_longest and trials:
                keep = trials[-1]
                print("\n[!] --only-longest: hanya membuka paket yang paling panjang %s (%s), "
                      "%d paket lainnya tidak dibuka — durasi gratisnya sama, titik penagihannya berkurang %d"
                      % (keep["product"], months_label(keep["months"]),
                         len(trials) - 1, len(trials) - 1))
                trials = [keep]
            if args.scan:
                print("\n(Mode --scan, tidak membuka halaman checkout)")
                return 0
            if not trials:
                return 1
            if not launch_stack(bridge, trials, serial):
                return 1
            print("""
---------------------------------------------------------------
Periksa halaman checkout di emulator:

  • Judul "Google AI Pro (5 TB) + 另外 N 件"
  • Yang harus dibayar hari ini harus US$0.00
  • Tulisan "以及另外 N 个" berarti terlipat, bukan ada item yang hilang

Kalau sudah yakin benar:
  1. Ketuk [订阅]
  2. Muncul halaman konfirmasi akhir (durasi tiap paket + "XX 之前取消")
  3. Ketuk [订阅] sekali lagi
  4. Tunggu "正在处理" selesai — selama 15 detik ini jangan putuskan internet, jangan biarkan Mac tidur

⚠ Internet yang putus selama 15 detik transaksi akan membuat order batal, hanya bisa diulang dari awal.
⚠ Pada run ini caffeinate sudah dipakai untuk mencegah tidur, kebijakan tidur pulih otomatis setelah jendela ditutup.
---------------------------------------------------------------""")
            return 0
    except Exception as exc:
        print("\n[X] Terjadi error saat berjalan: %s" % exc)
        print("    Kalau ini masalah koneksi frida, buka ulang Google One di emulator lalu coba lagi.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
