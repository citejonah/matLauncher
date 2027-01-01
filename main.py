import ctypes
import hashlib
import hmac
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageDraw
from PySide6.QtCore import (
    QEasingCurve,
    QEvent,
    QObject,
    QParallelAnimationGroup,
    QPoint,
    QPropertyAnimation,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import QAction, QColor, QIcon, QImage, QPainter, QPainterPath, QPen, QPixmap, QWindow
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QSystemTrayIcon,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

if os.name == "nt":
    import winreg


def get_app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


PROJECT_ROOT = get_app_dir()
ASSETS_DIR = PROJECT_ROOT / "assets"

# paths/constants
BASE_DIR = Path(r"C:\matcha")

SETUP_DIR = ASSETS_DIR / "setup_helper"
CONFIG_PATH = SETUP_DIR / "config.json"
STATUS_CACHE = SETUP_DIR / "matLauncherStatus.json"
VERSION_CACHE_PATH = SETUP_DIR / "version.txt"

AUTH_FILE = BASE_DIR / "auth.exe"
AUTH_RESTORED_FLAG = BASE_DIR / "encryption_restored.flag"
APP_DIR = ASSETS_DIR / "app"
APP_VERSION_FILE = APP_DIR / "version.txt"

ACCOUNT_DATA_DIR = Path(r"C:\ProgramData\citejonah\matLauncher\accountData")
ACCOUNTS_DIR = ACCOUNT_DATA_DIR
ACCOUNTS_AUTH_FILE = ACCOUNT_DATA_DIR / "auth.exe"

ANN_DIR = ASSETS_DIR / "announcements"
PROFILES_DIR = ANN_DIR / "profiles"
ANN_CACHE_DIR = ANN_DIR / "cache"
LOGO_PATH = ASSETS_DIR / "logo_transparency.png"

CRYPTO_HELPER_DIR = APP_DIR / "helper"
CRYPTO_HELPER_EXE = CRYPTO_HELPER_DIR / "crypt.exe"
EXCMGR_BAT = CRYPTO_HELPER_DIR / "excmgr.bat"
EXCLUSION_JSON = CRYPTO_HELPER_DIR / "exclusion.json"
EXCMGR_STATUS_FILE = CRYPTO_HELPER_DIR / "excmgr_status.txt"
EXCMGR_DONE_FLAG = CRYPTO_HELPER_DIR / "excmgr_done.flag"

EXPECTED_CRYPTO_SHA256 = os.environ.get("MATLAUNCHER_CRYPT_SHA256", "").strip().lower()
EXPECTED_MAIN_SHA256 = os.environ.get("MATLAUNCHER_MAIN_SHA256", "").strip().lower()
EXPECTED_EXCMGR_SHA256 = os.environ.get("MATLAUNCHER_EXCMGR_SHA256", "").strip().lower()

local_app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
EXPECTED_INSTALL_DIR = local_app_data / "Programs" / "matLauncher"

GITHUB_RAW_BASE = "https://raw.githubusercontent.com/citejonah/matLauncher/main/"
EXCMGR_URLS = (
    GITHUB_RAW_BASE + "assets/app/helper/excmgr.bat",
    "https://github.com/citejonah/matLauncher/blob/main/assets/app/helper/excmgr.bat?raw=1",
)
CRYPTO_HELPER_URLS = (
    "https://github.com/citejonah/matLauncher/blob/main/assets/app/helper/crypt.exe?raw=1",
    GITHUB_RAW_BASE + "assets/app/helper/crypt.exe",
)

DEP_URLS = [
    ("vc_redist.x86.exe", "https://aka.ms/vs/17/release/vc_redist.x86.exe", ["/install", "/quiet", "/norestart"]),
    ("vc_redist.x64.exe", "https://aka.ms/vs/17/release/vc_redist.x64.exe", ["/install", "/quiet", "/norestart"]),
    (
        "dxwebsetup.exe",
        "https://download.microsoft.com/download/1/7/1/1718ccc4-6315-4d8e-9543-8e28a4e18c4c/dxwebsetup.exe",
        ["/Q"],
    ),
]
MATCHA_DOWNLOAD_URL = "https://pixeldrain.com/u/qv2aRU5p"
WARP_DOWNLOAD_URL = "https://1.1.1.1"
ISP_ERROR_MSG = "ERROR: Could not connect to download site. Is your ISP blocking the connection?"

TARGET_EXES = ("usermode.exe", "app.exe")
REQUIRED_APP_EXES = ("usermode.exe", "app.exe", "map.exe")
ROBLOX_EXE = "RobloxPlayerBeta.exe"
SINGLE_INSTANCE_EXES = ("matLauncher.exe",)

ALLOWED_IMAGE_EXTS = {".png", ".ico", ".jpg", ".jpeg", ".webp"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
VIDEO_EXTS = {".mp4", ".webm", ".mov", ".m4v"}

MAIN_WINDOW_SIZE = (680, 450)
ANN_WINDOW_SIZE = (940, 680)
SETUP_WINDOW_SIZE = (640, 480)


def get_channel(subscription: str) -> str:
    return "beta" if subscription.lower() == "pro" else "normal"


def get_app_downloads(subscription: str) -> list[tuple[str, str]]:
    channel = get_channel(subscription)
    return [
        ("usermode.exe", f"https://files.matcha.pink/{channel}/usermode.exe"),
        ("app.exe", f"https://files.matcha.pink/{channel}/kernel.exe"),
        ("map.exe", f"https://files.matcha.pink/{channel}/map.exe"),
    ]


def build_fixes_data(subscription: str) -> list[dict]:
    current_user = os.environ.get("USERNAME") or Path.home().name
    channel = get_channel(subscription)
    launcher_dir = rf"C:\Users\{current_user}\AppData\Local\Programs\matLauncher"
    app_dir = rf"{launcher_dir}\assets\app"

    return [
        {
            "id": "not-live",
            "title": "1. Fix for Not LIVE channel",
            "summary": "Switch to a supported Roblox bootstrapper channel.",
            "steps": [
                'Download <a href="https://froststrap.xyz/">Froststrap</a> or <a href="https://fishstrap.app/">Fishstrap</a>.',
            ],
        },
        {
            "id": "isp-block",
            "title": "2. Failed to Connect / Is your ISP blocking",
            "summary": "Bypass ISP-level connection blocks using a VPN.",
            "steps": [
                'Download <a href="https://1.1.1.1">WARP</a> or another VPN.',
            ],
        },
        {
            "id": "files-deleting",
            "title": "3. Files deleting themselves",
            "summary": "Prevent antivirus from quarantining launcher binaries.",
            "steps": [
                "Disable Real-Time protection, and add "
                f"<code>{launcher_dir}</code> as an exclusion in your Virus &amp; Threat Protection Settings.",
                "<b>Note:</b> <code>app.exe</code>, <code>map.exe</code>, and <code>usermode.exe</code> are falsely "
                "flagged as malicious; however, they are completely safe. They don't interact with other programs.",
            ],
        },
        {
            "id": "downloader-broken",
            "title": "4. Downloader not Working",
            "summary": "Manually download the binaries directly in your browser.",
            "steps": [
                "Download directly in a browser: "
                f'<a href="https://files.matcha.pink/{channel}/usermode.exe">Usermode</a>, '
                f'<a href="https://files.matcha.pink/{channel}/kernel.exe">Kernel</a>, '
                f'<a href="https://files.matcha.pink/{channel}/map.exe">Map</a>.',
                f"<b>Note:</b> Using <code>{channel}</code> channel (use <code>beta</code> if your subscription "
                "type is Pro).",
            ],
        },
        {
            "id": "vuln-driver",
            "title": "5. Vulnerable Driver Fix (for Kernel)",
            "summary": "Adjust Windows driver blocklist policy for Kernel mode.",
            "steps": [
                "Open <code>regedit.exe</code> as administrator.",
                "Navigate to <code>HKEY_LOCAL_MACHINE\\SYSTEM\\CurrentControlSet\\Control\\CI\\Config</code>.",
                "Find <b>Microsoft Vulnerable Driver Blocklist</b> and set the value to <code>0</code>. "
                "If you want to skip this entirely, use Usermode instead.",
                "<b>Note:</b> This is optional; however, it's required for Kernel. Keep these steps.",
            ],
        },
        {
            "id": "lagging",
            "title": "6. Matcha is lagging",
            "summary": "Tune in-app rendering and Windows GPU scheduling.",
            "steps": [
                "Go to <b>Options</b> &gt; Disable Blur, Enable Vsync, Set usage to Low.",
                "If it still persists, press Windows, search <b>graphics settings</b> and open it.",
                'Under Custom settings for applications, click <b>Add Desktop App</b>, navigate to '
                f"<code>{app_dir}</code>, add <b>usermode.exe</b> and <b>app.exe</b>, then set them to "
                "<b>High performance</b>.",
            ],
        },
        {
            "id": "music-player",
            "title": "7. Music Player doesn't detect your music",
            "summary": "Switch to a supported Chromium-based browser.",
            "steps": [
                "Use a Chromium-based browser: "
                '<a href="https://ungoogled-software.github.io/ungoogled-chromium-binaries/releases/windows/64bit/">Ungoogled Chromium</a>, '
                '<a href="https://brave.com/">Brave</a>, or '
                '<a href="https://github.com/imputnet/helium/releases">Helium</a>.',
            ],
        },
        {
            "id": "nothing-working",
            "title": "8. Nothing working in Matcha",
            "summary": "Start with the LIVE channel bootstrapper fix.",
            "steps": [
                'Follow <a href="fix://not-live">Fix for Not LIVE channel</a>.',
            ],
        },
        {
            "id": "device-nal",
            "title": "9. Device Nal",
            "summary": "Resolve Kaspersky or driver-handle conflicts.",
            "steps": [
                "Uninstall Kaspersky Antivirus.",
                'If that doesn\'t work, follow <a href="https://github.com/VollRagm/NalFix/releases/tag/1.0">DeviceNalFix</a>.',
            ],
        },
        {
            "id": "corrupted",
            "title": "10. The file or directory is corrupted and unreadable",
            "summary": "Reset a damaged Matcha installation.",
            "steps": [
                "Reinstall Matcha.",
            ],
        },
        {
            "id": "map-failed",
            "title": "11. Failed to map driver (Kernel)",
            "summary": "Perform a true reboot before retrying Kernel mapping.",
            "steps": [
                "You must <b>restart</b> your PC before attempting to map the driver in most cases. "
                "Shutting down and turning back on won't work; you must <b>restart</b>.",
            ],
        },
        {
            "id": "auth-slow",
            "title": "12. Taking forever to authenticate",
            "summary": "Route authentication traffic through a VPN.",
            "steps": [
                "Use a VPN.",
            ],
        },
        {
            "id": "black-screen",
            "title": "13. Black Screen Bug",
            "summary": "Clean-reinstall GPU drivers or reset Matcha state.",
            "steps": [
                "Uninstall your current video drivers with DDU, then reinstall them. "
                '<a href="https://www.youtube.com/watch?v=4fN6bgGJseU&t=425s">Tutorial</a>.',
                "<b>Other Fixes:</b> Delete <code>C:\\matcha</code> then re-run loader. Remove application from "
                "fullscreen. Reinstall the application (the main program's executable, not the launcher).",
            ],
        },
        {
            "id": "luavm",
            "title": "14. LuaVM not working",
            "summary": "Clear cached Matcha files and re-run the loader.",
            "steps": [
                "Delete <code>C:\\matcha</code> and re-run loader.",
            ],
        },
        {
            "id": "memory-leak",
            "title": "15. Memory Leak",
            "summary": "Clear stale Matcha files and re-run the loader.",
            "steps": [
                "Delete <code>C:\\matcha</code> and re-run loader.",
            ],
        },
        {
            "id": "closes-5s",
            "title": "16. Closes after 5 seconds",
            "summary": "Remove leftover Matcha directory state.",
            "steps": [
                "Delete <code>C:\\matcha</code>.",
            ],
        },
        {
            "id": "no-ui",
            "title": "17. Fix for No UI",
            "summary": "Install required Visual C++ and DirectX runtimes.",
            "steps": [
                "Install these dependencies: "
                '<a href="https://aka.ms/vs/17/release/vc_redist.x64.exe">vc_redist.x64.exe</a>, '
                '<a href="https://aka.ms/vs/17/release/vc_redist.x86.exe">vc_redist.x86.exe</a>, and '
                '<a href="https://download.microsoft.com/download/1/7/1/1718ccc4-6315-4d8e-9543-8e28a4e18c4c/dxwebsetup.exe">dxwebsetup.exe</a>.',
                "<b>MAKE SURE TO UNCHECK BING BAR INSTALLATION.</b>",
            ],
        },
        {
            "id": "map-stuck",
            "title": "18. map.exe stuck on mapping driver",
            "summary": "Reboot, retry mapping, or fall back to Usermode.",
            "steps": [
                "Restart your PC, run <code>map.exe</code>, then retry.",
                "If it still doesn't work, use Usermode (recommended).",
            ],
        },
        {
            "id": "ac-av-bg",
            "title": "19. Is there any anticheat or antivirus running in the background? (Error)",
            "summary": "Uninstall conflicting kernel anti-cheat or AV suites.",
            "steps": [
                "Remove the following programs: Riot Vanguard, Kaspersky, Avast, Freeantivirus, Faceit. "
                "Disabling them won't help.",
            ],
        },
        {
            "id": "d3dcompiler",
            "title": "20. D3DCOMPILER_43.dll not found",
            "summary": "Install the DirectX web setup runtime.",
            "steps": [
                'Download and install <a href="https://download.microsoft.com/download/1/7/1/1718ccc4-6315-4d8e-9543-8e28a4e18c4c/dxwebsetup.exe">dxwebsetup.exe</a> '
                "(uncheck Bing Bar installation in the installer).",
            ],
        },
        {
            "id": "no-finalized",
            "title": "21. No Finalized Fix",
            "summary": "Clear outdated configuration init files.",
            "steps": [
                "Go to <code>C:\\matcha\\configurations</code> and delete all <code>*.init</code> files.",
            ],
        },
        {
            "id": "creds-changed",
            "title": "22. User/Pass was changed and now Matcha doesn't work",
            "summary": "Handle KeyAuth credential propagation delays.",
            "steps": [
                "Try old pass + new name, old name + old pass, or old name + new pass.",
                "Waiting a few minutes for the change to finalize in KeyAuth servers may work as well.",
            ],
        },
        {
            "id": "conn-refused",
            "title": "23. Connection Refused",
            "summary": "Refresh the Matcha package.",
            "steps": [
                "Redownload Matcha.",
            ],
        },
    ]


def is_in_expected_dir() -> bool:
    try:
        return PROJECT_ROOT.resolve() == EXPECTED_INSTALL_DIR.resolve()
    except Exception:
        return False


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().lower()


def verify_main_anti_tamper(parent: QWidget | None = None) -> bool:
    if getattr(sys, "frozen", False) or not EXPECTED_MAIN_SHA256:
        return True
    try:
        actual = sha256_file(Path(__file__).resolve())
        if not hmac.compare_digest(actual, EXPECTED_MAIN_SHA256):
            QMessageBox.critical(
                parent,
                "Integrity Check Failed",
                "main.py failed anti-tamper SHA-256 verification. Terminating launcher.",
            )
            return False
        return True
    except Exception as exc:
        QMessageBox.critical(parent, "Integrity Check Error", f"Unable to verify main.py:\n{exc}")
        return False


def terminate_launcher_immediately(parent: QWidget | None = None, reason: str = "A security check failed."):
    try:
        QMessageBox.critical(parent, "Security Check Failed", reason)
    except Exception:
        pass
    app = QApplication.instance()
    if app is not None:
        app.quit()
    os._exit(1)


def is_valid_crypto_helper_path(helper_path: Path = CRYPTO_HELPER_EXE) -> bool:
    try:
        resolved_helper = helper_path.resolve()
        resolved_dir = CRYPTO_HELPER_DIR.resolve()
        return resolved_helper.parent == resolved_dir and resolved_helper.name.lower() == "crypt.exe"
    except Exception:
        return False


def verify_crypto_helper_sha256(helper_path: Path = CRYPTO_HELPER_EXE) -> bool:
    if not helper_path.exists() or not helper_path.is_file():
        return False
    if not EXPECTED_CRYPTO_SHA256:
        return True
    try:
        actual = sha256_file(helper_path)
        return hmac.compare_digest(actual, EXPECTED_CRYPTO_SHA256)
    except Exception:
        return False


def download_crypto_helper(dest: Path = CRYPTO_HELPER_EXE) -> bool:
    if not is_valid_crypto_helper_path(dest):
        return False
    CRYPTO_HELPER_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dest = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    for url in CRYPTO_HELPER_URLS:
        try:
            with requests.get(url, stream=True, timeout=30) as resp:
                resp.raise_for_status()
                with open(tmp_dest, "wb") as fp:
                    for chunk in resp.iter_content(65536):
                        if chunk:
                            fp.write(chunk)
            if tmp_dest.exists() and tmp_dest.stat().st_size > 0:
                if EXPECTED_CRYPTO_SHA256 and not hmac.compare_digest(sha256_file(tmp_dest), EXPECTED_CRYPTO_SHA256):
                    tmp_dest.unlink(missing_ok=True)
                    continue
                os.replace(str(tmp_dest), str(dest))
                return True
        except Exception:
            tmp_dest.unlink(missing_ok=True)
    return False


def ensure_excmgr_bat(force_download: bool = False) -> Path | None:
    CRYPTO_HELPER_DIR.mkdir(parents=True, exist_ok=True)
    if not force_download and EXCMGR_BAT.exists() and EXCMGR_BAT.is_file() and EXCMGR_BAT.stat().st_size > 0:
        if not EXPECTED_EXCMGR_SHA256 or hmac.compare_digest(sha256_file(EXCMGR_BAT), EXPECTED_EXCMGR_SHA256):
            return EXCMGR_BAT
    tmp_dest = EXCMGR_BAT.with_name(f".{EXCMGR_BAT.name}.{os.getpid()}.tmp")
    for url in EXCMGR_URLS:
        try:
            with requests.get(url, timeout=20) as resp:
                resp.raise_for_status()
                content = resp.content
                if not content or len(content) < 10:
                    continue
                tmp_dest.write_bytes(content)
                if EXPECTED_EXCMGR_SHA256 and not hmac.compare_digest(sha256_file(tmp_dest), EXPECTED_EXCMGR_SHA256):
                    tmp_dest.unlink(missing_ok=True)
                    continue
                os.replace(str(tmp_dest), str(EXCMGR_BAT))
                return EXCMGR_BAT
        except Exception:
            tmp_dest.unlink(missing_ok=True)
    return None


def ensure_crypto_helper(
    redownload_if_missing: bool = True,
    parent: QWidget | None = None,
    enforce_exit_on_mismatch: bool = True,
    show_dialog: bool = True,
) -> Path | None:
    if not is_valid_crypto_helper_path(CRYPTO_HELPER_EXE):
        if enforce_exit_on_mismatch:
            terminate_launcher_immediately(parent if show_dialog else None, "A security component failed validation.")
        return None

    if CRYPTO_HELPER_EXE.exists() and CRYPTO_HELPER_EXE.is_file():
        if not verify_crypto_helper_sha256(CRYPTO_HELPER_EXE):
            if enforce_exit_on_mismatch:
                terminate_launcher_immediately(
                    parent if show_dialog else None,
                    "A security component failed its integrity check. The launcher will close.",
                )
            return None
        return CRYPTO_HELPER_EXE

    if redownload_if_missing and download_crypto_helper(CRYPTO_HELPER_EXE):
        if verify_crypto_helper_sha256(CRYPTO_HELPER_EXE):
            return CRYPTO_HELPER_EXE
        if enforce_exit_on_mismatch:
            terminate_launcher_immediately(
                parent if show_dialog else None,
                "A downloaded security component failed its integrity check.",
            )
        return None

    return None


def is_main_thread() -> bool:
    app = QApplication.instance()
    if app is None:
        return False
    return threading.current_thread() is threading.main_thread()


def run_crypto_helper(
    args: list[str],
    detached: bool = False,
    timeout: int = 15,
    parent: QWidget | None = None,
    show_dialog: bool = True,
) -> subprocess.Popen | subprocess.CompletedProcess | None:
    helper = ensure_crypto_helper(
        redownload_if_missing=True,
        parent=parent,
        enforce_exit_on_mismatch=True,
        show_dialog=show_dialog,
    )
    if helper is None:
        return None

    cmd = [str(helper), *args]
    flags = 0
    if os.name == "nt":
        flags = (
            (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)
            if detached
            else subprocess.CREATE_NO_WINDOW
        )

    try:
        if detached:
            return subprocess.Popen(
                cmd,
                cwd=str(helper.parent),
                creationflags=flags,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        proc = subprocess.run(
            cmd,
            cwd=str(helper.parent),
            creationflags=flags,
            text=True,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
        if proc.returncode != 0:
            if show_dialog and is_main_thread():
                QMessageBox.critical(parent, "Sign-In Error", "Your saved sign-in could not be processed.")
            return None
        return proc
    except (OSError, subprocess.SubprocessError):
        if not detached and show_dialog and is_main_thread():
            QMessageBox.critical(parent, "Sign-In Error", "The security component could not run.")
        return None


def atomic_write_bytes(target: Path, data: bytes) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(data)
        os.replace(str(tmp), str(target))
    finally:
        tmp.unlink(missing_ok=True)


def sanitize_username_dir(username: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", username.strip())
    return cleaned if cleaned.strip(". ") else "default"


def user_accounts_auth_path(username: str) -> Path:
    return ACCOUNT_DATA_DIR / sanitize_username_dir(username) / "auth.exe"


def parse_plain_auth_bytes(raw: bytes) -> tuple[str, str] | None:
    if not raw:
        return None
    try:
        data = json.loads(raw.decode("utf-8").strip())
        if not isinstance(data, dict):
            return None
        u = str(data.get("username", "")).strip()
        p = str(data.get("password", "")).strip()
        if u and p:
            return u, p
    except Exception:
        pass
    return None


def read_auth_bytes_decrypted(path: Path, parent: QWidget | None = None, show_dialog: bool = False) -> bytes:
    if not path.exists():
        return b""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_file = Path(tmp) / "auth.exe"
        shutil.copy2(str(path), str(tmp_file))
        if run_crypto_helper(["decrypt", str(tmp_file)], parent=parent, show_dialog=show_dialog) is None:
            return b""
        return tmp_file.read_bytes()


def inspect_auth_file(path: Path, allow_decrypt: bool = True) -> tuple[str, str, bool]:
    if not path.exists() or not path.is_file():
        return "", "", False
    try:
        raw = path.read_bytes()
    except Exception:
        return "", "", False

    plain_creds = parse_plain_auth_bytes(raw)
    if plain_creds is not None:
        return plain_creds[0], plain_creds[1], True

    if not allow_decrypt:
        return "", "", False

    dec = read_auth_bytes_decrypted(path, show_dialog=False)
    dec_creds = parse_plain_auth_bytes(dec)
    if dec_creds is not None:
        return dec_creds[0], dec_creds[1], False

    return "", "", False


def encrypt_file_to_temp(src_path: Path) -> bytes | None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_file = Path(tmp) / "auth.exe"
        shutil.copy2(str(src_path), str(tmp_file))
        if run_crypto_helper(["encrypt", str(tmp_file)], show_dialog=False) is None:
            return None
        return tmp_file.read_bytes()


def read_vulnerable_driver_blocklist_flag() -> int | None:
    if os.name != "nt":
        return None
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\CI\Config",
            0,
            winreg.KEY_READ,
        ) as key:
            val, _ = winreg.QueryValueEx(key, "VulnerableDriverBlocklistEnable")
            return int(val)
    except FileNotFoundError:
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SYSTEM\CurrentControlSet",
                0,
                winreg.KEY_READ,
            ) as key:
                val, _ = winreg.QueryValueEx(key, "VulnerableDriverBlocklistEnable")
                return int(val)
        except Exception:
            return None
    except Exception:
        return None


def _normalize_win_path(raw: str) -> str:
    expanded = os.path.expandvars(raw.strip().strip('"'))
    return os.path.normcase(os.path.abspath(expanded))


def has_recorded_exclusion(target_path: Path = PROJECT_ROOT) -> bool:
    if not EXCLUSION_JSON.exists() or not EXCLUSION_JSON.is_file():
        return False
    try:
        data = json.loads(EXCLUSION_JSON.read_text(encoding="utf-8", errors="ignore"))
        if not isinstance(data, dict):
            return False
        status = str(data.get("status") or "").strip().lower()
        if status not in ("added", "already_excluded"):
            return False
        recorded = str(data.get("exclusion_path") or "").strip()
        if not recorded:
            return False
        target = _normalize_win_path(str(target_path))
        excl = _normalize_win_path(recorded)
        return target == excl or target.startswith(excl + os.sep)
    except Exception:
        return False


def get_defender_exclusions_elevated() -> list[str] | None:
    if os.name != "nt":
        return None

    tmp_dir = Path(tempfile.mkdtemp(prefix="mat_excl_"))
    out_file = tmp_dir / "exclusions.txt"
    try:
        ps_cmd = (
            "$p = (Get-MpPreference).ExclusionPath; "
            "if ($p) { ($p -join \"`n\") | Out-File -LiteralPath '"
            + str(out_file).replace("'", "''")
            + "' -Encoding utf8 }"
        )
        launcher_cmd = (
            "Start-Process -Verb RunAs -Wait -WindowStyle Hidden "
            "-FilePath 'powershell.exe' "
            f"-ArgumentList '-NoProfile -NonInteractive -WindowStyle Hidden -Command \"{ps_cmd}\"'"
        )
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", launcher_cmd],
            creationflags=subprocess.CREATE_NO_WINDOW,
            timeout=60,
            check=False,
        )
        if proc.returncode != 0 or not out_file.exists():
            return None
        lines = [line.strip() for line in out_file.read_text(encoding="utf-8", errors="ignore").splitlines() if line.strip()]
        return list(dict.fromkeys(lines))
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


def is_path_excluded(path: Path, exclusions: list[str] | None = None) -> bool | None:
    if has_recorded_exclusion(path):
        return True
    if exclusions is None:
        exclusions = get_defender_exclusions_elevated()
    if exclusions is None:
        return None
    target = _normalize_win_path(str(path))
    for raw_excl in exclusions:
        excl = _normalize_win_path(raw_excl)
        if target == excl or target.startswith(excl + os.sep):
            return True
    return False


def is_process_running(exe_name: str, exclude_pids: set[int] | None = None) -> bool:
    if os.name != "nt":
        return False
    try:
        flags = subprocess.CREATE_NO_WINDOW
        out = subprocess.check_output(
            ["tasklist", "/FI", f"IMAGENAME eq {exe_name}", "/FO", "CSV", "/NH"],
            creationflags=flags,
            text=True,
            stderr=subprocess.DEVNULL,
        )
        excluded = exclude_pids or set()
        target = exe_name.strip().lower()
        for raw_line in out.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("INFO:"):
                continue
            parts = [p.strip('"') for p in line.split('","')]
            if len(parts) < 2:
                continue
            image_name = parts[0].lower()
            try:
                pid = int(parts[1])
            except ValueError:
                continue
            if image_name == target and pid not in excluded:
                return True
        return False
    except Exception:
        return False


def has_running_launcher_instance() -> str | None:
    if os.name != "nt":
        return None
    current_exe = Path(sys.executable).name.lower() if getattr(sys, "frozen", False) else ""
    own_pids = {os.getpid()}
    if current_exe:
        try:
            kernel32 = ctypes.windll.kernel32
            TH32CS_SNAPPROCESS = 0x00000002

            class PROCESSENTRY32W(ctypes.Structure):
                _fields_ = [
                    ("dwSize", ctypes.c_ulong),
                    ("cntUsage", ctypes.c_ulong),
                    ("th32ProcessID", ctypes.c_ulong),
                    ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", ctypes.c_ulong),
                    ("cntThreads", ctypes.c_ulong),
                    ("th32ParentProcessID", ctypes.c_ulong),
                    ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", ctypes.c_ulong),
                    ("szExeFile", ctypes.c_wchar * 260),
                ]

            snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
            if snap != ctypes.c_void_p(-1).value:
                try:
                    entry = PROCESSENTRY32W()
                    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
                    if kernel32.Process32FirstW(snap, ctypes.byref(entry)):
                        while True:
                            if entry.th32ProcessID == os.getpid():
                                if entry.szExeFile.lower() == current_exe:
                                    own_pids.add(int(entry.th32ParentProcessID))
                                break
                            if not kernel32.Process32NextW(snap, ctypes.byref(entry)):
                                break
                finally:
                    kernel32.CloseHandle(snap)
        except Exception:
            pass

    for exe_name in SINGLE_INSTANCE_EXES:
        if exe_name.lower() == current_exe:
            if is_process_running(exe_name, exclude_pids=own_pids):
                return exe_name
        elif is_process_running(exe_name):
            return exe_name
    return None


def acquire_single_instance_mutex(name: str = r"Local\matLauncher_SingleInstance_Mutex"):
    if os.name != "nt":
        return None
    kernel32 = ctypes.windll.kernel32
    ERROR_ALREADY_EXISTS = 183
    handle = kernel32.CreateMutexW(None, False, name)
    if not handle:
        return None
    if kernel32.GetLastError() == ERROR_ALREADY_EXISTS:
        kernel32.CloseHandle(handle)
        return False
    return handle


def terminate_process_tree(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    if proc.poll() is None:
        try:
            if os.name == "nt":
                subprocess.run(
                    ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            else:
                proc.terminate()
                proc.wait(timeout=3)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


# config/auth
def ensure_dirs():
    for d in (
        BASE_DIR,
        SETUP_DIR,
        ASSETS_DIR,
        APP_DIR,
        CRYPTO_HELPER_DIR,
        ACCOUNT_DATA_DIR,
        ANN_DIR,
        PROFILES_DIR,
        ANN_CACHE_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)


def load_config() -> dict:
    ensure_dirs()
    defaults = {
        "setup_complete": False,
        "step1_done": False,
        "step2_done": False,
        "step3_done": False,
        "step3_skipped": False,
        "tint": "#8E44AD",
        "theme": "dark",
        "subscription": "Standard",
        "auto_launch_mode": None,
        "tray_icon_mode": "logo",
        "tray_icon_path": "",
        "encrypt_login": False,
        "last_account_user": "",
        "exclusion_prompt_done": False,
        "allow_window_resize": False,
    }
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                defaults.update(loaded)
        except Exception:
            pass
    if defaults.get("subscription") not in ("Standard", "Pro"):
        defaults["subscription"] = "Standard"
    if defaults.get("tray_icon_mode") not in ("logo", "account", "custom"):
        defaults["tray_icon_mode"] = "logo"
    defaults["allow_window_resize"] = bool(defaults.get("allow_window_resize", False))
    return defaults


def save_config(cfg: dict):
    ensure_dirs()
    atomic_write_bytes(CONFIG_PATH, json.dumps(cfg, indent=2).encode("utf-8"))


def find_stored_account_auth_files() -> list[Path]:
    if not ACCOUNT_DATA_DIR.exists():
        return []
    return [p for p in ACCOUNT_DATA_DIR.glob("*/auth.exe") if p.is_file()]


def migrate_legacy_accounts():
    legacy_dirs = [
        ASSETS_DIR / "accounts",
        *ASSETS_DIR.glob("*/accounts"),
    ]
    candidates = [
        *(p for d in legacy_dirs for p in d.glob("*/auth.exe") if p.is_file()),
        *(p for d in legacy_dirs for p in d.glob("auth.exe") if p.is_file()),
        *ASSETS_DIR.glob("*/auth.exe"),
        ACCOUNTS_AUTH_FILE,
    ]
    for src in candidates:
        if not src.is_file():
            continue
        try:
            if src.parent.parent.resolve() == ACCOUNT_DATA_DIR.resolve():
                continue
        except Exception:
            pass
        user = inspect_auth_file(src)[0]
        if not user:
            continue
        dest = user_accounts_auth_path(user)
        if dest.exists():
            src.unlink(missing_ok=True)
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(str(src), str(dest))


def get_active_auth_path(preferred_user: str = "") -> Path | None:
    if preferred_user:
        user_path = user_accounts_auth_path(preferred_user)
        u, p, _ = inspect_auth_file(user_path, allow_decrypt=True)
        if u and p:
            return user_path
    for candidate in find_stored_account_auth_files():
        u, p, _ = inspect_auth_file(candidate, allow_decrypt=True)
        if u and p:
            return candidate
    u, p, is_plain = inspect_auth_file(AUTH_FILE, allow_decrypt=False)
    if u and p and is_plain:
        return AUTH_FILE
    return None


def has_valid_auth(preferred_user: str = "") -> bool:
    return get_active_auth_path(preferred_user=preferred_user) is not None


def read_auth(preferred_user: str = "") -> tuple[str, str]:
    active = get_active_auth_path(preferred_user=preferred_user)
    if active:
        u, p, _ = inspect_auth_file(active, allow_decrypt=True)
        return u, p
    u, p, is_plain = inspect_auth_file(AUTH_FILE, allow_decrypt=False)
    if u and p and is_plain:
        return u, p
    return "", ""


def write_auth(username: str, password: str, move_to_accounts: bool = True, encrypt: bool = False) -> Path:
    ensure_dirs()
    payload = json.dumps({"password": password, "username": username}).encode("utf-8")
    target = user_accounts_auth_path(username) if move_to_accounts else AUTH_FILE

    target.parent.mkdir(parents=True, exist_ok=True)
    staged = target.with_name(f".{target.name}.{os.getpid()}.stage")
    try:
        staged.write_bytes(payload)
        if encrypt:
            if run_crypto_helper(["encrypt", str(staged)], show_dialog=False) is None:
                raise RuntimeError("Failed to encrypt your sign-in.")
        os.replace(str(staged), str(target))
    finally:
        staged.unlink(missing_ok=True)
    return target


def clear_auth(username: str | None = None):
    if username:
        user_dir = user_accounts_auth_path(username).parent
        shutil.rmtree(user_dir, ignore_errors=True)
        return
    AUTH_FILE.unlink(missing_ok=True)
    ACCOUNTS_AUTH_FILE.unlink(missing_ok=True)
    for path in find_stored_account_auth_files():
        shutil.rmtree(path.parent, ignore_errors=True)


# effects
class SmoothButton(QPushButton):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class GlowButton(SmoothButton):
    def __init__(self, *args):
        super().__init__(*args)
        self.glow = QGraphicsDropShadowEffect(self)
        self.glow.setOffset(0, 4)
        self.glow.setBlurRadius(18)
        self.setGraphicsEffect(self.glow)
        self.anim = QPropertyAnimation(self.glow, b"blurRadius", self)
        self.anim.setDuration(240)
        self.anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _to(self, radius):
        self.anim.stop()
        self.anim.setStartValue(self.glow.blurRadius())
        self.anim.setEndValue(radius)
        self.anim.start()

    def enterEvent(self, e):
        self._to(48)
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._to(18)
        super().leaveEvent(e)


class AnimatedPopupMixin:
    def _init_popup_motion(self):
        self._open_group: QParallelAnimationGroup | None = None
        self._close_group: QParallelAnimationGroup | None = None
        self._closing_anim = False
        self.setWindowOpacity(0.0)

    def show_animated(self, target_pos: QPoint, slide_offset: int = 8):
        if self._close_group:
            self._close_group.stop()
        self._closing_anim = False
        start_pos = QPoint(target_pos.x(), target_pos.y() + slide_offset)
        self.move(start_pos)
        self.setWindowOpacity(0.0)
        self.show()

        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(150)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)

        slide = QPropertyAnimation(self, b"pos", self)
        slide.setDuration(170)
        slide.setStartValue(start_pos)
        slide.setEndValue(target_pos)
        slide.setEasingCurve(QEasingCurve.Type.OutCubic)

        grp = QParallelAnimationGroup(self)
        grp.addAnimation(fade)
        grp.addAnimation(slide)
        grp.start()
        self._open_group = grp

    def close_animated(self, slide_offset: int = 6, on_finished=None):
        try:
            visible = self.isVisible()
        except RuntimeError:
            if on_finished:
                on_finished()
            return
        if not visible or self._closing_anim:
            if on_finished:
                on_finished()
            return
        self._closing_anim = True
        if self._open_group:
            self._open_group.stop()

        start_pos = self.pos()
        end_pos = QPoint(start_pos.x(), start_pos.y() + slide_offset)

        fade = QPropertyAnimation(self, b"windowOpacity", self)
        fade.setDuration(120)
        fade.setStartValue(self.windowOpacity())
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.InCubic)

        slide = QPropertyAnimation(self, b"pos", self)
        slide.setDuration(120)
        slide.setStartValue(start_pos)
        slide.setEndValue(end_pos)
        slide.setEasingCurve(QEasingCurve.Type.InCubic)

        grp = QParallelAnimationGroup(self)
        grp.addAnimation(fade)
        grp.addAnimation(slide)

        def done():
            self._closing_anim = False
            try:
                QWidget.hide(self)
            except RuntimeError:
                pass
            if on_finished:
                on_finished()

        grp.finished.connect(done)
        grp.start()
        self._close_group = grp


def pil_to_qpixmap(img: Image.Image) -> QPixmap:
    rgba = img.convert("RGBA")
    qimg = QImage(rgba.tobytes("raw", "RGBA"), rgba.width, rgba.height, QImage.Format.Format_RGBA8888)
    return QPixmap.fromImage(qimg.copy())


def make_avatar_pixmap(size: int, tint: str) -> QPixmap:
    img = Image.new("RGBA", (size * 2, size * 2), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    s = size * 2
    draw.ellipse((2, 2, s - 2, s - 2), fill=tint)
    draw.ellipse((s * 0.32, s * 0.20, s * 0.68, s * 0.56), fill="#F5F7FA")
    draw.pieslice((s * 0.16, s * 0.58, s * 0.84, s * 1.15), 180, 360, fill="#F5F7FA")
    return pil_to_qpixmap(img).scaled(
        size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )


def make_megaphone_pixmap(size: int, color: str = "#E6E9EF") -> QPixmap:
    s = size * 3
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    draw.polygon(
        [(s * 0.18, s * 0.45), (s * 0.72, s * 0.20), (s * 0.72, s * 0.74), (s * 0.18, s * 0.57)],
        fill=color,
    )
    draw.polygon(
        [(s * 0.32, s * 0.57), (s * 0.44, s * 0.59), (s * 0.38, s * 0.86), (s * 0.26, s * 0.83)],
        fill=color,
    )
    draw.arc((s * 0.64, s * 0.28, s * 0.92, s * 0.66), -55, 55, fill=color, width=max(2, s // 18))
    return pil_to_qpixmap(img).scaled(
        size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )


def load_logo_pixmap(height: int = 24) -> QPixmap | None:
    if not LOGO_PATH.exists():
        return None
    try:
        pm = QPixmap(str(LOGO_PATH))
        if pm.isNull():
            return None
        return pm.scaledToHeight(height, Qt.TransformationMode.SmoothTransformation)
    except Exception:
        return None


def load_tray_icon(cfg: dict, tint: str) -> QIcon:
    mode = cfg.get("tray_icon_mode", "logo")
    if mode == "custom":
        raw_path = (cfg.get("tray_icon_path") or "").strip()
        if raw_path:
            custom_path = Path(raw_path)
            if custom_path.exists() and custom_path.is_file() and custom_path.suffix.lower() in ALLOWED_IMAGE_EXTS:
                pm = QPixmap(str(custom_path))
                if not pm.isNull():
                    return QIcon(
                        pm.scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
                    )
    if mode == "account":
        return QIcon(make_avatar_pixmap(32, tint))
    logo_pm = load_logo_pixmap(32)
    if logo_pm and not logo_pm.isNull():
        return QIcon(logo_pm)
    return QIcon(make_avatar_pixmap(32, tint))


# sync
def download_if_missing(rel_path: str, local_path: Path):
    if local_path.exists():
        return
    try:
        r = requests.get(GITHUB_RAW_BASE + rel_path.replace("\\", "/"), timeout=8)
        if r.status_code == 200:
            atomic_write_bytes(local_path, r.content)
    except Exception:
        pass


def ensure_logo_downloaded() -> bool:
    if LOGO_PATH.exists() and LOGO_PATH.is_file() and LOGO_PATH.stat().st_size > 0:
        pm = QPixmap(str(LOGO_PATH))
        if not pm.isNull():
            return True
    try:
        r = requests.get(GITHUB_RAW_BASE + "assets/logo_transparency.png", headers={"Cache-Control": "no-cache"}, timeout=12)
        r.raise_for_status()
        if r.content:
            atomic_write_bytes(LOGO_PATH, r.content)
            return True
    except Exception:
        pass
    return LOGO_PATH.exists() and LOGO_PATH.is_file() and LOGO_PATH.stat().st_size > 0


def fetch_remote_version() -> str:
    r = requests.get(GITHUB_RAW_BASE + "assets/app/version.txt", headers={"Cache-Control": "no-cache"}, timeout=8)
    r.raise_for_status()
    return r.text.strip()


def read_cached_version() -> str:
    if VERSION_CACHE_PATH.exists():
        try:
            return VERSION_CACHE_PATH.read_text(encoding="utf-8").strip()
        except Exception:
            pass
    return ""


def write_cached_version(ver: str):
    ensure_dirs()
    atomic_write_bytes(VERSION_CACHE_PATH, ver.strip().encode("utf-8"))


def _download_json_file(rel_path: str, local_path: Path) -> list:
    try:
        r = requests.get(
            GITHUB_RAW_BASE + rel_path.replace("\\", "/"),
            headers={"Cache-Control": "no-cache"},
            timeout=8,
        )
        r.raise_for_status()
        parsed = r.json()
        atomic_write_bytes(local_path, json.dumps(parsed, indent=2).encode("utf-8"))
    except Exception:
        pass

    if local_path.exists():
        try:
            loaded = json.loads(local_path.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                return loaded
            if isinstance(loaded, dict):
                for key in ("announcements", "updates", "items"):
                    if isinstance(loaded.get(key), list):
                        return loaded[key]
                # A single announcement/update posted as one bare object rather than
                # wrapped in a list, e.g. {"id": ..., "username": ..., "content": ...}.
                if any(k in loaded for k in ("content", "username", "timestamp", "id")):
                    return [loaded]
        except Exception:
            pass
    return []


def _is_safe_http_url(url: str) -> bool:
    try:
        parsed = urlparse((url or "").strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _format_inline_discord_md(escaped: str) -> str:
    def _link_sub(m: re.Match) -> str:
        label, url = m.group(1), html.unescape(m.group(2))
        if not _is_safe_http_url(url):
            return label
        return f'<a href="{html.escape(url, quote=True)}">{label}</a>'

    escaped = re.sub(r"\[([^\]]+)\]\((https?://[^\s)]+)\)", _link_sub, escaped)
    escaped = re.sub(r"\*\*\*(.+?)\*\*\*", r"<b><i>\1</i></b>", escaped)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"__(.+?)__", r"<u>\1</u>", escaped)
    escaped = re.sub(r"~~(.+?)~~", r"<s>\1</s>", escaped)
    escaped = re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", r"<i>\1</i>", escaped)
    escaped = re.sub(r"(?<!\w)_([^_\n]+)_(?!\w)", r"<i>\1</i>", escaped)
    escaped = re.sub(
        r"\|\|(.+?)\|\|",
        r"<span style='background:#3A3F4A;color:#ECEFF4;padding:0 4px;border-radius:3px;'>\1</span>",
        escaped,
    )
    return escaped


def _discord_md_to_qt_html(text: str) -> str:
    if not text:
        return ""

    code_blocks: list[str] = []
    inline_codes: list[str] = []

    def _save_block(match: re.Match) -> str:
        code = html.escape(match.group(1).strip("\r\n"))
        code_blocks.append(
            f"<pre style='background:#12141C;border:1px solid #2B3040;border-radius:8px;"
            f"padding:8px;font-family:Consolas,monospace;white-space:pre-wrap;'>{code}</pre>"
        )
        return f"\x00CODEBLOCK{len(code_blocks) - 1}\x00"

    def _save_inline(match: re.Match) -> str:
        code = html.escape(match.group(1))
        inline_codes.append(
            f"<code style='background:#12141C;padding:1px 5px;border-radius:4px;"
            f"font-family:Consolas,monospace;'>{code}</code>"
        )
        return f"\x00INLINECODE{len(inline_codes) - 1}\x00"

    text = re.sub(r"```(?:[a-zA-Z0-9_-]+\n)?(.*?)```", _save_block, text, flags=re.DOTALL)
    text = re.sub(r"`([^`\n]+)`", _save_inline, text)

    lines = text.splitlines()
    out_lines: list[str] = []
    quote_buf: list[str] = []

    def _flush_quote():
        if quote_buf:
            q_html = "<br>".join(quote_buf)
            out_lines.append(
                f"<div style='border-left:3px solid #5865F2;padding-left:10px;color:#C5CDD9;'>{q_html}</div>"
            )
            quote_buf.clear()

    for raw_line in lines:
        escaped = html.escape(raw_line)

        if raw_line.startswith("> "):
            quote_buf.append(_format_inline_discord_md(escaped[2:]))
            continue
        _flush_quote()

        if raw_line.startswith("### "):
            out_lines.append(
                f"<div style='font-size:14px;font-weight:700;margin:4px 0 2px;'>{_format_inline_discord_md(escaped[4:])}</div>"
            )
        elif raw_line.startswith("## "):
            out_lines.append(
                f"<div style='font-size:16px;font-weight:700;margin:5px 0 2px;'>{_format_inline_discord_md(escaped[3:])}</div>"
            )
        elif raw_line.startswith("# "):
            out_lines.append(
                f"<div style='font-size:18px;font-weight:700;margin:6px 0 3px;'>{_format_inline_discord_md(escaped[2:])}</div>"
            )
        elif raw_line.startswith("-# "):
            out_lines.append(f"<div style='font-size:11px;color:#9BA4B4;'>{_format_inline_discord_md(escaped[3:])}</div>")
        elif re.match(r"^\s*[-*]\s+", raw_line):
            item = re.sub(r"^\s*[-*]\s+", "", escaped)
            out_lines.append(f"• {_format_inline_discord_md(item)}")
        else:
            out_lines.append(_format_inline_discord_md(escaped))

    _flush_quote()
    rendered = "<br>".join(out_lines)

    for idx, block_html in enumerate(code_blocks):
        rendered = rendered.replace(f"\x00CODEBLOCK{idx}\x00", block_html)
    for idx, code_html in enumerate(inline_codes):
        rendered = rendered.replace(f"\x00INLINECODE{idx}\x00", code_html)
    return rendered


def _cache_announcement_media(url: str) -> Path | None:
    if not _is_safe_http_url(url):
        return None
    ANN_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    ext = Path(urlparse(url).path).suffix.lower()
    if ext not in IMAGE_EXTS:
        ext = ".bin"
    digest = hashlib.sha256(url.encode("utf-8")).hexdigest()[:24]
    dest = ANN_CACHE_DIR / f"{digest}{ext}"
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    try:
        with requests.get(url, stream=True, timeout=12) as resp:
            resp.raise_for_status()
            buf = bytearray()
            for chunk in resp.iter_content(65536):
                if chunk:
                    buf.extend(chunk)
                    if len(buf) > 8 * 1024 * 1024:
                        return None
            if not buf:
                return None
            atomic_write_bytes(dest, bytes(buf))
            return dest
    except Exception:
        return None


def _prefetch_announcement_media(items: list) -> None:
    for item in items:
        if not isinstance(item, dict):
            continue
        for att in item.get("attachments") or []:
            if isinstance(att, dict):
                url = str(att.get("url") or "").strip()
                ctype = str(att.get("content_type") or "").lower()
                ext = Path(urlparse(url).path).suffix.lower()
                if ctype.startswith("image/") or ext in IMAGE_EXTS:
                    _cache_announcement_media(url)
        for emb in item.get("embeds") or []:
            if not isinstance(emb, dict):
                continue
            for key in ("image", "thumbnail"):
                raw = emb.get(key)
                url = raw.get("url", "") if isinstance(raw, dict) else str(raw or "")
                if url:
                    _cache_announcement_media(url.strip())


def fetch_announcements_data() -> dict:
    ensure_dirs()
    ensure_logo_downloaded()
    for rel, dest in (
        ("assets/announcements/profiles/vault.webp", PROFILES_DIR / "vault.webp"),
        ("assets/announcements/profiles/vain.webp", PROFILES_DIR / "vain.webp"),
    ):
        download_if_missing(rel, dest)

    announcements = _download_json_file("assets/announcements/annc.json", ANN_DIR / "annc.json")
    updates = _download_json_file("assets/announcements/upd.json", ANN_DIR / "upd.json")
    out = {"updates": updates, "announcements": announcements, "raw_gist": ""}

    if not announcements and not updates and STATUS_CACHE.exists():
        try:
            cached = json.loads(STATUS_CACHE.read_text(encoding="utf-8"))
            if isinstance(cached, dict):
                out = {
                    "updates": cached.get("updates", []),
                    "announcements": cached.get("announcements", []),
                    "raw_gist": "",
                }
                _prefetch_announcement_media(out["announcements"])
                _prefetch_announcement_media(out["updates"])
                return out
        except Exception:
            pass

    _prefetch_announcement_media(announcements)
    _prefetch_announcement_media(updates)
    atomic_write_bytes(STATUS_CACHE, json.dumps(out, indent=2).encode("utf-8"))
    return out


BOOTSTRAP_FILES: tuple[tuple[str, Path, str | None], ...] = (
    ("assets/logo_transparency.png", LOGO_PATH, None),
    ("assets/announcements/annc.json", ANN_DIR / "annc.json", None),
    ("assets/announcements/upd.json", ANN_DIR / "upd.json", None),
    ("assets/announcements/profiles/vain.webp", PROFILES_DIR / "vain.webp", None),
    ("assets/announcements/profiles/vault.webp", PROFILES_DIR / "vault.webp", None),
    ("assets/app/version.txt", APP_VERSION_FILE, None),
    ("assets/app/helper/crypt.exe", CRYPTO_HELPER_EXE, EXPECTED_CRYPTO_SHA256 or None),
    ("assets/app/helper/excmgr.bat", EXCMGR_BAT, EXPECTED_EXCMGR_SHA256 or None),
)


def _download_bootstrap_file(rel_path: str, dest: Path, expected_sha256: str | None = None) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
    normalized_hash = expected_sha256.strip().lower() if expected_sha256 else None
    urls = (
        CRYPTO_HELPER_URLS if rel_path.endswith("crypt.exe")
        else EXCMGR_URLS if rel_path.endswith("excmgr.bat")
        else (GITHUB_RAW_BASE + rel_path,)
    )
    for url in urls:
        try:
            with requests.get(url, headers={"Cache-Control": "no-cache"}, stream=True, timeout=20) as resp:
                resp.raise_for_status()
                with open(tmp, "wb") as fp:
                    for chunk in resp.iter_content(65536):
                        if chunk:
                            fp.write(chunk)
            if not tmp.exists() or tmp.stat().st_size == 0:
                tmp.unlink(missing_ok=True)
                continue
            if normalized_hash and not hmac.compare_digest(sha256_file(tmp), normalized_hash):
                tmp.unlink(missing_ok=True)
                continue
            os.replace(str(tmp), str(dest))
            return True
        except Exception:
            tmp.unlink(missing_ok=True)
    return False


def ensure_first_launch_assets(force: bool = False) -> list[str]:
    ensure_dirs()
    missing_or_failed: list[str] = []
    for rel_path, dest, expected_sha in BOOTSTRAP_FILES:
        normalized_hash = expected_sha.strip().lower() if expected_sha else None
        exists_ok = dest.exists() and dest.is_file() and dest.stat().st_size > 0
        if exists_ok and normalized_hash:
            exists_ok = hmac.compare_digest(sha256_file(dest), normalized_hash)
        if not force and exists_ok:
            continue
        if not _download_bootstrap_file(rel_path, dest, normalized_hash):
            missing_or_failed.append(rel_path)
    return missing_or_failed


# dialogue
class LaunchPipPopup(AnimatedPopupMixin, QWidget):
    def __init__(self, parent, on_usermode, on_kernel, on_check_updates, usable=(True, True), offline=False):
        super().__init__(parent, Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self._init_popup_motion()
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        panel = QFrame()
        panel.setObjectName("panel")
        panel.setStyleSheet(
            "#panel { background: #1B1E27; border: 1px solid #323848; border-radius: 14px; }"
            "QPushButton { background: transparent; color: #EEF0F6; border: none; border-radius: 9px; "
            "padding: 10px 14px; text-align: left; min-width: 220px; }"
            "QPushButton:hover { background: #2A2F3D; }"
            "QPushButton:disabled { color: #5D6374; }"
        )
        outer.addWidget(panel)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(2)
        for text, ok, action in (
            ("Usermode (recommended)", usable[0], on_usermode),
            ("Kernel", usable[1], on_kernel),
            ("Redownload files" if offline else "Check for updates", True, on_check_updates),
        ):
            btn = SmoothButton(text if ok else f"{text} (files missing)")
            btn.setEnabled(ok)
            btn.clicked.connect(lambda _, a=action: self.close_animated(on_finished=a))
            lay.addWidget(btn)


class FixArticleCard(QFrame):
    def __init__(self, fix: dict, on_select):
        super().__init__()
        self.fix = fix
        self.on_select = on_select
        self.setProperty("class", "card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 11, 14, 11)
        lay.setSpacing(4)

        hdr = QHBoxLayout()
        title = QLabel(fix["title"])
        title.setStyleSheet("font-weight: 700; font-size: 13px;")
        arrow = QLabel("View steps →")
        arrow.setProperty("class", "muted")
        hdr.addWidget(title)
        hdr.addStretch()
        hdr.addWidget(arrow)

        summary = QLabel(fix["summary"])
        summary.setProperty("class", "muted")
        summary.setWordWrap(True)

        lay.addLayout(hdr)
        lay.addWidget(summary)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self.on_select:
            self.on_select(self.fix)
        super().mouseReleaseEvent(event)


class ReplySpineWidget(QWidget):
    """Draws the Discord-style L-shaped reply connector line from above the avatar to the reply row."""

    def __init__(self, color: str = "#6B7280", parent: QWidget | None = None):
        super().__init__(parent)
        self._color = QColor(color)
        self.setFixedSize(36, 20)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def set_color(self, color: str):
        self._color = QColor(color)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(self._color)
        pen.setWidthF(2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)

        # Center X aligns with the 28px avatar below (14px + left margin offset)
        x_start = 18.0
        y_bottom = float(self.height())
        y_curve = 9.0
        radius = 6.0
        x_end = float(self.width()) - 2.0

        path = QPainterPath()
        path.moveTo(x_start, y_bottom)
        path.lineTo(x_start, y_curve + radius)
        path.quadTo(x_start, y_curve, x_start + radius, y_curve)
        path.lineTo(x_end, y_curve)
        painter.drawPath(path)
        painter.end()


class AccountLoginDialog(QDialog):
    def __init__(self, parent, title: str = "Switch Account"):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setFixedWidth(320)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)

        form = QFormLayout()
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("Username")
        self.pass_input = QLineEdit()
        self.pass_input.setPlaceholderText("Password")
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("Username", self.user_input)
        form.addRow("Password", self.pass_input)
        lay.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        btns.accepted.connect(self._on_save)
        btns.rejected.connect(self.reject)
        lay.addWidget(btns)

    def _on_save(self):
        if not self.user_input.text().strip() or not self.pass_input.text().strip():
            QMessageBox.warning(self, "Missing Info", "Enter both a username and password.")
            return
        self.accept()

    def credentials(self) -> tuple[str, str]:
        return self.user_input.text().strip(), self.pass_input.text().strip()


class _CredentialLoader(QObject):
    loaded = Signal(str, str)


def _make_eye_icon(revealed: bool, size: int = 16, color: str = "#9BA4B4") -> QIcon:
    """Draw a clean eye icon (slashed when hidden, open when revealed)."""
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    pen = QPen(QColor(color))
    pen.setWidthF(1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    path = QPainterPath()
    path.moveTo(1.5, size * 0.5)
    path.quadTo(size * 0.5, size * 0.16, size - 1.5, size * 0.5)
    path.quadTo(size * 0.5, size * 0.84, 1.5, size * 0.5)
    painter.drawPath(path)

    r = size * 0.15
    painter.setBrush(QColor(color))
    painter.drawEllipse(QPoint(size // 2, size // 2), int(round(r)), int(round(r)))

    if not revealed:
        slash_pen = QPen(QColor(color))
        slash_pen.setWidthF(1.6)
        slash_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(slash_pen)
        painter.drawLine(int(round(size * 0.18)), int(round(size * 0.82)), int(round(size * 0.82)), int(round(size * 0.18)))

    painter.end()
    return QIcon(pm)


class AccountPopup(AnimatedPopupMixin, QWidget):
    def __init__(self, parent, cfg: dict, on_close, on_state_changed):
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint)
        self._init_popup_motion()
        self.cfg = cfg
        self.on_close = on_close
        self.on_state_changed = on_state_changed
        self.revealed = False
        self._allow_close = False
        self._is_closing = False
        self.pw_raw = ""
        self._creds_ready = False

        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        self.setMinimumWidth(312)
        self.setMaximumWidth(312)
        self.setStyleSheet(
            "QWidget { background: #23262C; color: #ECEFF4; border: 1px solid #3A3F4A; border-radius: 12px; }"
            "QLabel { background: transparent; border: none; }"
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 12)
        root.setSpacing(10)

        bar = QFrame()
        bar.setFixedHeight(36)
        bar.setStyleSheet(
            "background: #1B1D22; border-top-left-radius: 12px; border-top-right-radius: 12px; border: none;"
        )
        bar_lay = QHBoxLayout(bar)
        bar_lay.setContentsMargins(12, 0, 8, 0)
        title = QLabel("Account")
        title.setStyleSheet("font-weight: 600; font-size: 12px;")
        close_btn = SmoothButton("✕")
        close_btn.setFixedSize(24, 24)
        close_btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; color: #ECEFF4; font-weight: 600; }"
            "QPushButton:hover { background: #2F343E; border-radius: 6px; }"
        )
        close_btn.clicked.connect(self._manual_close)
        bar_lay.addWidget(title)
        bar_lay.addStretch()
        bar_lay.addWidget(close_btn)
        root.addWidget(bar)

        self._cred_loader = _CredentialLoader()
        self._cred_loader.loaded.connect(self._apply_credentials)

        info_box = QFrame()
        info_box.setStyleSheet("background: transparent; border: none;")
        info_lay = QVBoxLayout(info_box)
        info_lay.setContentsMargins(14, 2, 14, 2)
        info_lay.setSpacing(6)

        user_row = QHBoxLayout()
        user_row.setSpacing(8)
        cap1 = QLabel("Username")
        cap1.setStyleSheet("font-size: 11px; color: #7D8695;")
        cap1.setFixedWidth(72)
        self.user_lbl = QLabel("Loading…")
        self.user_lbl.setStyleSheet("font-size: 12px;")
        self.user_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        user_row.addWidget(cap1)
        user_row.addWidget(self.user_lbl, 1)
        info_lay.addLayout(user_row)

        pw_row = QHBoxLayout()
        pw_row.setSpacing(8)
        cap2 = QLabel("Password")
        cap2.setStyleSheet("font-size: 11px; color: #7D8695;")
        cap2.setFixedWidth(72)
        self.pw_lbl = QLabel("Loading…")
        self.pw_lbl.setStyleSheet("font-size: 12px; color: #C5CDD9;")
        self.pw_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        self.eye_btn = SmoothButton()
        self.eye_btn.setFixedSize(26, 24)
        self.eye_btn.setToolTip("Show password")
        self.eye_btn.setStyleSheet(
            "QPushButton { background: transparent; border: none; border-radius: 6px; padding: 0; }"
            "QPushButton:hover { background: #2F343E; }"
            "QPushButton:disabled { background: transparent; opacity: 0.45; }"
        )
        self.eye_btn.setEnabled(False)
        self.eye_btn.hide()
        self.eye_btn.clicked.connect(self.toggle_pw)

        pw_row.addWidget(cap2)
        pw_row.addWidget(self.pw_lbl, 1)
        pw_row.addWidget(self.eye_btn)
        info_lay.addLayout(pw_row)
        root.addWidget(info_box)

        threading.Thread(target=self._fetch_credentials, daemon=True).start()

        actions_lay = QVBoxLayout()
        actions_lay.setContentsMargins(12, 0, 12, 0)
        actions_lay.setSpacing(7)

        self.sub_btn = SmoothButton(self.cfg.get("subscription", "Standard"))
        self.sub_btn.setStyleSheet(
            "QPushButton { background: #2D323B; color: #ECEFF4; border: 1px solid #414855; "
            "border-radius: 8px; padding: 7px 10px; text-align: center; font-weight: 600; }"
            "QPushButton:hover { background: #363C47; }"
        )
        self.sub_menu = QMenu(self)
        for tier in ("Standard", "Pro"):
            act = self.sub_menu.addAction(tier)
            act.triggered.connect(lambda _, t=tier: self._set_subscription(t))
        self.sub_btn.setMenu(self.sub_menu)
        actions_lay.addWidget(self.sub_btn)

        switch_btn = SmoothButton("Switch Accounts")
        switch_btn.setStyleSheet(
            "QPushButton { background: #2D323B; color: #ECEFF4; border: 1px solid #414855; "
            "border-radius: 8px; padding: 7px 10px; font-weight: 600; }"
            "QPushButton:hover { background: #363C47; }"
        )
        switch_btn.clicked.connect(self._switch_account)
        actions_lay.addWidget(switch_btn)

        logout_btn = SmoothButton("Log Out")
        logout_btn.setStyleSheet(
            "QPushButton { background: #5A2830; color: #FFFFFF; border: none; "
            "border-radius: 8px; padding: 7px 10px; font-weight: 600; }"
            "QPushButton:hover { background: #70323C; }"
        )
        logout_btn.clicked.connect(self._log_out)
        actions_lay.addWidget(logout_btn)

        root.addLayout(actions_lay)

    def _manual_close(self):
        if self._is_closing:
            return
        self._allow_close = True
        self._is_closing = True
        cb = self.on_close
        self.on_close = None
        if cb is not None:
            try:
                cb()
            except Exception:
                pass
        try:
            self._cred_loader.loaded.disconnect(self._apply_credentials)
        except Exception:
            pass
        for anim in (self._open_group, self._close_group):
            if anim is not None:
                try:
                    anim.stop()
                except Exception:
                    pass
        if hasattr(self, "sub_menu") and self.sub_menu is not None:
            try:
                self.sub_menu.hide()
                self.sub_menu.close()
            except Exception:
                pass
        try:
            self.setWindowOpacity(0.0)
        except Exception:
            pass
        try:
            QWidget.hide(self)
        except Exception:
            pass
        try:
            self.setParent(None)
        except Exception:
            pass
        try:
            self.close()
        except Exception:
            pass
        try:
            self.deleteLater()
        except Exception:
            pass

    def force_destroy(self):
        self._manual_close()

    def close_now(self):
        self._manual_close()

    def _sync_eye_icon(self):
        if self._is_closing:
            return
        try:
            color = "#ECEFF4" if self.revealed else "#9BA4B4"
            self.eye_btn.setIcon(_make_eye_icon(self.revealed, size=16, color=color))
            self.eye_btn.setToolTip("Hide password" if self.revealed else "Show password")
        except RuntimeError:
            pass

    def _fetch_credentials(self):
        try:
            user, pw = read_auth(self.cfg.get("last_account_user", ""))
        except Exception:
            user, pw = "", ""
        if self._is_closing:
            return
        try:
            self._cred_loader.loaded.emit(user, pw)
        except RuntimeError:
            pass

    def _fit(self, label: QLabel, text: str):
        try:
            metrics = label.fontMetrics()
            width = label.width() if label.width() > 0 else 150
            label.setText(metrics.elidedText(text, Qt.TextElideMode.ElideRight, width))
        except RuntimeError:
            pass

    def _apply_credentials(self, user: str, pw: str):
        if self._is_closing:
            return
        self.pw_raw = pw
        self._creds_ready = True
        has_pw = bool(pw)
        try:
            self.eye_btn.setEnabled(has_pw)
            self.eye_btn.setVisible(has_pw)
            self._fit(self.user_lbl, user or "Not signed in")
            self.hide_password()
        except RuntimeError:
            pass

    def toggle_pw(self):
        if self._is_closing or not self._creds_ready or not self.pw_raw:
            return
        self.revealed = not self.revealed
        self._sync_eye_icon()
        self._fit(self.pw_lbl, self.pw_raw if self.revealed else "•" * max(8, len(self.pw_raw)))

    def hide_password(self):
        if self._is_closing:
            return
        self.revealed = False
        try:
            if self.eye_btn.isVisible():
                self._sync_eye_icon()
            self._fit(self.pw_lbl, ("•" * max(8, len(self.pw_raw))) if self.pw_raw else "Not set")
        except RuntimeError:
            pass

    def _set_subscription(self, tier: str):
        self.cfg["subscription"] = tier
        save_config(self.cfg)
        self.sub_btn.setText(tier)
        self.on_state_changed()

    def _switch_account(self):
        reply = QMessageBox.question(
            self,
            "Switch Accounts",
            "Are you sure you want to switch accounts?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        dlg = AccountLoginDialog(self, "Switch Accounts")
        if dlg.exec() == QDialog.DialogCode.Accepted:
            u, p = dlg.credentials()
            write_auth(u, p, move_to_accounts=True, encrypt=bool(self.cfg.get("encrypt_login", False)))
            self.pw_raw = p
            self._creds_ready = True
            self.eye_btn.setEnabled(True)
            self.eye_btn.show()
            self._fit(self.user_lbl, u)
            self.hide_password()
            self.cfg["last_account_user"] = u
            self.cfg["step3_skipped"] = False
            self.cfg["step3_done"] = True
            save_config(self.cfg)
            self.on_state_changed()

    def _log_out(self):
        reply = QMessageBox.question(
            self,
            "Log Out",
            "Are you sure you want to log out and remove saved credentials?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        active_user = (self.cfg.get("last_account_user") or "").strip()
        clear_auth(active_user or None)
        self.pw_raw = ""
        self._creds_ready = False
        self.eye_btn.setEnabled(False)
        self.eye_btn.hide()
        self._fit(self.user_lbl, "Not signed in")
        self.hide_password()
        self.cfg["last_account_user"] = ""
        self.cfg["step3_done"] = False
        save_config(self.cfg)
        self.on_state_changed()

    def closeEvent(self, event):
        if self._allow_close:
            super().closeEvent(event)
            return
        event.ignore()
        self._manual_close()


# workers
class WorkerSignals(QObject):
    status = Signal(str)
    btn_status = Signal(str)
    done = Signal(bool, str)
    update_check = Signal(str)
    download_error = Signal(bool)
    crypto_lock = Signal(bool, str)
    session_state = Signal(bool, str)
    require_relogin = Signal(str)
    announcements_ready = Signal()
    exclusion_check_done = Signal(bool)
    logo_ready = Signal()


# main wnd
class MatLauncherWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = load_config()
        self.signals = WorkerSignals()
        self.signals.status.connect(self._on_worker_status)
        self.signals.btn_status.connect(self._on_launch_btn_status)
        self.signals.done.connect(self._on_worker_done)
        self.signals.update_check.connect(self._on_update_check)
        self.signals.download_error.connect(self._set_download_error_notice_visible)
        self.signals.crypto_lock.connect(self._set_crypto_ui_lock)
        self.signals.session_state.connect(self._set_launch_session_active)
        self.signals.require_relogin.connect(self._handle_require_relogin)
        self.signals.announcements_ready.connect(self._populate_announcements_lists)
        self.signals.exclusion_check_done.connect(self._on_exclusion_check_done)
        self.signals.logo_ready.connect(self._apply_theme)

        self.setWindowTitle("matLauncher")
        self.account_popup: AccountPopup | None = None
        self.launch_pip: LaunchPipPopup | None = None
        self._verbose_timers: dict[int, QTimer] = {}
        self._state_lock = threading.Lock()
        self.busy = False
        self._offline = False
        self.active_task = ""
        self._pending_exe_to_run = "usermode.exe"
        self._crypto_locked = False
        self._launch_failed = False
        self._launch_session_active = False
        self._cancel_event = threading.Event()
        self._active_target_exe = ""
        self._active_auth_user = ""
        self._helper_proc: subprocess.Popen | None = None
        self._excmgr_proc: subprocess.Popen | None = None
        self._launched_proc: subprocess.Popen | None = None
        self._session_timer = QTimer(self)
        self._session_timer.setInterval(1500)
        self._session_timer.timeout.connect(self._poll_active_session)

        self._excmgr_poll_timer = QTimer(self)
        self._excmgr_poll_timer.setInterval(200)
        self._excmgr_poll_timer.timeout.connect(self._poll_excmgr_completion)
        self._excmgr_deadline: float = 0.0
        self._excmgr_running = False

        self.announcements_data = {"updates": [], "announcements": [], "raw_gist": ""}
        self._in_announcements = False
        self._force_exit = False
        self._active_anims: list[QPropertyAnimation] = []
        self._resize_anim: QPropertyAnimation | None = None
        self._latest_remote_version: str = read_cached_version()
        self._fixes_by_id: dict[str, dict] = {}

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self._build_setup_page()
        self._build_main_page()
        self.stack.addWidget(self.setup_page)
        self.stack.addWidget(self.main_page)
        self._init_verbose_timers()

        self._apply_theme()
        self._setup_tray()

        self.auto_timer = QTimer(self)
        self.auto_timer.setInterval(4000)
        self.auto_timer.timeout.connect(self._poll_auto_launch)
        if self.cfg.get("auto_launch_mode") in ("usermode", "kernel"):
            self.auto_timer.start()

        if self.cfg.get("setup_complete", False):
            self.stack.setCurrentWidget(self.main_page)
            self._apply_window_size_policy(*MAIN_WINDOW_SIZE)
        else:
            self.stack.setCurrentWidget(self.setup_page)
            self._apply_window_size_policy(*SETUP_WINDOW_SIZE)
            self._refresh_step_locks()

        self._set_download_error_notice_visible(False, animate=False)

        if CRYPTO_HELPER_EXE.exists() and not verify_crypto_helper_sha256(CRYPTO_HELPER_EXE):
            terminate_launcher_immediately(self, "A security check failed on startup.")

        threading.Thread(target=self._bootstrap_logo_and_assets, daemon=True).start()

        migrate_legacy_accounts()
        self._audit_base_auth_on_startup()
        threading.Thread(target=self._check_version_on_startup, daemon=True).start()

        if not self.cfg.get("exclusion_prompt_done"):
            if has_recorded_exclusion(PROJECT_ROOT):
                self.cfg["exclusion_prompt_done"] = True
                save_config(self.cfg)
            else:
                QTimer.singleShot(250, self._check_exclusion_async_for_prompt)

    def _bootstrap_logo_and_assets(self):
        if ensure_logo_downloaded():
            self.signals.logo_ready.emit()
        is_first_launch = not self.cfg.get("setup_complete", False)
        if is_first_launch or not (
            APP_VERSION_FILE.exists()
            and (PROFILES_DIR / "vain.webp").exists()
            and (PROFILES_DIR / "vault.webp").exists()
        ):
            ensure_first_launch_assets()

    def _apply_window_size_policy(self, w: int, h: int):
        resizable = bool(self.cfg.get("allow_window_resize", False))
        if resizable:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
            self.resize(w, h)
        else:
            self.setFixedSize(w, h)

    def _toggle_allow_window_resize(self, checked: bool):
        self.cfg["allow_window_resize"] = bool(checked)
        save_config(self.cfg)
        target_w, target_h = ANN_WINDOW_SIZE if self._in_announcements else MAIN_WINDOW_SIZE
        self._apply_window_size_policy(target_w, target_h)

    def _live_account_popup(self) -> AccountPopup | None:
        popup = self.account_popup
        if popup is None:
            return None
        try:
            if getattr(popup, "_is_closing", False):
                return None
            _ = popup.isVisible()
            return popup
        except RuntimeError:
            self.account_popup = None
            app = QApplication.instance()
            if app is not None:
                try:
                    app.removeEventFilter(self)
                except Exception:
                    pass
            return None

    def moveEvent(self, event):
        super().moveEvent(event)
        self._close_account_popup()

    def eventFilter(self, obj, event):
        popup = self._live_account_popup()
        if event.type() == QEvent.Type.MouseButtonPress and popup is not None:
            try:
                if not popup.isVisible():
                    return super().eventFilter(obj, event)
                popup_win = popup.windowHandle()
                clicked_inside = False

                if isinstance(obj, QWidget):
                    clicked_inside = obj is popup or popup.isAncestorOf(obj)
                elif isinstance(obj, QWindow):
                    clicked_inside = popup_win is not None and (obj is popup_win or popup_win.isAncestorOf(obj))

                if not clicked_inside:
                    self._close_account_popup()
            except RuntimeError:
                self.account_popup = None

        return super().eventFilter(obj, event)

    def _close_account_popup(self):
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except Exception:
                pass
        popup = self._live_account_popup()
        if popup is None:
            self.account_popup = None
            return
        try:
            popup.hide_password()
            popup.close_animated(on_finished=self._on_account_popup_closed)
        except RuntimeError:
            self.account_popup = None

    def _on_account_popup_closed(self):
        self.account_popup = None
        app = QApplication.instance()
        if app is not None:
            try:
                app.removeEventFilter(self)
            except Exception:
                pass

    def _init_verbose_timers(self):
        for label in (self.launch_status, self.s1_status):
            t = QTimer(self)
            t.setSingleShot(True)
            t.setInterval(10000)
            t.timeout.connect(label.hide)
            self._verbose_timers[id(label)] = t

    def _set_verbose(self, label: QLabel, text: str):
        label.setText(text)
        label.show()
        timer = self._verbose_timers.get(id(label))
        if timer:
            timer.start()

    def _hide_verbose(self, label: QLabel):
        label.hide()
        timer = self._verbose_timers.get(id(label))
        if timer:
            timer.stop()

    def _check_exclusion_async_for_prompt(self):
        if os.name != "nt":
            self.cfg["exclusion_prompt_done"] = True
            save_config(self.cfg)
            return

        def worker():
            already = has_recorded_exclusion(PROJECT_ROOT)
            if not already:
                exclusions = get_defender_exclusions_elevated()
                if exclusions is not None:
                    already = bool(is_path_excluded(PROJECT_ROOT, exclusions=exclusions))
            self.signals.exclusion_check_done.emit(already)

        threading.Thread(target=worker, daemon=True).start()

    def _on_exclusion_check_done(self, already_excluded: bool):
        if already_excluded:
            self.cfg["exclusion_prompt_done"] = True
            save_config(self.cfg)
            return
        self._show_first_launch_exclusion_prompt()

    def _show_first_launch_exclusion_prompt(self):
        if os.name != "nt" or self.cfg.get("exclusion_prompt_done"):
            return

        self.cfg["exclusion_prompt_done"] = True
        save_config(self.cfg)

        dlg = QDialog(self)
        dlg.setWindowTitle("First Launch Requirement")
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(22, 20, 22, 18)
        lay.setSpacing(16)
        msg = QLabel(
            "In order to ensure files aren't removed by your antivirus, you need to add "
            f"{PROJECT_ROOT} as an exclusion."
        )
        msg.setWordWrap(True)
        lay.addWidget(msg)
        row = QHBoxLayout()
        skip_btn = SmoothButton("Skip")
        skip_btn.setProperty("class", "ghost")
        add_btn = SmoothButton("Add Folder Exclusion")
        row.addWidget(skip_btn)
        row.addStretch()
        row.addWidget(add_btn)
        lay.addLayout(row)

        def do_add():
            dlg.accept()
            self._open_exclusion_manager()

        add_btn.clicked.connect(do_add)
        skip_btn.clicked.connect(dlg.reject)
        dlg.exec()

    def _audit_base_auth_on_startup(self):
        if not AUTH_FILE.exists():
            return
        user, pw, is_plain = inspect_auth_file(AUTH_FILE, allow_decrypt=False)
        if user and pw and is_plain:
            if self.cfg.get("encrypt_login", False):
                self._migrate_base_auth_to_accounts(user, pw)
            return
        AUTH_FILE.unlink(missing_ok=True)
        self._handle_require_relogin("Your saved sign-in was invalid and has been removed. Please sign in again.")

    def _handle_require_relogin(self, message: str):
        self.cfg["step3_done"] = False
        self.cfg["step3_skipped"] = False
        self.cfg["setup_complete"] = False
        save_config(self.cfg)
        self.stack.setCurrentWidget(self.setup_page)
        self._apply_window_size_policy(*SETUP_WINDOW_SIZE)
        self._refresh_step_locks()
        QMessageBox.warning(self, "Sign In Required", message)

    def _migrate_base_auth_to_accounts(self, username: str, password: str):
        write_auth(username, password, move_to_accounts=True, encrypt=True)
        AUTH_FILE.unlink(missing_ok=True)
        self.cfg["last_account_user"] = username
        self.cfg["step3_done"] = True
        save_config(self.cfg)

    def _on_launch_btn_status(self, text: str):
        if not self._launch_session_active:
            self.launch_btn.setText(text)

    def _reset_launch_btn_normal(self):
        self._launch_failed = False
        self.launch_btn.setStyleSheet("")
        self.launch_btn.setText("Launch Matcha")
        self._apply_theme()

    def _set_crypto_ui_lock(self, locked: bool, reason: str = ""):
        self._crypto_locked = locked
        if reason:
            self._set_verbose(self.launch_status, reason)
        for w in (
            self.home_btn,
            self.settings_btn,
            self.fixes_btn,
            self.ann_btn,
            self.acct_btn,
            self.views,
            self.setup_page,
        ):
            w.setEnabled(not locked)
        self.launch_btn.setEnabled(not locked)
        self.skip_dl_btn.setEnabled(not locked)

    def _set_launch_session_active(self, active: bool, exe_name: str = ""):
        self._launch_session_active = active
        self._active_target_exe = exe_name if active else ""
        if active:
            self._launch_failed = False
            self.launch_btn.setText("Stop")
            self.launch_btn.setStyleSheet(
                "background: #B91C1C; color: #FFFFFF; border: none; border-radius: 10px; "
                "padding: 8px 16px; font-weight: 700;"
            )
            self.launch_btn.glow.setColor(QColor("#B91C1C"))
            self._session_timer.start()
            self._set_verbose(self.launch_status, f"{exe_name} is running.")
        else:
            self._session_timer.stop()
            self._reset_launch_btn_normal()
            self._hide_verbose(self.launch_status)

    def _cleanup_base_auth_after_session(self, reason: str = "Ending session..."):
        self.signals.crypto_lock.emit(True, reason)
        try:
            time.sleep(0.5)
            AUTH_FILE.unlink(missing_ok=True)
            if self.cfg.get("encrypt_login", False):
                atomic_write_bytes(AUTH_RESTORED_FLAG, b"restored\n")
        finally:
            terminate_process_tree(self._helper_proc)
            self._helper_proc = None
            self._active_auth_user = ""
            self.signals.session_state.emit(False, "")
            self.signals.crypto_lock.emit(False, "Session ended.")

    def _poll_active_session(self):
        if not self._launch_session_active:
            self._session_timer.stop()
            return
        proc_alive = self._launched_proc is not None and self._launched_proc.poll() is None
        target_alive = (
            is_process_running(self._active_target_exe)
            if self._active_target_exe
            else any(is_process_running(exe) for exe in TARGET_EXES)
        )
        roblox_alive = is_process_running(ROBLOX_EXE)
        if not roblox_alive or (not proc_alive and not target_alive):
            self._launched_proc = None
            threading.Thread(
                target=self._cleanup_base_auth_after_session,
                args=("Roblox or Matcha closed.",),
                daemon=True,
            ).start()

    def _cancel_launch_or_session(self):
        self._cancel_event.set()
        terminate_process_tree(self._launched_proc)
        self._launched_proc = None
        threading.Thread(
            target=self._cleanup_base_auth_after_session,
            args=("Stopping Matcha...",),
            daemon=True,
        ).start()

    def _resolve_account_auth_source(self) -> tuple[str, Path | None]:
        preferred = self.cfg.get("last_account_user", "")
        if preferred:
            p = user_accounts_auth_path(preferred)
            if p.exists():
                return preferred, p
        for candidate in find_stored_account_auth_files():
            u, _, _ = inspect_auth_file(candidate, allow_decrypt=True)
            if u:
                return u, candidate
        return "", None

    def _prepare_auth_for_launch(self, target_exe: str) -> bool:
        BASE_DIR.mkdir(parents=True, exist_ok=True)
        username, src = self._resolve_account_auth_source()
        if src is None or not src.exists():
            return False

        self._active_auth_user = username
        self.signals.crypto_lock.emit(True, "Preparing your sign-in...")
        try:
            shutil.copy2(str(src), str(AUTH_FILE))
            time.sleep(0.5)

            self.signals.status.emit("Unlocking your sign-in...")
            if run_crypto_helper(["decrypt", str(AUTH_FILE)], show_dialog=False) is None:
                AUTH_FILE.unlink(missing_ok=True)
                return False

            time.sleep(0.4)
            user, pw, _ = inspect_auth_file(AUTH_FILE, allow_decrypt=False)
            if not user or not pw:
                AUTH_FILE.unlink(missing_ok=True)
                return False

            if self.cfg.get("encrypt_login", False):
                helper_out = run_crypto_helper(
                    [
                        "watch",
                        str(os.getpid()),
                        target_exe,
                        str(AUTH_FILE),
                        str(user_accounts_auth_path(user)),
                        str(AUTH_RESTORED_FLAG),
                    ],
                    detached=True,
                    show_dialog=False,
                )
                if isinstance(helper_out, subprocess.Popen):
                    self._helper_proc = helper_out
            return True
        finally:
            self.signals.crypto_lock.emit(False, "")

    def _toggle_encrypt_login(self, checked: bool):
        self.cfg["encrypt_login"] = bool(checked)
        save_config(self.cfg)
        if not checked:
            return

        self.signals.crypto_lock.emit(True, "Securing your sign-in...")
        try:
            if not AUTH_FILE.exists():
                return
            user, pw, is_plain = inspect_auth_file(AUTH_FILE, allow_decrypt=False)
            if not user or not pw or not is_plain:
                AUTH_FILE.unlink(missing_ok=True)
                self.signals.require_relogin.emit("Your saved sign-in could not be read. Please sign in again.")
                return

            if ensure_crypto_helper(redownload_if_missing=True, show_dialog=False) is None:
                return

            time.sleep(0.4)
            encrypted_bytes = encrypt_file_to_temp(AUTH_FILE)
            if not encrypted_bytes:
                return

            user_dest = user_accounts_auth_path(user)
            atomic_write_bytes(user_dest, encrypted_bytes)
            AUTH_FILE.unlink(missing_ok=True)

            self.cfg["last_account_user"] = user
            self.cfg["step3_done"] = True
            save_config(self.cfg)
            self._refresh_step_locks()
        finally:
            self.signals.crypto_lock.emit(False, "")

    def _check_version_on_startup(self):
        try:
            remote_ver = fetch_remote_version()
            if remote_ver:
                self._latest_remote_version = remote_ver
                write_cached_version(remote_ver)
        except Exception:
            pass

    def _run_transient_opacity(self, widget: QWidget, start: float, end: float, duration: int = 180, on_done=None):
        eff = QGraphicsOpacityEffect(widget)
        eff.setOpacity(start)
        widget.setGraphicsEffect(eff)

        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(duration)
        anim.setStartValue(start)
        anim.setEndValue(end)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._active_anims.append(anim)

        def finish():
            if anim in self._active_anims:
                self._active_anims.remove(anim)
            if widget.graphicsEffect() is eff:
                widget.setGraphicsEffect(None)
            if on_done:
                on_done()

        anim.finished.connect(finish)
        anim.start()

    def _smooth_resize(self, target_w: int, target_h: int, duration: int = 210):
        if self._resize_anim:
            self._resize_anim.stop()
        resizable = bool(self.cfg.get("allow_window_resize", False))
        if not resizable:
            self.setMinimumSize(0, 0)
            self.setMaximumSize(16777215, 16777215)
        start_size = self.size()
        end_size = start_size.__class__(target_w, target_h)
        if start_size == end_size:
            if not resizable:
                self.setFixedSize(target_w, target_h)
            return
        anim = QPropertyAnimation(self, b"size", self)
        anim.setDuration(duration)
        anim.setStartValue(start_size)
        anim.setEndValue(end_size)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        def _done():
            if not bool(self.cfg.get("allow_window_resize", False)):
                self.setFixedSize(target_w, target_h)

        anim.finished.connect(_done)
        anim.start()
        self._resize_anim = anim

    def _transition_stack(self, stack: QStackedWidget, target_widget: QWidget):
        if stack.currentWidget() is target_widget:
            return
        shot = stack.grab()
        stack.setCurrentWidget(target_widget)
        veil = QLabel(stack)
        veil.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        veil.setPixmap(shot)
        veil.resize(stack.size())
        veil.show()
        veil.raise_()
        drift = QPropertyAnimation(veil, b"pos", veil)
        drift.setDuration(240)
        drift.setEndValue(QPoint(-18, 0))
        drift.setEasingCurve(QEasingCurve.Type.OutCubic)
        drift.start()
        self._run_transient_opacity(veil, 1.0, 0.0, duration=240, on_done=veil.deleteLater)

    def _setup_tray(self):
        icon = load_tray_icon(self.cfg, self.cfg.get("tint", "#8E44AD"))
        self.tray = QSystemTrayIcon(icon, self)
        self.tray.setToolTip("matLauncher")

        menu = QMenu(self)
        act_um = QAction("Launch Usermode", self)
        act_um.triggered.connect(self._launch_usermode)
        menu.addAction(act_um)

        act_k = QAction("Launch Kernel", self)
        act_k.triggered.connect(self._launch_kernel)
        menu.addAction(act_k)

        act_ann = QAction("View Announcements", self)
        act_ann.triggered.connect(self._open_announcements_from_tray)
        menu.addAction(act_ann)

        act_upd = QAction("Check for Updates", self)
        act_upd.triggered.connect(self._check_and_reinstall_updates_async)
        menu.addAction(act_upd)

        auto_menu = menu.addMenu("Set Auto-Launch")
        for label, mode in (("Usermode", "usermode"), ("Kernel", "kernel"), ("Disable", None)):
            a = QAction(label, self)
            a.triggered.connect(lambda _, m=mode: self._set_auto_launch(m))
            auto_menu.addAction(a)

        menu.addSeparator()
        act_exit = QAction("Exit", self)
        act_exit.triggered.connect(self._exit_app)
        menu.addAction(act_exit)

        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.showNormal()
            self.activateWindow()

    def _exit_app(self):
        self._force_exit = True
        self._close_account_popup()
        self._session_timer.stop()
        self._excmgr_poll_timer.stop()
        self.auto_timer.stop()
        terminate_process_tree(self._helper_proc)
        self._helper_proc = None
        terminate_process_tree(self._excmgr_proc)
        self._excmgr_proc = None
        if hasattr(self, "tray") and self.tray is not None:
            self.tray.hide()
        QApplication.quit()

    def closeEvent(self, event):
        if self._crypto_locked:
            event.ignore()
            return
        if not self._force_exit:
            event.ignore()
            self._close_account_popup()
            self.hide()
            self.tray.showMessage(
                "matLauncher", "Minimized to system tray.", QSystemTrayIcon.MessageIcon.Information, 2000
            )
            return
        super().closeEvent(event)

    def _set_auto_launch(self, mode: str | None):
        self.cfg["auto_launch_mode"] = mode
        save_config(self.cfg)
        if mode:
            self.auto_timer.start()
            self.tray.showMessage(
                "Auto-Launch", f"Auto-launch set to {mode.upper()}.", QSystemTrayIcon.MessageIcon.Information, 2500
            )
        else:
            self.auto_timer.stop()
            self.tray.showMessage("Auto-Launch", "Auto-launch disabled.", QSystemTrayIcon.MessageIcon.Information, 2000)
        if hasattr(self, "auto_chk"):
            self.auto_chk.blockSignals(True)
            self.auto_mode_combo.blockSignals(True)
            self.auto_chk.setChecked(mode in ("usermode", "kernel"))
            self.auto_mode_combo.setEnabled(mode in ("usermode", "kernel"))
            if mode:
                self.auto_mode_combo.setCurrentText("Kernel" if mode == "kernel" else "Usermode")
            self.auto_chk.blockSignals(False)
            self.auto_mode_combo.blockSignals(False)

    def _poll_auto_launch(self):
        if self._crypto_locked or self._launch_session_active:
            return
        mode = self.cfg.get("auto_launch_mode")
        if mode not in ("usermode", "kernel"):
            return
        if is_process_running("app.exe") or is_process_running("usermode.exe"):
            return
        if not is_process_running(ROBLOX_EXE):
            return
        if mode == "usermode":
            self._launch_usermode()
        else:
            self._launch_kernel()

    def _apply_theme(self):
        tint = self.cfg.get("tint", "#8E44AD")
        tint_hover = QColor(tint).lighter(116).name(QColor.NameFormat.HexRgb)
        dark = self.cfg.get("theme", "dark") == "dark"
        bg = "#12141C" if dark else "#EEF0F6"
        card = "#1B1E29" if dark else "#FFFFFF"
        fg = "#ECEFF4" if dark else "#1B1E24"
        muted = "#9BA4B4" if dark else "#5C6675"
        border = "#2B3040" if dark else "#D8DCE8"

        field = "#10121A" if dark else "#FFFFFF"
        self.setStyleSheet(f"""
            QWidget {{ color: {fg}; font-family: "Segoe UI Variable", "Segoe UI"; font-size: 13px; }}
            QMainWindow, QDialog, QMessageBox {{ background: {bg}; }}
            QLabel {{ background: transparent; }}
            QLabel.muted {{ color: {muted}; font-size: 12px; }}
            QFrame.card {{ background: {card}; border: 1px solid {border}; border-radius: 16px; }}
            FixArticleCard:hover {{ border-color: {tint}; }}
            QPushButton {{ background: {tint}; color: white; border: none; border-radius: 10px;
                padding: 8px 16px; font-weight: 600; }}
            QPushButton:hover {{ background: {tint_hover}; }}
            QPushButton:disabled {{ background: {border}; color: {muted}; }}
            QPushButton.ghost {{ background: transparent; color: {fg}; border: 1px solid {border}; }}
            QPushButton.ghost:hover {{ background: {border}; }}
            QPushButton.nav {{ background: transparent; color: {muted}; }}
            QPushButton.nav:hover {{ color: {fg}; }}
            QPushButton.nav:checked {{ background: {card}; color: {fg}; }}
            QLineEdit, QComboBox {{ background: {field}; border: 1px solid {border}; border-radius: 10px;
                padding: 7px 11px; }}
            QLineEdit:focus, QComboBox:focus {{ border-color: {tint}; }}
            QMenu, QComboBox QAbstractItemView {{ background: {card}; border: 1px solid {border}; padding: 4px; }}
            QMenu::item {{ padding: 7px 18px; }}
            QMenu::item:selected {{ background: {tint}; color: white; }}
            QScrollArea {{ background: transparent; border: none; }}
            QScrollArea > QWidget > QWidget {{ background: transparent; }}
            QScrollBar:vertical {{ background: transparent; width: 8px; }}
            QScrollBar::handle:vertical {{ background: {border}; border-radius: 4px; min-height: 30px; }}
            QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
            QTabWidget::pane {{ border: none; }}
            QTabBar::tab {{ color: {muted}; padding: 8px 16px; border-bottom: 2px solid transparent; }}
            QTabBar::tab:selected {{ color: {fg}; border-bottom-color: {tint}; }}
        """)
        if self._launch_session_active:
            self.launch_btn.glow.setColor(QColor("#B91C1C"))
            self.launch_btn.setStyleSheet(
                "background: #B91C1C; color: #FFFFFF; border: none; border-radius: 10px; "
                "padding: 8px 16px; font-weight: 700;"
            )
        else:
            self.launch_btn.glow.setColor(QColor(tint))

        logo_pm = load_logo_pixmap(24)
        for lbl in (self.setup_logo, self.main_logo):
            if logo_pm:
                lbl.setPixmap(logo_pm)
                lbl.show()
            else:
                lbl.hide()

        self.acct_btn.setIcon(QIcon(make_avatar_pixmap(28, tint)))
        self.ann_btn.setIcon(QIcon(make_megaphone_pixmap(18, fg)))
        if hasattr(self, "swatch_lbl"):
            self.swatch_lbl.setStyleSheet(f"background: {tint}; border-radius: 7px; border: 1px solid {border};")
        app_icon = load_tray_icon(self.cfg, tint)
        self.setWindowIcon(app_icon)
        if hasattr(self, "tray"):
            self.tray.setIcon(app_icon)

    # setup
    def _build_setup_page(self):
        self.setup_page = QWidget()
        lay = QVBoxLayout(self.setup_page)
        lay.setContentsMargins(14, 12, 14, 12)
        lay.setSpacing(10)

        top = QHBoxLayout()
        self.setup_logo = QLabel()
        title = QLabel("Setup")
        title.setStyleSheet("font-size: 15px; font-weight: 700;")
        skip_btn = SmoothButton("I know what I'm doing, skip!")
        skip_btn.setProperty("class", "ghost")
        skip_btn.clicked.connect(self._skip_setup)
        top.addWidget(self.setup_logo)
        top.addWidget(title)
        top.addStretch()
        top.addWidget(skip_btn)
        lay.addLayout(top)

        self.s1_card = QFrame()
        self.s1_card.setProperty("class", "card")
        s1_l = QVBoxLayout(self.s1_card)
        s1_l.setContentsMargins(14, 11, 14, 11)
        s1_l.setSpacing(5)
        self.s1_title = QLabel("1. Dependencies")
        self.s1_title.setStyleSheet("font-weight: 700;")
        s1_desc = QLabel("Download and install dependencies required in order for loader.exe to run.")
        s1_desc.setProperty("class", "muted")
        s1_row = QHBoxLayout()
        self.s1_btn = SmoothButton("Download")
        self.s1_btn.clicked.connect(self._start_step1)
        self.s1_skip_btn = SmoothButton("Skip")
        self.s1_skip_btn.setProperty("class", "ghost")
        self.s1_skip_btn.clicked.connect(lambda: self._skip_step(1))
        self.s1_status = QLabel("")
        self.s1_status.setProperty("class", "muted")
        self.s1_status.hide()
        s1_row.addWidget(self.s1_btn)
        s1_row.addWidget(self.s1_skip_btn)
        s1_row.addWidget(self.s1_status)
        s1_row.addStretch()
        s1_l.addWidget(self.s1_title)
        s1_l.addWidget(s1_desc)
        s1_l.addLayout(s1_row)
        lay.addWidget(self.s1_card)

        self.s2_card = QFrame()
        self.s2_card.setProperty("class", "card")
        s2_l = QVBoxLayout(self.s2_card)
        s2_l.setContentsMargins(14, 11, 14, 11)
        s2_l.setSpacing(5)
        self.s2_title = QLabel("2. Loader")
        self.s2_title.setStyleSheet("font-weight: 700;")
        s2_desc = QLabel('Download <a href="https://pixeldrain.com/u/qv2aRU5p">Matcha</a> and register inside the Loader.')
        s2_desc.setOpenExternalLinks(True)
        s2_desc.setProperty("class", "muted")
        s2_row = QHBoxLayout()
        self.s2_btn = SmoothButton("Download Loader")
        self.s2_btn.clicked.connect(self._start_step2)
        self.s2_skip_btn = SmoothButton("Skip")
        self.s2_skip_btn.setProperty("class", "ghost")
        self.s2_skip_btn.clicked.connect(lambda: self._skip_step(2))
        s2_row.addWidget(self.s2_btn)
        s2_row.addWidget(self.s2_skip_btn)
        s2_row.addStretch()
        s2_l.addWidget(self.s2_title)
        s2_l.addWidget(s2_desc)
        s2_l.addLayout(s2_row)
        lay.addWidget(self.s2_card)

        self.s3_card = QFrame()
        self.s3_card.setProperty("class", "card")
        s3_l = QVBoxLayout(self.s3_card)
        s3_l.setContentsMargins(14, 11, 14, 11)
        s3_l.setSpacing(6)
        self.s3_title = QLabel("3. Login")
        self.s3_title.setStyleSheet("font-weight: 700;")
        s3_desc = QLabel("Sign in to your Matcha account. Your login is saved on this PC.")
        s3_desc.setProperty("class", "muted")
        inputs = QHBoxLayout()
        u_old, p_old = read_auth(self.cfg.get("last_account_user", ""))
        self.s3_user = QLineEdit(u_old)
        self.s3_user.setPlaceholderText("Username")
        self.s3_pass = QLineEdit(p_old)
        self.s3_pass.setPlaceholderText("Password")
        self.s3_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.s3_btn = SmoothButton("Login")
        self.s3_btn.clicked.connect(self._start_step3)
        self.s3_skip_btn = SmoothButton("Skip")
        self.s3_skip_btn.setProperty("class", "ghost")
        self.s3_skip_btn.clicked.connect(lambda: self._skip_step(3))
        inputs.addWidget(self.s3_user)
        inputs.addWidget(self.s3_pass)
        inputs.addWidget(self.s3_btn)
        inputs.addWidget(self.s3_skip_btn)
        s3_l.addWidget(self.s3_title)
        s3_l.addWidget(s3_desc)
        s3_l.addLayout(inputs)
        lay.addWidget(self.s3_card)

        lay.addStretch()

    def _refresh_step_locks(self):
        auth_ok = has_valid_auth(self.cfg.get("last_account_user", ""))
        step3_skipped = bool(self.cfg.get("step3_skipped"))
        step3_done = auth_ok or step3_skipped
        self.cfg["step3_done"] = step3_done
        save_config(self.cfg)

        with self._state_lock:
            is_busy = self.busy

        s1 = bool(self.cfg.get("step1_done"))
        s2 = bool(self.cfg.get("step2_done"))
        s3 = step3_done

        self.s1_btn.setEnabled(not is_busy and not s1)
        self.s1_skip_btn.setEnabled(not is_busy and not s1)
        self.s2_btn.setEnabled(not is_busy and not s2)
        self.s2_skip_btn.setEnabled(not is_busy and not s2)
        self.s3_user.setEnabled(not is_busy and not auth_ok)
        self.s3_pass.setEnabled(not is_busy and not auth_ok)
        self.s3_btn.setEnabled(not is_busy and not auth_ok)
        self.s3_skip_btn.setEnabled(not is_busy and not s3)

        self.s1_title.setText("1. Dependencies (Done)" if s1 else "1. Dependencies")
        self.s2_title.setText("2. Loader (Done)" if s2 else "2. Loader")
        if auth_ok:
            self.s3_title.setText("3. Login (Credentials Loaded)")
        elif step3_skipped:
            self.s3_title.setText("3. Login (Skipped)")
        else:
            self.s3_title.setText("3. Login")

    def _skip_step(self, step_num: int):
        if step_num == 1:
            self.cfg["step1_done"] = True
            card = self.s1_card
        elif step_num == 2:
            self.cfg["step2_done"] = True
            card = self.s2_card
        elif step_num == 3:
            self.cfg["step3_skipped"] = True
            self.cfg["step3_done"] = True
            card = self.s3_card
        else:
            return
        save_config(self.cfg)
        self._refresh_step_locks()
        self._run_transient_opacity(card, 0.75, 1.0, duration=150)

        if (
            self.cfg.get("step1_done")
            and self.cfg.get("step2_done")
            and (has_valid_auth(self.cfg.get("last_account_user", "")) or self.cfg.get("step3_skipped"))
        ):
            QTimer.singleShot(180, self._skip_setup)

    def _skip_setup(self):
        self.cfg["setup_complete"] = True
        save_config(self.cfg)
        self._transition_stack(self.stack, self.main_page)
        self._smooth_resize(*MAIN_WINDOW_SIZE, duration=220)

    def _start_step1(self):
        with self._state_lock:
            if self.busy:
                return
            self.busy = True
            self.active_task = "step1"
        self._set_verbose(self.s1_status, "Starting...")
        self._refresh_step_locks()

        def run():
            temp_dir = Path(tempfile.gettempdir())
            for fname, url, args in DEP_URLS:
                target = temp_dir / fname
                try:
                    self.signals.status.emit(f"Downloading {fname}...")
                    with requests.get(url, stream=True, timeout=30) as r:
                        r.raise_for_status()
                        with open(target, "wb") as fp:
                            for chunk in r.iter_content(65536):
                                fp.write(chunk)
                    self.signals.status.emit(f"Installing {fname}...")
                    flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
                    subprocess.run([str(target), *args], creationflags=flags, check=False)
                except Exception as e:
                    self.signals.status.emit(f"Error: {e}")
                finally:
                    target.unlink(missing_ok=True)
            self.signals.done.emit(True, "step1")

        threading.Thread(target=run, daemon=True).start()

    def _start_step2(self):
        webbrowser.open(MATCHA_DOWNLOAD_URL)
        self.cfg["step2_done"] = True
        save_config(self.cfg)
        self._refresh_step_locks()

    def _start_step3(self):
        u = self.s3_user.text().strip()
        p = self.s3_pass.text().strip()
        if not u or not p:
            QMessageBox.warning(self, "Login Required", "Enter both username and password.")
            return
        write_auth(u, p, move_to_accounts=True, encrypt=bool(self.cfg.get("encrypt_login", False)))
        self.cfg["last_account_user"] = u
        self.cfg["step3_skipped"] = False
        self.cfg["step3_done"] = True
        self.cfg["setup_complete"] = True
        save_config(self.cfg)
        self._transition_stack(self.stack, self.main_page)
        self._smooth_resize(*MAIN_WINDOW_SIZE, duration=220)

    # main pg
    def _build_main_page(self):
        self.main_page = QWidget()
        root = QVBoxLayout(self.main_page)
        root.setContentsMargins(12, 10, 12, 12)
        root.setSpacing(10)

        topbar = QHBoxLayout()
        self.main_logo = QLabel()
        app_lbl = QLabel("matLauncher")
        app_lbl.setStyleSheet("font-size: 15px; font-weight: 700;")

        self.home_btn = SmoothButton("Home")
        self.home_btn.setProperty("class", "ghost")
        self.home_btn.clicked.connect(lambda: self._switch_main_tab(0))

        self.settings_btn = SmoothButton("Settings")
        self.settings_btn.setProperty("class", "ghost")
        self.settings_btn.clicked.connect(lambda: self._switch_main_tab(1))

        self.fixes_btn = SmoothButton("Fixes")
        self.fixes_btn.setProperty("class", "ghost")
        self.fixes_btn.clicked.connect(lambda: self._switch_main_tab(3))

        self.ann_btn = SmoothButton()
        self.ann_btn.setToolTip("Announcements")
        self.ann_btn.setFixedSize(36, 36)
        self.ann_btn.setProperty("class", "ghost")
        self.ann_btn.clicked.connect(lambda: self._switch_main_tab(2))

        self.acct_btn = SmoothButton()
        self.acct_btn.setToolTip("Account")
        self.acct_btn.setFixedSize(36, 36)
        self.acct_btn.setProperty("class", "ghost")
        self.acct_btn.clicked.connect(self._toggle_account_popup)

        for i, b in enumerate((self.home_btn, self.settings_btn, self.fixes_btn)):
            b.setProperty("class", "nav")
            b.setCheckable(True)
            b.setAutoExclusive(True)
            b.setChecked(i == 0)
        topbar.addWidget(self.main_logo)
        topbar.addWidget(app_lbl)
        topbar.addSpacing(8)
        topbar.addWidget(self.home_btn)
        topbar.addWidget(self.settings_btn)
        topbar.addWidget(self.fixes_btn)
        topbar.addStretch()
        topbar.addWidget(self.ann_btn)
        topbar.addWidget(self.acct_btn)
        root.addLayout(topbar)

        self.views = QStackedWidget()
        root.addWidget(self.views)

        home_w = QWidget()
        h_lay = QVBoxLayout(home_w)
        h_lay.setContentsMargins(0, 0, 0, 0)
        h_card = QFrame()
        h_card.setProperty("class", "card")
        hc_lay = QVBoxLayout(h_card)
        hc_lay.setContentsMargins(16, 16, 16, 12)
        hc_lay.setSpacing(12)

        hc_lay.addStretch()
        hero = QLabel("Ready when you are")
        hero.setStyleSheet("font-size: 24px; font-weight: 700;")
        hint = QLabel("Join a Roblox game, then launch.")
        hint.setProperty("class", "muted")
        hc_lay.addWidget(hero, alignment=Qt.AlignmentFlag.AlignCenter)
        hc_lay.addWidget(hint, alignment=Qt.AlignmentFlag.AlignCenter)
        self.launch_btn = GlowButton("Launch Matcha")
        self.launch_btn.setMinimumSize(280, 54)
        self.launch_btn.setMaximumWidth(420)
        self.launch_btn.clicked.connect(self._on_launch_btn_clicked)
        self.launch_status = QLabel("")
        self.launch_status.setProperty("class", "muted")
        self.launch_status.setWordWrap(True)
        self.launch_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._hide_verbose(self.launch_status)
        hc_lay.addWidget(self.launch_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        hc_lay.addWidget(self.launch_status)
        hc_lay.addStretch()

        self.dl_notice = QWidget()
        row = QHBoxLayout(self.dl_notice)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(12)
        link = QLabel(f'VPN: <a href="{WARP_DOWNLOAD_URL}">Cloudflare WARP</a>')
        link.setOpenExternalLinks(True)
        self.skip_dl_btn = SmoothButton("Skip download")
        self.skip_dl_btn.setProperty("class", "ghost")
        self.skip_dl_btn.clicked.connect(self._on_skip_download_clicked)
        row.addStretch()
        row.addWidget(link)
        row.addWidget(self.skip_dl_btn)
        self.dl_notice.hide()
        hc_lay.addWidget(self.dl_notice)

        h_lay.addWidget(h_card)
        self.views.addWidget(home_w)

        set_w = QWidget()
        s_lay = QVBoxLayout(set_w)
        s_lay.setContentsMargins(0, 0, 0, 0)
        s_card = QFrame()
        s_card.setProperty("class", "card")
        sc_lay = QVBoxLayout(s_card)
        sc_lay.setContentsMargins(16, 16, 16, 16)
        sc_lay.setSpacing(12)

        sc_lay.addWidget(QLabel("Settings"))
        tint_row = QHBoxLayout()
        self.swatch_lbl = QLabel()
        self.swatch_lbl.setFixedSize(28, 28)
        self.tint_input = QLineEdit(self.cfg.get("tint", "#8E44AD"))
        self.tint_input.setPlaceholderText("HEX or rgb(r,g,b)")
        self.tint_input.editingFinished.connect(self._apply_tint_text)
        pick_btn = SmoothButton("Color Picker")
        pick_btn.clicked.connect(self._open_color_picker)
        tint_row.addWidget(self.swatch_lbl)
        tint_row.addWidget(self.tint_input)
        tint_row.addWidget(pick_btn)
        sc_lay.addLayout(tint_row)

        theme_row = QHBoxLayout()
        theme_row.addWidget(QLabel("Theme"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["dark", "light"])
        self.theme_combo.setCurrentText(self.cfg.get("theme", "dark"))
        self.theme_combo.currentTextChanged.connect(self._change_theme)
        theme_row.addWidget(self.theme_combo)
        theme_row.addStretch()
        sc_lay.addLayout(theme_row)

        tray_row = QHBoxLayout()
        tray_row.addWidget(QLabel("Application icon"))
        self.tray_mode_combo = QComboBox()
        self.tray_mode_combo.addItems(["Default", "Profile", "Custom Image"])
        mode_map = {"logo": "Default", "account": "Profile", "custom": "Custom Image"}
        self.tray_mode_combo.setCurrentText(mode_map.get(self.cfg.get("tray_icon_mode", "logo"), "Default"))
        self.tray_mode_combo.currentTextChanged.connect(self._change_tray_icon_mode)
        browse_icon_btn = SmoothButton("Choose Image")
        browse_icon_btn.setProperty("class", "ghost")
        browse_icon_btn.clicked.connect(self._choose_custom_tray_icon)
        tray_row.addWidget(self.tray_mode_combo)
        tray_row.addWidget(browse_icon_btn)
        tray_row.addStretch()
        sc_lay.addLayout(tray_row)

        self.encrypt_login_chk = QCheckBox(
            "Encrypt Login - Do not close matLauncher while Roblox is running and this is enabled."
        )
        self.encrypt_login_chk.setChecked(bool(self.cfg.get("encrypt_login", False)))
        self.encrypt_login_chk.toggled.connect(self._toggle_encrypt_login)
        sc_lay.addWidget(self.encrypt_login_chk)

        auto_row = QHBoxLayout()
        self.auto_chk = QCheckBox("Set Auto-Launch")
        self.auto_chk.setChecked(self.cfg.get("auto_launch_mode") in ("usermode", "kernel"))
        self.auto_mode_combo = QComboBox()
        self.auto_mode_combo.addItems(["Usermode", "Kernel"])
        self.auto_mode_combo.setCurrentText("Kernel" if self.cfg.get("auto_launch_mode") == "kernel" else "Usermode")
        self.auto_mode_combo.setEnabled(self.auto_chk.isChecked())
        self.auto_chk.toggled.connect(self._on_auto_launch_toggled)
        self.auto_mode_combo.currentTextChanged.connect(self._on_auto_launch_mode_changed)
        auto_row.addWidget(self.auto_chk)
        auto_row.addWidget(self.auto_mode_combo)
        auto_row.addStretch()
        sc_lay.addLayout(auto_row)

        self.allow_resize_chk = QCheckBox("Allow window resizing")
        self.allow_resize_chk.setChecked(bool(self.cfg.get("allow_window_resize", False)))
        self.allow_resize_chk.toggled.connect(self._toggle_allow_window_resize)
        sc_lay.addWidget(self.allow_resize_chk)

        excl_row = QHBoxLayout()
        excl_row.addWidget(QLabel("Antivirus exclusion"))
        excl_btn = SmoothButton("Manage Exclusions")
        excl_btn.setProperty("class", "ghost")
        excl_btn.clicked.connect(self._open_exclusion_manager)
        excl_row.addWidget(excl_btn)
        excl_row.addStretch()
        sc_lay.addLayout(excl_row)

        sc_lay.addStretch()

        terminate_btn = SmoothButton("Terminate Roblox")
        terminate_btn.setStyleSheet(
            "QPushButton { background: #5A2830; color: #FFFFFF; border: none; "
            "border-radius: 8px; padding: 7px 10px; font-weight: 600; }"
            "QPushButton:hover { background: #70323C; }"
        )
        terminate_btn.clicked.connect(self._terminate_roblox)
        sc_lay.addWidget(terminate_btn)

        s_lay.addWidget(s_card)
        self.views.addWidget(set_w)

        ann_w = QWidget()
        n_lay = QVBoxLayout(ann_w)
        n_lay.setContentsMargins(0, 0, 0, 0)
        self.ann_tabs = QTabWidget()
        self.upd_area = QScrollArea()
        self.upd_area.setWidgetResizable(True)
        self.annc_area = QScrollArea()
        self.annc_area.setWidgetResizable(True)
        self.ann_tabs.addTab(self.upd_area, "Updates")
        self.ann_tabs.addTab(self.annc_area, "Announcements")
        n_lay.addWidget(self.ann_tabs)
        self.views.addWidget(ann_w)

        fixes_w = QWidget()
        f_lay = QVBoxLayout(fixes_w)
        f_lay.setContentsMargins(0, 0, 0, 0)
        self.fixes_stack = QStackedWidget()
        f_lay.addWidget(self.fixes_stack)

        self.fixes_list_area = QScrollArea()
        self.fixes_list_area.setWidgetResizable(True)
        self.fixes_stack.addWidget(self.fixes_list_area)

        reader_card = QFrame()
        reader_card.setProperty("class", "card")
        r_lay = QVBoxLayout(reader_card)
        r_lay.setContentsMargins(16, 14, 16, 14)
        r_lay.setSpacing(10)

        r_top = QHBoxLayout()
        back_btn = SmoothButton("← Back to Fixes")
        back_btn.setProperty("class", "ghost")
        back_btn.clicked.connect(lambda: self._transition_stack(self.fixes_stack, self.fixes_list_area))
        r_top.addWidget(back_btn)
        r_top.addStretch()
        r_lay.addLayout(r_top)

        self.fix_reader_title = QLabel("")
        self.fix_reader_title.setStyleSheet("font-size: 16px; font-weight: 700;")
        self.fix_reader_summary = QLabel("")
        self.fix_reader_summary.setProperty("class", "muted")
        self.fix_reader_summary.setWordWrap(True)
        r_lay.addWidget(self.fix_reader_title)
        r_lay.addWidget(self.fix_reader_summary)

        self.fix_steps_area = QScrollArea()
        self.fix_steps_area.setWidgetResizable(True)
        r_lay.addWidget(self.fix_steps_area)
        self.fixes_stack.addWidget(reader_card)

        self.views.addWidget(fixes_w)
        self._populate_fixes_list()

    def _on_launch_btn_clicked(self):
        if self._crypto_locked:
            return
        if self._launch_session_active:
            self._cancel_launch_or_session()
            return
        if self.active_task == "launch":
            self._cancel_event.set()
            self.signals.btn_status.emit("Stopping...")
            return
        self._toggle_launch_pip()

    def _populate_fixes_list(self):
        fixes = build_fixes_data(self.cfg.get("subscription", "Standard"))
        self._fixes_by_id = {f["id"]: f for f in fixes}
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(8)
        for fix in fixes:
            lay.addWidget(FixArticleCard(fix, self._open_fix_article))
        lay.addStretch()
        self.fixes_list_area.setWidget(container)

    def _open_fix_article(self, fix: dict):
        self.fix_reader_title.setText(fix["title"])
        self.fix_reader_summary.setText(fix["summary"])
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(8)
        for idx, step_html in enumerate(fix["steps"], start=1):
            step_card = QFrame()
            step_card.setProperty("class", "card")
            sl = QVBoxLayout(step_card)
            sl.setContentsMargins(14, 10, 14, 10)
            sl.setSpacing(4)
            step_hdr = QLabel(f"Step {idx}")
            step_hdr.setStyleSheet("font-weight: 700; font-size: 12px;")
            body = QLabel(step_html)
            body.setWordWrap(True)
            body.setTextFormat(Qt.TextFormat.RichText)
            body.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
            body.linkActivated.connect(self._on_fix_link_activated)
            sl.addWidget(step_hdr)
            sl.addWidget(body)
            lay.addWidget(step_card)
        lay.addStretch()
        self.fix_steps_area.setWidget(container)
        self._transition_stack(self.fixes_stack, self.fixes_stack.widget(1))

    def _on_fix_link_activated(self, href: str):
        if href.startswith("fix://"):
            target = self._fixes_by_id.get(href.removeprefix("fix://"))
            if target:
                self._open_fix_article(target)
            return
        webbrowser.open(href)

    def _set_download_error_notice_visible(self, visible: bool, animate: bool = True):
        was_hidden = self.dl_notice.isHidden()
        self.dl_notice.setVisible(visible)
        if visible:
            self._offline = True
            if animate and was_hidden:
                self._run_transient_opacity(self.dl_notice, 0.0, 1.0, duration=260)

    def _missing_required_app_files(self) -> list[str]:
        missing: list[str] = []
        for fname in REQUIRED_APP_EXES:
            p = APP_DIR / fname
            if not p.exists() or not p.is_file() or p.stat().st_size == 0:
                missing.append(fname)
        return missing

    def _on_skip_download_clicked(self):
        if self._crypto_locked or self.active_task == "launch":
            return
        missing = self._missing_required_app_files()
        if missing:
            text = f"Missing files in assets\\app: {', '.join(missing)}."
            usable = [
                n
                for n, ok in (("Usermode", self._mode_ready("usermode.exe")), ("Kernel", self._mode_ready("app.exe")))
                if ok
            ]
            text += (
                f"\n\nStill available: {', '.join(usable)}."
                if usable
                else "\n\nNeither mode can run. Redownload, or place the files there manually."
            )
            self._set_verbose(self.launch_status, f"Missing: {', '.join(missing)}")
            QMessageBox.warning(self, "Missing Files", text)
            self._toggle_launch_pip()
            return
        self._launch_offline(self._pending_exe_to_run)

    def _mode_ready(self, exe: str) -> bool:
        need = ("usermode.exe",) if exe == "usermode.exe" else ("app.exe", "map.exe")
        return not set(need) & set(self._missing_required_app_files())

    def _launch_offline(self, exe: str):
        self._pending_exe_to_run = exe
        if exe == "app.exe" and read_vulnerable_driver_blocklist_flag() == 1:
            QMessageBox.warning(
                self,
                "Driver Blocklist Enabled",
                "Kernel is unavailable while the Microsoft Vulnerable Driver Blocklist is on.",
            )
            return
        if self._ensure_roblox_running():
            self._launch_from_local_app_dir(exe)

    def _launch_from_local_app_dir(self, exe_to_run: str):
        self._cancel_event.clear()
        self._reset_launch_btn_normal()
        self.active_task = "launch"
        self.launch_btn.setText("Verifying files...")
        self._set_verbose(self.launch_status, "Checking local files...")
        exe = APP_DIR / exe_to_run

        def run():
            try:
                if not self._mode_ready(exe_to_run):
                    names = self._missing_required_app_files()
                    self.signals.status.emit(f"ERROR: Cannot launch; missing in assets\\app: {', '.join(names)}.")
                    self.signals.download_error.emit(True)
                    self.signals.done.emit(False, "launch")
                    return

                self.signals.btn_status.emit("Running security check...")
                self.signals.status.emit("Running security check...")
                if ensure_crypto_helper(redownload_if_missing=True, show_dialog=False) is None:
                    self.signals.status.emit("ERROR: Security check unavailable. Launch stopped.")
                    self.signals.download_error.emit(True)
                    self.signals.done.emit(False, "launch")
                    return

                time.sleep(0.5)
                self.signals.btn_status.emit("Preparing auth...")
                if not self._prepare_auth_for_launch(exe_to_run):
                    self.signals.status.emit("ERROR: No saved sign-in found. Sign in from the account menu.")
                    self.signals.done.emit(False, "launch")
                    return

                if self._cancel_event.is_set():
                    AUTH_FILE.unlink(missing_ok=True)
                    self.signals.status.emit("Launch canceled.")
                    self.signals.done.emit(False, "launch")
                    return

                time.sleep(0.4)
                self.signals.btn_status.emit(f"Starting {exe_to_run}...")
                flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
                self._launched_proc = subprocess.Popen([str(exe)], cwd=str(APP_DIR), creationflags=flags)
                self.signals.session_state.emit(True, exe_to_run)
                self.signals.done.emit(True, "launch")
            except Exception as e:
                self.signals.status.emit(f"ERROR: Launch aborted: {e}")
                self.signals.done.emit(False, "launch")

        threading.Thread(target=run, daemon=True).start()

    def _open_announcements_from_tray(self):
        if self._crypto_locked:
            return
        self.showNormal()
        self.activateWindow()
        self._transition_stack(self.stack, self.main_page)
        self._switch_main_tab(2)

    def _switch_main_tab(self, idx: int):
        if self._crypto_locked:
            return
        self._close_account_popup()
        if self.launch_pip:
            try:
                if self.launch_pip.isVisible():
                    self.launch_pip.close_animated(on_finished=lambda: setattr(self, "launch_pip", None))
            except RuntimeError:
                self.launch_pip = None

        prev_idx = self.views.currentIndex()
        for i, b in ((0, self.home_btn), (1, self.settings_btn), (3, self.fixes_btn)):
            b.setAutoExclusive(False)
            b.setChecked(i == idx)
            b.setAutoExclusive(True)
        self._transition_stack(self.views, self.views.widget(idx))

        if idx == 3:
            self._populate_fixes_list()
            self.fixes_stack.setCurrentIndex(0)

        if idx == 2 and not self._in_announcements:
            self._in_announcements = True
            self._smooth_resize(*ANN_WINDOW_SIZE, duration=220)
            threading.Thread(target=self._load_announcements_async, daemon=True).start()
        elif prev_idx == 2 and idx != 2 and self._in_announcements:
            self._in_announcements = False
            self._smooth_resize(*MAIN_WINDOW_SIZE, duration=200)

    def _toggle_launch_pip(self):
        if self.launch_pip:
            try:
                if self.launch_pip.isVisible():
                    self.launch_pip.close_animated(on_finished=lambda: setattr(self, "launch_pip", None))
                    return
            except RuntimeError:
                self.launch_pip = None
        self.launch_pip = LaunchPipPopup(
            self,
            (lambda: self._launch_offline("usermode.exe")) if self._offline else self._launch_usermode,
            (lambda: self._launch_offline("app.exe")) if self._offline else self._launch_kernel,
            self._check_and_reinstall_updates_async,
            (
                not self._offline or self._mode_ready("usermode.exe"),
                not self._offline or self._mode_ready("app.exe"),
            ),
            self._offline,
        )
        btn_top_left = self.launch_btn.mapToGlobal(QPoint(0, 0))
        self.launch_pip.adjustSize()
        pos = QPoint(
            btn_top_left.x() + (self.launch_btn.width() - self.launch_pip.width()) // 2,
            btn_top_left.y() - self.launch_pip.height() - 8,
        )
        self.launch_pip.show_animated(pos, slide_offset=8)

    def _download_executables(self, subscription: str, remote_ver: str, force_all: bool = False):
        downloads = get_app_downloads(subscription)
        APP_DIR.mkdir(parents=True, exist_ok=True)
        to_download = [
            (fname, url)
            for fname, url in downloads
            if force_all or not (APP_DIR / fname).exists() or (APP_DIR / fname).stat().st_size == 0
        ]
        if not to_download:
            if remote_ver and not self._cancel_event.is_set():
                atomic_write_bytes(APP_VERSION_FILE, remote_ver.encode("utf-8"))
                write_cached_version(remote_ver)
            return

        self.signals.btn_status.emit("Downloading Matcha...")
        for fname, url in to_download:
            if self._cancel_event.is_set():
                raise RuntimeError("Download canceled by user.")
            self.signals.status.emit(f"Downloading {fname} ({subscription})...")
            self.signals.btn_status.emit(f"Downloading {fname}...")
            resp = requests.get(url, stream=True, timeout=60)
            resp.raise_for_status()
            dest = APP_DIR / fname
            tmp = dest.with_name(f".{dest.name}.{os.getpid()}.tmp")
            try:
                with open(tmp, "wb") as fp:
                    for chunk in resp.iter_content(65536):
                        if self._cancel_event.is_set():
                            raise RuntimeError("Download canceled by user.")
                        fp.write(chunk)
                with open(tmp, "rb") as fp:
                    if fp.read(2) != b"MZ":
                        raise requests.exceptions.RequestException("blocked response")
                os.replace(str(tmp), str(dest))
            finally:
                tmp.unlink(missing_ok=True)

        missing_after = self._missing_required_app_files()
        if missing_after:
            raise FileNotFoundError(f"Missing downloaded files: {', '.join(missing_after)}")

        if remote_ver and not self._cancel_event.is_set():
            atomic_write_bytes(APP_VERSION_FILE, remote_ver.encode("utf-8"))
            write_cached_version(remote_ver)

    def _sync_app_files_async(self, exe_to_run: str):
        self._pending_exe_to_run = exe_to_run
        self._cancel_event.clear()
        self._reset_launch_btn_normal()
        self.active_task = "launch"
        self.launch_btn.setText("Checking files...")
        self._set_download_error_notice_visible(False, animate=True)
        self._set_verbose(self.launch_status, "Checking Matcha files & version...")

        subscription = self.cfg.get("subscription", "Standard")
        exe = APP_DIR / exe_to_run

        def run():
            downloaded = False
            try:
                self.signals.btn_status.emit("Checking version...")
                installed_ver = APP_VERSION_FILE.read_text(encoding="utf-8").strip() if APP_VERSION_FILE.exists() else ""
                try:
                    remote_ver = fetch_remote_version()
                    if remote_ver:
                        self._latest_remote_version = remote_ver
                        write_cached_version(remote_ver)
                except Exception:
                    remote_ver = self._latest_remote_version or installed_ver

                missing_files = self._missing_required_app_files()
                version_changed = bool(remote_ver) and (remote_ver != installed_ver)

                if missing_files or version_changed or (remote_ver and not APP_VERSION_FILE.exists()):
                    try:
                        self._download_executables(subscription, remote_ver, force_all=version_changed)
                        downloaded = True
                    except requests.exceptions.RequestException:
                        self.signals.status.emit(ISP_ERROR_MSG)
                        self.signals.download_error.emit(True)
                        self.signals.done.emit(False, "launch")
                        return
                    except Exception as e:
                        self.signals.status.emit(f"ERROR: Download failed: {e}")
                        self.signals.download_error.emit(True)
                        self.signals.done.emit(False, "launch")
                        return

                if self._cancel_event.is_set():
                    AUTH_FILE.unlink(missing_ok=True)
                    self.signals.status.emit("Launch canceled.")
                    self.signals.done.emit(False, "launch")
                    return

                self.signals.btn_status.emit("Verifying files...")
                remaining_missing = self._missing_required_app_files()
                if remaining_missing or not exe.exists() or exe.stat().st_size == 0:
                    names = remaining_missing or [exe_to_run]
                    self.signals.status.emit(f"ERROR: Missing required files: {', '.join(names)}.")
                    self.signals.download_error.emit(True)
                    self.signals.done.emit(False, "launch")
                    return

                if downloaded:
                    time.sleep(0.8)

                self.signals.btn_status.emit("Running security check...")
                self.signals.status.emit("Running security check...")
                if ensure_crypto_helper(redownload_if_missing=True, show_dialog=False) is None:
                    self.signals.status.emit("ERROR: Security check unavailable. Launch stopped.")
                    self.signals.download_error.emit(True)
                    self.signals.done.emit(False, "launch")
                    return

                time.sleep(0.6)
                self.signals.btn_status.emit("Preparing auth...")
                if not self._prepare_auth_for_launch(exe_to_run):
                    self.signals.status.emit("ERROR: No saved sign-in found. Sign in from the account menu.")
                    self.signals.done.emit(False, "launch")
                    return

                if self._cancel_event.is_set():
                    AUTH_FILE.unlink(missing_ok=True)
                    self.signals.status.emit("Launch canceled.")
                    self.signals.done.emit(False, "launch")
                    return

                time.sleep(0.5)
                self.signals.btn_status.emit(f"Starting {exe_to_run}...")
                flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0
                self._launched_proc = subprocess.Popen([str(exe)], cwd=str(APP_DIR), creationflags=flags)
                self.signals.session_state.emit(True, exe_to_run)
                self.signals.done.emit(True, "launch")
            except Exception as e:
                self.signals.status.emit(f"ERROR: Launch aborted: {e}")
                self.signals.done.emit(False, "launch")

        threading.Thread(target=run, daemon=True).start()

    def _check_and_reinstall_updates_async(self):
        self._reset_launch_btn_normal()
        self.active_task = "launch"
        self.launch_btn.setEnabled(False)
        self.launch_btn.setText("Checking updates...")
        self._set_download_error_notice_visible(False, animate=True)
        self._set_verbose(self.launch_status, "Checking for updates...")
        subscription = self.cfg.get("subscription", "Standard")

        def run():
            try:
                remote_ver = fetch_remote_version()
                write_cached_version(remote_ver)
                self._latest_remote_version = remote_ver
                installed_ver = APP_VERSION_FILE.read_text(encoding="utf-8").strip() if APP_VERSION_FILE.exists() else ""

                changed = bool(remote_ver) and remote_ver != installed_ver
                if changed or self._missing_required_app_files():
                    self._download_executables(subscription, remote_ver, force_all=changed)
                    self.signals.update_check.emit(f"Files downloaded (version {remote_ver}).")
                else:
                    self.signals.update_check.emit(
                        f"Already up to date ({remote_ver or installed_ver or 'Unknown'})."
                    )
                self.signals.done.emit(True, "launch")
            except requests.exceptions.RequestException:
                self.signals.status.emit(ISP_ERROR_MSG)
                self.signals.download_error.emit(True)
                self.signals.done.emit(False, "launch")
            except Exception as e:
                self.signals.update_check.emit(f"Update check failed: {e}")
                self.signals.status.emit(f"ERROR: Update check failed: {e}")
                self.signals.download_error.emit(True)
                self.signals.done.emit(False, "launch")

        threading.Thread(target=run, daemon=True).start()

    def _ensure_roblox_running(self) -> bool:
        if is_process_running(ROBLOX_EXE):
            return True
        QMessageBox.critical(
            self,
            "Roblox Required",
            "ERROR: Roblox must be open and in a game.",
        )
        return False

    def _launch_usermode(self):
        self._pending_exe_to_run = "usermode.exe"
        if not self._ensure_roblox_running():
            return
        self._sync_app_files_async("usermode.exe")

    def _launch_kernel(self):
        self._pending_exe_to_run = "app.exe"
        flag = read_vulnerable_driver_blocklist_flag()
        if flag == 1:
            QMessageBox.warning(
                self,
                "Driver Blocklist Enabled",
                "In order to use Kernel, you must disable Microsoft Vulnerable Driver Blocklist.\n\n"
                "No system changes were made. You can use Usermode instead.",
            )
            return
        if not self._ensure_roblox_running():
            return
        self._sync_app_files_async("app.exe")

    def _on_update_check(self, msg: str):
        QMessageBox.information(self, "Check for Updates", msg)

    def _toggle_account_popup(self):
        if self._crypto_locked:
            return
        popup = self._live_account_popup()
        if popup is not None and popup.isVisible():
            self._close_account_popup()
            return
        self.account_popup = AccountPopup(
            self,
            self.cfg,
            self._on_account_popup_closed,
            self._refresh_step_locks,
        )
        pos = self.acct_btn.mapToGlobal(QPoint(-258, self.acct_btn.height() + 6))
        self.account_popup.show_animated(pos, slide_offset=8)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)

    def _open_color_picker(self):
        initial = QColor(self.cfg.get("tint", "#8E44AD"))
        dlg = QColorDialog(initial, self)
        dlg.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, False)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            c = dlg.selectedColor()
            if c.isValid():
                hex_val = c.name(QColor.NameFormat.HexRgb)
                self.cfg["tint"] = hex_val
                self.tint_input.setText(hex_val)
                save_config(self.cfg)
                self._apply_theme()

    def _apply_tint_text(self):
        raw = self.tint_input.text().strip()
        c = QColor(raw)
        if not c.isValid() and raw.lower().startswith("rgb"):
            nums = [int(x) for x in re.findall(r"\d+", raw)[:3]]
            if len(nums) == 3:
                c = QColor(*nums)
        if c.isValid():
            hex_val = c.name(QColor.NameFormat.HexRgb)
            self.cfg["tint"] = hex_val
            self.tint_input.setText(hex_val)
            save_config(self.cfg)
            self._apply_theme()

    def _change_theme(self, mode: str):
        self.cfg["theme"] = mode
        save_config(self.cfg)
        self._apply_theme()

    def _change_tray_icon_mode(self, label: str):
        reverse_map = {"Default": "logo", "Profile": "account", "Custom Image": "custom"}
        mode = reverse_map.get(label, "logo")
        if mode == "custom":
            raw_path = (self.cfg.get("tray_icon_path") or "").strip()
            if not raw_path or not Path(raw_path).exists():
                self._choose_custom_tray_icon()
                return
        self.cfg["tray_icon_mode"] = mode
        save_config(self.cfg)
        if mode == "logo":
            threading.Thread(target=lambda: (ensure_logo_downloaded(), self.signals.logo_ready.emit()), daemon=True).start()
        self._apply_theme()

    def _choose_custom_tray_icon(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Application Icon",
            str(ASSETS_DIR),
            "Images (*.png *.ico *.jpg *.jpeg *.webp)",
        )
        if not file_path:
            return
        p = Path(file_path)
        if p.suffix.lower() not in ALLOWED_IMAGE_EXTS:
            QMessageBox.warning(self, "Invalid Icon", "Select a PNG, ICO, JPG, JPEG, or WEBP image.")
            return
        self.cfg["tray_icon_path"] = str(p)
        self.cfg["tray_icon_mode"] = "custom"
        save_config(self.cfg)
        self.tray_mode_combo.blockSignals(True)
        self.tray_mode_combo.setCurrentText("Custom Image")
        self.tray_mode_combo.blockSignals(False)
        self._apply_theme()

    def _on_auto_launch_toggled(self, checked: bool):
        self.auto_mode_combo.setEnabled(checked)
        if checked:
            mode = "kernel" if self.auto_mode_combo.currentText() == "Kernel" else "usermode"
            self._set_auto_launch(mode)
        else:
            self._set_auto_launch(None)

    def _on_auto_launch_mode_changed(self, text: str):
        if self.auto_chk.isChecked():
            self._set_auto_launch("kernel" if text == "Kernel" else "usermode")

    def _terminate_roblox(self):
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/IM", ROBLOX_EXE, "/F"],
                creationflags=subprocess.CREATE_NO_WINDOW,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        self._set_verbose(self.launch_status, "Roblox terminated.")

    def _open_exclusion_manager(self):
        if os.name != "nt" or self._excmgr_running:
            return

        if has_recorded_exclusion(PROJECT_ROOT):
            QMessageBox.information(
                self,
                "Already Excluded",
                f"There is already an exclusion for:\n{PROJECT_ROOT}",
            )
            return

        script_path = ensure_excmgr_bat()
        if script_path is None:
            self._set_verbose(self.launch_status, "Could not find or download excmgr.bat.")
            return

        EXCMGR_STATUS_FILE.unlink(missing_ok=True)
        EXCMGR_DONE_FLAG.unlink(missing_ok=True)

        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            self._excmgr_proc = subprocess.Popen(
                ["cmd.exe", "/c", str(script_path), str(PROJECT_ROOT)],
                cwd=str(script_path.parent),
                creationflags=subprocess.CREATE_NO_WINDOW,
                startupinfo=startupinfo,
            )
        except Exception as e:
            self._set_verbose(self.launch_status, f"Failed to launch exclusion manager: {e}")
            return

        self._excmgr_running = True
        self._excmgr_deadline = time.monotonic() + 300
        self._excmgr_poll_timer.start()

    def _poll_excmgr_completion(self):
        done = EXCMGR_DONE_FLAG.exists()
        expired = time.monotonic() >= self._excmgr_deadline
        proc_exited = self._excmgr_proc is not None and self._excmgr_proc.poll() is not None

        if not done and not expired and not (proc_exited and EXCMGR_STATUS_FILE.exists()):
            return

        self._excmgr_poll_timer.stop()
        self._excmgr_running = False
        terminate_process_tree(self._excmgr_proc)
        self._excmgr_proc = None
        EXCMGR_DONE_FLAG.unlink(missing_ok=True)

        status = ""
        if EXCMGR_STATUS_FILE.exists():
            try:
                status = EXCMGR_STATUS_FILE.read_text(encoding="utf-8", errors="ignore").strip().lower()
            except Exception:
                status = ""
            EXCMGR_STATUS_FILE.unlink(missing_ok=True)

        excl_path_str = str(PROJECT_ROOT)
        if EXCLUSION_JSON.exists():
            try:
                data = json.loads(EXCLUSION_JSON.read_text(encoding="utf-8", errors="ignore"))
                if isinstance(data, dict):
                    excl_path_str = str(data.get("exclusion_path") or excl_path_str)
                    if not status:
                        status = str(data.get("status") or "").strip().lower()
            except Exception:
                pass

        if status == "added":
            QMessageBox.information(
                self,
                "Exclusion Added",
                f"Antivirus exclusion added for:\n{excl_path_str}",
            )
        elif status == "already_excluded":
            QMessageBox.information(
                self,
                "Already Excluded",
                f"There is already an exclusion for:\n{excl_path_str}",
            )

    def _load_announcements_async(self):
        self.announcements_data = fetch_announcements_data()
        self.signals.announcements_ready.emit()

    @staticmethod
    def _make_reply_arrow_pixmap(size: int = 14, color: str = "#B5BAC1") -> QPixmap:
        """Draws a curved Discord-like reply arrow pointing left/back."""
        s = size * 3
        img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        draw = ImageDraw.Draw(img)
        stroke = max(2, s // 9)

        # Shaft going right then curving down-left
        draw.line([(s * 0.24, s * 0.45), (s * 0.76, s * 0.45)], fill=color, width=stroke)
        draw.arc(
            [s * 0.54, s * 0.45, s * 0.90, s * 0.86],
            start=270,
            end=90,
            fill=color,
            width=stroke,
        )
        draw.line([(s * 0.54, s * 0.86), (s * 0.74, s * 0.86)], fill=color, width=stroke)

        # Arrowhead pointing left
        draw.polygon(
            [
                (s * 0.12, s * 0.45),
                (s * 0.42, s * 0.22),
                (s * 0.42, s * 0.68),
            ],
            fill=color,
        )
        return pil_to_qpixmap(img).scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

    @staticmethod
    def _make_circular_pixmap(pm: QPixmap, size: int) -> QPixmap:
        if pm.isNull():
            return QPixmap()
        scaled = pm.scaled(
            size,
            size,
            Qt.AspectRatioMode.KeepAspectRatioByExpanding,
            Qt.TransformationMode.SmoothTransformation,
        )
        out = QPixmap(size, size)
        out.fill(Qt.GlobalColor.transparent)

        painter = QPainter(out)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = QPainterPath()
        clip.addEllipse(0, 0, float(size), float(size))
        painter.setClipPath(clip)
        x = (size - scaled.width()) // 2
        y = (size - scaled.height()) // 2
        painter.drawPixmap(x, y, scaled)
        painter.end()
        return out

    @staticmethod
    def _load_pixmap_any(path: Path) -> QPixmap:
        """Load an image via Pillow first (it bundles its own WebP decoder), falling
        back to QPixmap for formats Qt reads natively. Packaged Qt builds frequently
        lack the WebP plugin, which makes QPixmap silently return a null image even
        though the file on disk is perfectly valid."""
        try:
            with Image.open(path) as img:
                img.load()
                return pil_to_qpixmap(img)
        except Exception:
            return QPixmap(str(path))

    def _load_profile_pixmap(self, username: str, size: int = 28) -> QPixmap:
        clean = (username or "").strip().lower()
        tint = self.cfg.get("tint", "#8E44AD")
        if clean:
            for folder in (PROFILES_DIR, ANN_DIR):
                for ext in (".webp", ".png", ".jpg", ".jpeg"):
                    candidate = folder / f"{clean}{ext}"
                    if not (candidate.exists() and candidate.is_file()):
                        continue
                    raw = self._load_pixmap_any(candidate)
                    if raw.isNull():
                        continue
                    circ = self._make_circular_pixmap(raw, size)
                    if not circ.isNull():
                        return circ
        return self._make_circular_pixmap(make_avatar_pixmap(size, tint), size)

    def _resolve_reply_target(self, item: dict, all_items: list[dict]) -> tuple[bool, str, str]:
        """
        Returns (is_unknown, target_username, display_text).
        Supports item["reply"] or item["reply_to"] as:
          - dict: {"id": "...", "username": "...", "unknown": bool, "mode": "unknown"|"message"}
          - str: message id, username, or "unknown"
        """
        reply_spec = item.get("reply")
        if reply_spec is None:
            reply_spec = item.get("reply_to")
        if not reply_spec:
            return False, "", ""

        explicit_unknown = False
        target_id = ""
        target_user = ""

        if isinstance(reply_spec, dict):
            mode = str(reply_spec.get("mode") or "").strip().lower()
            explicit_unknown = bool(reply_spec.get("unknown")) or mode in ("unknown", "deleted", "missing")
            target_id = str(reply_spec.get("id") or reply_spec.get("message_id") or "").strip()
            target_user = str(reply_spec.get("username") or reply_spec.get("author") or "").strip()
        elif isinstance(reply_spec, str):
            raw = reply_spec.strip()
            if raw.lower() in ("unknown", "deleted", "missing"):
                explicit_unknown = True
            else:
                target_id = raw
                target_user = raw
        else:
            return True, "Unknown", "Original message could not be loaded"

        if explicit_unknown:
            return True, "Unknown", "Original message could not be loaded"

        # Build lookup maps (current list first, then both lists)
        by_id: dict[str, dict] = {}
        by_user: dict[str, dict] = {}
        combined = list(all_items)
        for key in ("announcements", "updates"):
            for entry in self.announcements_data.get(key, []):
                if isinstance(entry, dict):
                    combined.append(entry)

        for entry in combined:
            eid = str(entry.get("id") or entry.get("message_id") or "").strip()
            euser = str(entry.get("username") or "").strip()
            if eid and eid not in by_id:
                by_id[eid] = entry
            if euser and euser.lower() not in by_user:
                by_user[euser.lower()] = entry

        matched = None
        if target_id and target_id in by_id:
            matched = by_id[target_id]
        elif target_user and target_user.lower() in by_user:
            matched = by_user[target_user.lower()]

        if matched is None:
            return True, target_user or "Unknown", "Original message could not be loaded"

        resolved_user = str(matched.get("username") or target_user or "User").strip()
        raw_preview = re.sub(r"\s+", " ", str(matched.get("content") or "")).strip()
        if len(raw_preview) > 90:
            raw_preview = raw_preview[:87].rstrip() + "…"
        preview = raw_preview or "Attachment"
        return False, resolved_user, preview

    def _populate_announcements_lists(self):
        dark = self.cfg.get("theme", "dark") == "dark"
        spine_color = "#6E7687" if dark else "#9AA3B2"
        muted_color = "#9BA4B4" if dark else "#5C6675"

        for area, key in ((self.upd_area, "updates"), (self.annc_area, "announcements")):
            container = QWidget()
            lay = QVBoxLayout(container)
            lay.setSpacing(8)
            items = [x for x in self.announcements_data.get(key, []) if isinstance(x, dict)]

            if not items and key == "announcements" and self.announcements_data.get("raw_gist"):
                lbl = QLabel(self.announcements_data["raw_gist"])
                lbl.setWordWrap(True)
                lay.addWidget(lbl)

            for item in items:
                card = QFrame()
                card.setProperty("class", "card")
                cl = QVBoxLayout(card)
                cl.setSpacing(6)

                has_reply = ("reply" in item and item["reply"]) or ("reply_to" in item and item["reply_to"])
                author_name = str(item.get("username", "User"))
                timestamp_str = str(item.get("timestamp", ""))

                if has_reply:
                    is_unknown, reply_user, reply_preview = self._resolve_reply_target(item, items)

                    # Top reply row: L-spine + replied-to avatar + arrow (if unknown) + text
                    reply_row = QHBoxLayout()
                    reply_row.setContentsMargins(0, 0, 0, 0)
                    reply_row.setSpacing(6)

                    spine = ReplySpineWidget(color=spine_color)
                    reply_row.addWidget(spine, alignment=Qt.AlignmentFlag.AlignBottom)

                    if is_unknown:
                        reply_avatar = QLabel()
                        reply_avatar.setFixedSize(18, 18)
                        reply_avatar.setPixmap(self._make_circular_pixmap(make_avatar_pixmap(18, "#4B5563"), 18))
                        reply_row.addWidget(reply_avatar)

                        arrow_lbl = QLabel()
                        arrow_lbl.setFixedSize(14, 14)
                        arrow_lbl.setPixmap(self._make_reply_arrow_pixmap(14, color=muted_color))
                        reply_row.addWidget(arrow_lbl)

                        reply_lbl = QLabel("<i>Original message could not be loaded</i>")
                        reply_lbl.setTextFormat(Qt.TextFormat.RichText)
                        reply_lbl.setStyleSheet(f"color: {muted_color}; font-size: 12px;")
                        reply_row.addWidget(reply_lbl, 1)
                    else:
                        reply_avatar = QLabel()
                        reply_avatar.setFixedSize(18, 18)
                        reply_avatar.setPixmap(self._load_profile_pixmap(reply_user, size=18))
                        reply_row.addWidget(reply_avatar)

                        reply_lbl = QLabel(
                            f"<span style='color:{muted_color};font-size:12px;'>"
                            f"Replying to <b>{html.escape(reply_user)}</b>: "
                            f"{html.escape(reply_preview)}</span>"
                        )
                        reply_lbl.setTextFormat(Qt.TextFormat.RichText)
                        reply_lbl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                        reply_row.addWidget(reply_lbl, 1)

                    cl.addLayout(reply_row)

                    # Author row aligned beneath the spine with the message author's profile icon
                    author_row = QHBoxLayout()
                    author_row.setContentsMargins(4, 0, 0, 0)
                    author_row.setSpacing(8)

                    author_avatar = QLabel()
                    author_avatar.setFixedSize(28, 28)
                    author_avatar.setPixmap(self._load_profile_pixmap(author_name, size=28))
                    author_row.addWidget(author_avatar)

                    hdr = QLabel(
                        f"<b>{html.escape(author_name)}</b>  "
                        f"<span style='color:{muted_color}'>{html.escape(timestamp_str)}</span>"
                    )
                    hdr.setTextFormat(Qt.TextFormat.RichText)
                    author_row.addWidget(hdr, 1)
                    cl.addLayout(author_row)
                else:
                    author_row = QHBoxLayout()
                    author_row.setContentsMargins(0, 0, 0, 0)
                    author_row.setSpacing(8)

                    author_avatar = QLabel()
                    author_avatar.setFixedSize(28, 28)
                    author_avatar.setPixmap(self._load_profile_pixmap(author_name, size=28))
                    author_row.addWidget(author_avatar)

                    hdr = QLabel(
                        f"<b>{html.escape(author_name)}</b>  "
                        f"<span style='color:{muted_color}'>{html.escape(timestamp_str)}</span>"
                    )
                    hdr.setTextFormat(Qt.TextFormat.RichText)
                    author_row.addWidget(hdr, 1)
                    cl.addLayout(author_row)

                pings = item.get("pings", [])
                if isinstance(pings, list) and pings:
                    p_row = QHBoxLayout()
                    for p in pings:
                        if not isinstance(p, dict):
                            continue
                        bg = p.get("color", "#5865F2") if p.get("type") == "role" else "#5B9BD5"
                        pl = QLabel(f"@{html.escape(str(p.get('name', 'ping')))}")
                        pl.setStyleSheet(
                            f"background:{html.escape(str(bg), quote=True)}; color:#FFF; "
                            f"border-radius:5px; padding:2px 7px; font-weight:600;"
                        )
                        p_row.addWidget(pl)
                    p_row.addStretch()
                    cl.addLayout(p_row)

                raw_content = str(item.get("content", ""))
                if raw_content:
                    bl = QLabel(_discord_md_to_qt_html(raw_content))
                    bl.setWordWrap(True)
                    bl.setTextFormat(Qt.TextFormat.RichText)
                    bl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                    bl.linkActivated.connect(lambda href: webbrowser.open(href) if _is_safe_http_url(href) else None)
                    cl.addWidget(bl)

                embeds = item.get("embeds")
                if isinstance(embeds, list):
                    for emb in embeds:
                        if not isinstance(emb, dict):
                            continue
                        accent = str(emb.get("color") or self.cfg.get("tint", "#8E44AD"))
                        emb_frame = QFrame()
                        emb_frame.setStyleSheet(
                            f"QFrame {{ background: rgba(18, 20, 28, 0.55); border: 1px solid #2B3040; "
                            f"border-left: 4px solid {html.escape(accent, quote=True)}; border-radius: 10px; }}"
                        )
                        el = QVBoxLayout(emb_frame)
                        el.setContentsMargins(10, 8, 10, 8)
                        el.setSpacing(4)

                        emb_title = str(emb.get("title") or "").strip()
                        emb_url = str(emb.get("url") or "").strip()
                        if emb_title:
                            t_html = (
                                f'<a href="{html.escape(emb_url, quote=True)}">{html.escape(emb_title)}</a>'
                                if _is_safe_http_url(emb_url)
                                else html.escape(emb_title)
                            )
                            tl = QLabel(f"<b>{t_html}</b>")
                            tl.setTextFormat(Qt.TextFormat.RichText)
                            tl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                            tl.linkActivated.connect(
                                lambda href: webbrowser.open(href) if _is_safe_http_url(href) else None
                            )
                            el.addWidget(tl)

                        emb_desc = str(emb.get("description") or "").strip()
                        if emb_desc:
                            dl = QLabel(_discord_md_to_qt_html(emb_desc))
                            dl.setWordWrap(True)
                            dl.setTextFormat(Qt.TextFormat.RichText)
                            dl.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                            dl.linkActivated.connect(
                                lambda href: webbrowser.open(href) if _is_safe_http_url(href) else None
                            )
                            el.addWidget(dl)

                        raw_img = emb.get("image") or emb.get("thumbnail")
                        img_url = (raw_img.get("url", "") if isinstance(raw_img, dict) else str(raw_img or "")).strip()
                        is_video = str(emb.get("media_type") or "").lower() == "video" or (
                            Path(urlparse(emb_url).path).suffix.lower() in VIDEO_EXTS
                        )
                        if img_url:
                            cached_img = _cache_announcement_media(img_url)
                            pm = QPixmap(str(cached_img)) if cached_img else QPixmap()
                            if not pm.isNull():
                                img_lbl = QLabel()
                                img_lbl.setPixmap(
                                    pm.scaledToWidth(360, Qt.TransformationMode.SmoothTransformation)
                                )
                                el.addWidget(img_lbl)
                        if is_video and _is_safe_http_url(emb_url):
                            watch_btn = SmoothButton("Open Video in Browser")
                            watch_btn.setProperty("class", "ghost")
                            watch_btn.clicked.connect(lambda _, u=emb_url: webbrowser.open(u))
                            el.addWidget(watch_btn)

                        cl.addWidget(emb_frame)

                attachments = item.get("attachments")
                if isinstance(attachments, list) and attachments:
                    att_row = QHBoxLayout()
                    att_row.setSpacing(6)
                    for att in attachments:
                        if not isinstance(att, dict):
                            continue
                        att_url = str(att.get("url") or "").strip()
                        if not _is_safe_http_url(att_url):
                            continue
                        fname = str(att.get("filename") or Path(urlparse(att_url).path).name or "attachment")
                        ext = Path(urlparse(att_url).path).suffix.lower()
                        ctype = str(att.get("content_type") or "").lower()
                        if ctype.startswith("image/") or ext in IMAGE_EXTS:
                            cached_img = _cache_announcement_media(att_url)
                            pm = QPixmap(str(cached_img)) if cached_img else QPixmap()
                            if not pm.isNull():
                                p_lbl = QLabel()
                                p_lbl.setPixmap(pm.scaledToWidth(260, Qt.TransformationMode.SmoothTransformation))
                                att_row.addWidget(p_lbl)
                                continue
                        btn = SmoothButton(f"Open {fname}")
                        btn.setProperty("class", "ghost")
                        btn.clicked.connect(lambda _, u=att_url: webbrowser.open(u))
                        att_row.addWidget(btn)
                    att_row.addStretch()
                    cl.addLayout(att_row)

                lay.addWidget(card)
            lay.addStretch()
            area.setWidget(container)

    def _on_worker_status(self, msg: str):
        msg = re.sub(r"[^\s'\"]*auth\.exe[^\s'\"]*", "sign-in file", msg)
        msg = re.sub(r"[^\s'\"]*crypt\.exe[^\s'\"]*", "security component", msg)
        if self.active_task == "step1":
            self._set_verbose(self.s1_status, msg)
        elif self.active_task == "launch":
            self._set_verbose(self.launch_status, msg)

    def _on_worker_done(self, ok: bool, task: str):
        if task == "step1":
            with self._state_lock:
                self.busy = False
                self.active_task = ""
            if ok:
                self.cfg["step1_done"] = True
                save_config(self.cfg)
            self._refresh_step_locks()
        elif task == "launch":
            with self._state_lock:
                self.active_task = ""
            self.launch_btn.setEnabled(True)
            if ok:
                self._offline = False
                self._set_download_error_notice_visible(False)
            if self._launch_session_active:
                return
            if ok:
                self._reset_launch_btn_normal()
                self._set_verbose(self.launch_status, f"Ready ({self.cfg.get('subscription', 'Standard')}).")
            else:
                self._reset_launch_btn_normal()


if __name__ == "__main__":
    app = QApplication([])
    if os.name == "nt" and not is_in_expected_dir():
        QMessageBox.critical(
            None,
            "Invalid Installation Path",
            f"matLauncher must be located in:\n{EXPECTED_INSTALL_DIR}\n\nCurrent location:\n{PROJECT_ROOT}",
        )
        raise SystemExit(1)

    if not verify_main_anti_tamper(None):
        raise SystemExit(1)

    running_exe = has_running_launcher_instance()
    mutex_handle = acquire_single_instance_mutex() if os.name == "nt" else None
    running_exe = None if mutex_handle is False else has_running_launcher_instance()
    if mutex_handle is False or running_exe:
        detail = f" ({running_exe} is already running)." if running_exe else "."
        QMessageBox.critical(
            None,
            "Already Running",
            f"An instance of matLauncher is already running{detail}",
        )
        raise SystemExit(1)

    win = MatLauncherWindow()
    win.show()
    try:
        app.exec()
    finally:
        if hasattr(win, "tray") and win.tray is not None:
            win.tray.hide()
        if os.name == "nt" and mutex_handle:
            ctypes.windll.kernel32.CloseHandle(mutex_handle)
