#!/usr/bin/env python3
"""
MiUnlock Multiplataforma (Windows / Linux) — Arquivo único com autoverificação e
autoinstalação de dependências Python e bibliotecas de sistema (xcb / QtWebEngine) no Linux.
"""

import binascii
import ctypes
import hashlib
import hmac
import json
import os
import random
import shlex
import shutil
import stat
import string
import subprocess
import sys
import tempfile
import time
import traceback
import urllib.parse
import urllib.request
import uuid
import zipfile
from base64 import b64decode, b64encode
from dataclasses import dataclass
from pathlib import Path

IS_WINDOWS = sys.platform.startswith("win")
IS_FROZEN = getattr(sys, "frozen", False)


# ==============================================================================
# 0. AUTO-VERIFICAÇÃO E INSTALAÇÃO DE DEPENDÊNCIAS (PYTHON + LINUX XCB/WEBENGINE)
# ==============================================================================

_LIB_TO_PKG = {
    "libxcb-cursor.so.0": {
        "apt": "libxcb-cursor0",
        "dnf": "xcb-util-cursor",
        "pacman": "xcb-util-cursor",
        "zypper": "libxcb-cursor0",
    },
    "libxcb-icccm.so.4": {
        "apt": "libxcb-icccm4",
        "dnf": "xcb-util-wm",
        "pacman": "xcb-util-wm",
        "zypper": "libxcb-icccm4",
    },
    "libxcb-image.so.0": {
        "apt": "libxcb-image0",
        "dnf": "xcb-util-image",
        "pacman": "xcb-util-image",
        "zypper": "libxcb-image0",
    },
    "libxcb-keysyms.so.1": {
        "apt": "libxcb-keysyms1",
        "dnf": "xcb-util-keysyms",
        "pacman": "xcb-util-keysyms",
        "zypper": "libxcb-keysyms1",
    },
    "libxcb-render-util.so.0": {
        "apt": "libxcb-render-util0",
        "dnf": "xcb-util-renderutil",
        "pacman": "xcb-util-renderutil",
        "zypper": "libxcb-render-util0",
    },
    "libxkbcommon.so.0": {
        "apt": "libxkbcommon0",
        "dnf": "libxkbcommon",
        "pacman": "libxkbcommon",
        "zypper": "libxkbcommon0",
    },
    "libxkbcommon-x11.so.0": {
        "apt": "libxkbcommon-x11-0",
        "dnf": "libxkbcommon-x11",
        "pacman": "libxkbcommon-x11",
        "zypper": "libxkbcommon-x11-0",
    },
    "libnss3.so": {"apt": "libnss3", "dnf": "nss", "pacman": "nss", "zypper": "mozilla-nss"},
    "libnssutil3.so": {"apt": "libnss3", "dnf": "nss", "pacman": "nss", "zypper": "mozilla-nss"},
    "libsmime3.so": {"apt": "libnss3", "dnf": "nss", "pacman": "nss", "zypper": "mozilla-nss"},
    "libnspr4.so": {"apt": "libnspr4", "dnf": "nspr", "pacman": "nspr", "zypper": "mozilla-nspr"},
    "libplc4.so": {"apt": "libnspr4", "dnf": "nspr", "pacman": "nspr", "zypper": "mozilla-nspr"},
    "libplds4.so": {"apt": "libnspr4", "dnf": "nspr", "pacman": "nspr", "zypper": "mozilla-nspr"},
    "libasound.so.2": {
        "apt": "__ALSA__",
        "dnf": "alsa-lib",
        "pacman": "alsa-lib",
        "zypper": "alsa",
    },
    "libxcomposite.so.1": {
        "apt": "libxcomposite1",
        "dnf": "libXcomposite",
        "pacman": "libxcomposite",
        "zypper": "libXcomposite1",
    },
    "libxdamage.so.1": {
        "apt": "libxdamage1",
        "dnf": "libXdamage",
        "pacman": "libxdamage",
        "zypper": "libXdamage1",
    },
    "libxrandr.so.2": {
        "apt": "libxrandr2",
        "dnf": "libXrandr",
        "pacman": "libxrandr",
        "zypper": "libXrandr2",
    },
    "libxtst.so.6": {
        "apt": "libxtst6",
        "dnf": "libXtst",
        "pacman": "libxtst",
        "zypper": "libXtst6",
    },
    "libgbm.so.1": {"apt": "libgbm1", "dnf": "mesa-libgbm", "pacman": "mesa", "zypper": "libgbm1"},
    "libdrm.so.2": {"apt": "libdrm2", "dnf": "libdrm", "pacman": "libdrm", "zypper": "libdrm2"},
    "libcups.so.2": {
        "apt": "libcups2",
        "dnf": "cups-libs",
        "pacman": "libcups",
        "zypper": "libcups2",
    },
    "libatk-1.0.so.0": {
        "apt": "libatk1.0-0",
        "dnf": "atk",
        "pacman": "at-spi2-core",
        "zypper": "libatk-1_0-0",
    },
    "libatk-bridge-2.0.so.0": {
        "apt": "libatk-bridge2.0-0",
        "dnf": "at-spi2-atk",
        "pacman": "at-spi2-core",
        "zypper": "libatk-bridge-2_0-0",
    },
}


def _reexec_self():
    os.execv(sys.executable, [sys.executable] + sys.argv)


def _ensure_python_deps():
    if IS_FROZEN:
        return
    missing_pkgs = []
    for mod, pkg in (
        ("requests", "requests"),
        ("Cryptodome", "pycryptodomex"),
        ("PySide6", "PySide6"),
    ):
        try:
            __import__(mod)
        except ImportError:
            missing_pkgs.append(pkg)

    if not missing_pkgs:
        return

    if os.environ.get("MIUNLOCK_PIP_TRIED") == "1":
        print(f"Não foi possível importar: {', '.join(missing_pkgs)}")
        input("\nPressione ENTER para fechar...")
        sys.exit(1)

    print(f"[Setup] Instalando dependências Python ausentes: {', '.join(missing_pkgs)}...")
    os.environ["MIUNLOCK_PIP_TRIED"] = "1"
    proc = subprocess.run([sys.executable, "-m", "pip", "install", *missing_pkgs])
    if proc.returncode == 0:
        _reexec_self()

    print("\nFalha ao instalar automaticamente via pip.")
    if not IS_WINDOWS:
        print("Se estiver no Ubuntu/Debian atual, crie um venv antes:")
        print("  python3 -m venv .venv && source .venv/bin/activate")
        print(f"  pip install {' '.join(missing_pkgs)}")
    else:
        print(f"Execute manualmente: py -m pip install {' '.join(missing_pkgs)}")
    input("\nPressione ENTER para fechar...")
    sys.exit(1)


def _detect_linux_pkg_manager() -> str | None:
    for pm in ("apt-get", "dnf", "pacman", "zypper"):
        if shutil.which(pm):
            return "apt" if pm == "apt-get" else pm
    return None


def _resolve_alsa_apt() -> str:
    res = subprocess.run(["apt-cache", "show", "libasound2t64"], capture_output=True)
    return "libasound2t64" if res.returncode == 0 else "libasound2"


def _find_missing_linux_qt_libs() -> set[str]:
    missing: set[str] = set()

    # 1. Testa diretamente libxcb-cursor.so.0 (carregada em runtime pelo plugin xcb do Qt6)
    try:
        ctypes.CDLL("libxcb-cursor.so.0")
    except OSError:
        missing.add("libxcb-cursor.so.0")

    # 2. Verifica bibliotecas ausentes no plugin xcb e no QtWebEngine via ldd
    ldd_bin = shutil.which("ldd")
    if ldd_bin and not IS_FROZEN:
        try:
            import PySide6

            pyside_dir = Path(PySide6.__file__).resolve().parent
            qt_lib = str(pyside_dir / "Qt" / "lib")
            env = os.environ.copy()
            env["LD_LIBRARY_PATH"] = f"{qt_lib}:{env.get('LD_LIBRARY_PATH', '')}"

            targets = [
                pyside_dir / "Qt" / "plugins" / "platforms" / "libqxcb.so",
                pyside_dir / "Qt" / "lib" / "libQt6WebEngineCore.so.6",
            ]
            for target in targets:
                if not target.exists():
                    continue
                res = subprocess.run([ldd_bin, str(target)], capture_output=True, text=True, env=env)
                for line in res.stdout.splitlines():
                    if "=> not found" in line:
                        lib_name = line.strip().split("=>")[0].strip()
                        missing.add(lib_name)
        except Exception:
            pass

    return missing


def _ensure_linux_qt_deps():
    if IS_WINDOWS or IS_FROZEN or os.environ.get("MIUNLOCK_SYSDEPS_TRIED") == "1":
        return

    missing_libs = _find_missing_linux_qt_libs()
    if not missing_libs:
        return

    pm = _detect_linux_pkg_manager()
    if not pm:
        print(f"[Aviso] Bibliotecas de sistema ausentes: {', '.join(sorted(missing_libs))}")
        return

    pkgs: list[str] = []
    for lib in sorted(missing_libs):
        pkg = _LIB_TO_PKG.get(lib, {}).get(pm)
        if pkg == "__ALSA__":
            pkg = _resolve_alsa_apt()
        if pkg and pkg not in pkgs:
            pkgs.append(pkg)

    if not pkgs:
        return

    if pm == "apt":
        install_cmd = (
            "DEBIAN_FRONTEND=noninteractive apt-get update && "
            f"DEBIAN_FRONTEND=noninteractive apt-get install -y {' '.join(shlex.quote(p) for p in pkgs)}"
        )
    elif pm == "dnf":
        install_cmd = f"dnf install -y {' '.join(shlex.quote(p) for p in pkgs)}"
    elif pm == "pacman":
        install_cmd = f"pacman -Sy --noconfirm {' '.join(shlex.quote(p) for p in pkgs)}"
    else:  # zypper
        install_cmd = f"zypper --non-interactive install {' '.join(shlex.quote(p) for p in pkgs)}"

    print(f"[Setup Linux] Bibliotecas ausentes detectadas: {', '.join(sorted(missing_libs))}")
    print(f"[Setup Linux] Instalando pacotes necessários: {' '.join(pkgs)}")

    os.environ["MIUNLOCK_SYSDEPS_TRIED"] = "1"

    if os.geteuid() == 0:
        runner = ["sh", "-c", install_cmd]
    elif sys.stdin.isatty() and shutil.which("sudo"):
        runner = ["sudo", "sh", "-c", install_cmd]
    elif shutil.which("pkexec"):
        runner = ["pkexec", "sh", "-c", install_cmd]
    else:
        print(f"Execute manualmente com privilégios de root:\n  sudo sh -c {shlex.quote(install_cmd)}")
        return

    proc = subprocess.run(runner)
    if proc.returncode == 0:
        print("[Setup Linux] Dependências instaladas! Reiniciando o aplicativo...")
        _reexec_self()
    else:
        print("[Aviso] Instalação cancelada ou falhou; tentando abrir mesmo assim...")


_ensure_python_deps()
_ensure_linux_qt_deps()

import requests
from Cryptodome.Cipher import AES
from Cryptodome.Util.Padding import pad, unpad
from PySide6.QtCore import Qt, QThread, QUrl, Signal
from PySide6.QtGui import QFont, QPixmap, QTextCursor
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

try:
    from PySide6.QtNetwork import QNetworkCookie
    from PySide6.QtWebEngineCore import QWebEngineProfile
    from PySide6.QtWebEngineWidgets import QWebEngineView

    HAS_WEBENGINE = True
except ImportError:
    HAS_WEBENGINE = False


# ==============================================================================
# 1. CONSTANTES E CRIPTOGRAFIA (Protocolo miui_unlocktool_client)
# ==============================================================================

AES_IV = b"0102030405060708"
HMAC_KEY = b"2tBeoEyJTunmWUGq7bQH2Abn0k2NhhurOaqBfyxCuLVgn4AVj7swcawe53uDUno"
USER_AGENT = "XiaomiPCSuite"
SDK_USER_AGENT = "APP/com.xiaomi.mihome APPV/6.0.103 iosPassportSDK/3.9.0 iOS/14.4 miHSTS"

SESSION_FILE = Path.home() / ".config" / "miunlock-linux" / "session.json"
LOCAL_TOOLS_DIR = Path.home() / ".local" / "share" / "miunlock-linux" / "platform-tools"

FASTBOOT_EXE = "fastboot.exe" if IS_WINDOWS else "fastboot"
PLATFORM_TOOLS_URL = (
    "https://dl.google.com/android/repository/platform-tools-latest-windows.zip"
    if IS_WINDOWS
    else "https://dl.google.com/android/repository/platform-tools-latest-linux.zip"
)

WEB_LOGIN_URL = (
    "https://account.xiaomi.com/pass/serviceLogin"
    "?sid=unlockApi&checkSafeAddress=true&passive=false&hidden=false"
)

REGIONS = {
    "Global (Brasil / Américas / Ásia)": "unlock.update.intl.miui.com",
    "Europa (EEA)": "eu-unlock.update.intl.miui.com",
    "Índia": "in-unlock.update.intl.miui.com",
    "Rússia": "ru-unlock.update.intl.miui.com",
    "China": "unlock.update.miui.com",
}


def aes_encrypt_b64(raw_bytes: bytes, ssecurity_b64: str) -> bytes:
    key = b64decode(ssecurity_b64)
    cipher = AES.new(key, AES.MODE_CBC, AES_IV)
    encrypted = cipher.encrypt(pad(raw_bytes, AES.block_size))
    return b64encode(encrypted)


def aes_decrypt_json(ciphertext_b64: str, ssecurity_b64: str) -> dict:
    key = b64decode(ssecurity_b64)
    cipher = AES.new(key, AES.MODE_CBC, AES_IV)
    decrypted = unpad(cipher.decrypt(b64decode(ciphertext_b64)), AES.block_size)
    decoded_json = b64decode(decrypted).decode("utf-8")
    return json.loads(decoded_json)


def build_signed_payload(path: str, raw_params: dict, ssecurity_b64: str) -> dict[bytes, bytes]:
    params: dict[bytes, bytes] = {}
    for k, v in raw_params.items():
        kb = k.encode("utf-8")
        if isinstance(v, str):
            params[kb] = v.encode("utf-8")
        else:
            params[kb] = b64encode(json.dumps(v, separators=(",", ":")).encode("utf-8"))

    def join_params(sep: bytes) -> bytes:
        return b"POST" + sep + path.encode("utf-8") + sep + b"&".join(
            k + b"=" + v for k, v in params.items()
        )

    params[b"sign"] = binascii.hexlify(
        hmac.new(HMAC_KEY, join_params(b"\n"), hashlib.sha1).digest()
    )

    for k, v in list(params.items()):
        params[k] = aes_encrypt_b64(v, ssecurity_b64)

    sig_input = join_params(b"&") + b"&" + ssecurity_b64.encode("utf-8")
    params[b"signature"] = b64encode(hashlib.sha1(sig_input).digest())
    return params


# ==============================================================================
# 2. FASTBOOT E DRIVERS USB
# ==============================================================================

class FastbootError(Exception):
    pass


def configure_usb_permissions() -> str:
    if IS_WINDOWS:
        return (
            "No Windows não se usa udev.\n"
            "Se o aparelho em Fastboot não for reconhecido:\n"
            "1. Conecte o celular em modo Fastboot.\n"
            "2. Abra o Gerenciador de Dispositivos e verifique se aparece 'Android' com aviso amarelo.\n"
            "3. Instale o Google USB Driver / Xiaomi Bootloader Driver (via Windows Update > Atualizações Opcionais)."
        )

    rules_text = (
        'SUBSYSTEM=="usb", ATTR{idVendor}=="2717", MODE="0666", TAG+="uaccess"\n'
        'SUBSYSTEM=="usb", ATTR{idVendor}=="18d1", MODE="0666", TAG+="uaccess"\n'
    )
    pkexec_bin = shutil.which("pkexec")
    if not pkexec_bin:
        raise FastbootError(
            "pkexec não encontrado. Execute manualmente no terminal:\n"
            'echo \'SUBSYSTEM=="usb", ATTR{idVendor}=="2717", MODE="0666", TAG+="uaccess"\' '
            "| sudo tee /etc/udev/rules.d/51-android.rules && "
            "sudo udevadm control --reload-rules && sudo udevadm trigger"
        )

    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".rules") as tmp:
        tmp.write(rules_text)
        tmp_path = Path(tmp.name)

    try:
        cmd_str = (
            f"cp {shlex.quote(str(tmp_path))} /etc/udev/rules.d/51-android.rules && "
            "chmod 644 /etc/udev/rules.d/51-android.rules && "
            "udevadm control --reload-rules && udevadm trigger"
        )
        proc = subprocess.run([pkexec_bin, "sh", "-c", cmd_str], capture_output=True, text=True)
        if proc.returncode != 0:
            raise FastbootError(
                f"Não foi possível instalar regras udev:\n{proc.stderr.strip() or proc.stdout.strip()}"
            )
        return "Regras USB (udev) instaladas em /etc/udev/rules.d/51-android.rules. Reconecte o cabo USB."
    finally:
        tmp_path.unlink(missing_ok=True)


def find_fastboot() -> str | None:
    local_bin = LOCAL_TOOLS_DIR / FASTBOOT_EXE
    if local_bin.is_file() and (IS_WINDOWS or os.access(local_bin, os.X_OK)):
        return str(local_bin)
    return shutil.which("fastboot")


def download_platform_tools(progress_cb=None) -> str:
    LOCAL_TOOLS_DIR.parent.mkdir(parents=True, exist_ok=True)
    zip_path = LOCAL_TOOLS_DIR.parent / "platform-tools-latest.zip"

    def reporthook(block_num, block_size, total_size):
        if progress_cb and total_size > 0:
            pct = min(100, int(block_num * block_size * 100 / total_size))
            progress_cb(pct)

    urllib.request.urlretrieve(PLATFORM_TOOLS_URL, str(zip_path), reporthook)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(str(LOCAL_TOOLS_DIR.parent))

    zip_path.unlink(missing_ok=True)
    fb_path = LOCAL_TOOLS_DIR / FASTBOOT_EXE
    if not fb_path.exists():
        raise FastbootError(f"Binário {FASTBOOT_EXE} não encontrado após extrair platform-tools.")

    if not IS_WINDOWS:
        fb_path.chmod(fb_path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return str(fb_path)


def run_fastboot(args: list[str], fastboot_bin: str, timeout: int = 30) -> str:
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if IS_WINDOWS else 0
    try:
        proc = subprocess.run(
            [fastboot_bin] + args,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=flags,
        )
    except subprocess.TimeoutExpired as exc:
        raise FastbootError(
            f"Tempo esgotado em 'fastboot {' '.join(args)}'. Verifique o cabo USB e os drivers."
        ) from exc

    output = (proc.stdout + "\n" + proc.stderr).strip()
    if proc.returncode != 0:
        raise FastbootError(f"Falha no comando fastboot {' '.join(args)}:\n{output}")
    return output


def get_device_info(fastboot_bin: str) -> dict[str, str]:
    out = run_fastboot(["devices"], fastboot_bin, timeout=10)
    devices = [
        line.strip().split()[0]
        for line in out.splitlines()
        if line.strip() and "fastboot" in line
    ]
    if not devices:
        raise FastbootError(
            "Nenhum dispositivo detectado em modo Fastboot.\n"
            "Coloque o aparelho em Fastboot (Volume - + Power), conecte via USB e verifique drivers/permissões."
        )

    serial = devices[0]
    prod_out = run_fastboot(["getvar", "product"], fastboot_bin)
    product = ""
    for line in prod_out.splitlines():
        if "product:" in line:
            product = line.split("product:", 1)[1].strip()
            break

    unlocked = "desconhecido"
    try:
        unl_out = run_fastboot(["getvar", "unlocked"], fastboot_bin)
        for line in unl_out.splitlines():
            if "unlocked:" in line:
                unlocked = line.split("unlocked:", 1)[1].strip()
                break
    except FastbootError:
        pass

    token = ""
    for cmd in (["getvar", "token"], ["oem", "get_token"]):
        try:
            tok_out = run_fastboot(cmd, fastboot_bin)
        except FastbootError:
            continue
        parts = [
            line.split("token:", 1)[1].strip()
            for line in tok_out.splitlines()
            if "token:" in line
        ]
        if parts:
            token = "".join(parts)
            break

    if not product or not token:
        raise FastbootError(
            "Não foi possível ler 'product' ou 'token' do aparelho.\n"
            f"product={product!r}, token={token!r}"
        )

    return {
        "serial": serial,
        "product": product,
        "unlocked": unlocked,
        "token": token,
    }


def apply_unlock_signature(encrypt_data_hex: str, fastboot_bin: str) -> str:
    raw_bytes = bytes.fromhex(encrypt_data_hex)
    with tempfile.NamedTemporaryFile(delete=False, suffix=".bin") as tmp:
        tmp.write(raw_bytes)
        tmp_path = Path(tmp.name)

    try:
        stage_out = run_fastboot(["stage", str(tmp_path)], fastboot_bin, timeout=30)
        unlock_out = run_fastboot(["oem", "unlock"], fastboot_bin, timeout=45)
        return f"{stage_out}\n{unlock_out}".strip()
    finally:
        tmp_path.unlink(missing_ok=True)


# ==============================================================================
# 3. AUTENTICAÇÃO CONTA XIAOMI
# ==============================================================================

class AuthError(Exception):
    def __init__(self, message: str, requires_web_2fa: bool = False):
        super().__init__(message)
        self.requires_web_2fa = requires_web_2fa


@dataclass
class UnlockSession:
    user_id: str
    pass_token: str
    ssecurity: str
    cookies: dict[str, str]
    device_id: str


def _parse_xiaomi_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("&&&START&&&"):
        cleaned = cleaned[len("&&&START&&&"):]
    return json.loads(cleaned)


def _extract_extension_pragma(resp: requests.Response) -> dict:
    for r in [resp] + list(resp.history):
        raw = r.headers.get("extension-pragma") or r.headers.get("Extension-Pragma")
        if raw:
            try:
                return json.loads(raw)
            except Exception:
                pass
    return {}


def _new_session(device_id: str | None = None) -> tuple[requests.Session, str]:
    sess = requests.Session()
    sess.headers.update({"User-Agent": USER_AGENT})
    dev_id = device_id or f"wb_{uuid.uuid4()}"
    sess.cookies.set("deviceId", dev_id, domain=".xiaomi.com")
    return sess, dev_id


def complete_service_handshake(
    sess: requests.Session,
    user_id: str,
    pass_token: str,
    device_id: str,
) -> UnlockSession:
    base_cookies = {
        "userId": str(user_id),
        "passToken": pass_token,
        "deviceId": device_id,
    }
    params = {
        "sid": "unlockApi",
        "checkSafeAddress": "true",
        "passive": "true",
        "hidden": "false",
        "_json": "true",
    }

    attempts = [
        ({"User-Agent": USER_AGENT}, base_cookies),
        ({"User-Agent": SDK_USER_AGENT}, {**base_cookies, "sdkVersion": "3.9"}),
    ]

    data: dict = {}
    ssecurity: str | None = None
    nonce = None
    location: str | None = None
    last_headers: dict = {}

    for hdrs, ck in attempts:
        sess.cookies.clear()
        for k, v in ck.items():
            sess.cookies.set(k, v, domain=".xiaomi.com")

        resp = sess.get(
            "https://account.xiaomi.com/pass/serviceLogin",
            params=params,
            headers=hdrs,
            timeout=20,
        )
        data = _parse_xiaomi_json(resp.text)
        pragma = _extract_extension_pragma(resp)
        last_headers = dict(resp.headers)

        if data.get("code") != 0 or not data.get("location"):
            if data.get("notificationUrl"):
                raise AuthError(
                    "A Xiaomi solicitou verificação adicional (2FA/Captcha).",
                    requires_web_2fa=True,
                )
            raise AuthError(f"Falha ao obter sessão unlockApi: {data}")

        ssecurity = data.get("ssecurity") or pragma.get("ssecurity")
        nonce = data.get("nonce") or pragma.get("nonce")
        location = data["location"]
        if ssecurity:
            break

    if not ssecurity or not location:
        raise AuthError(
            "ssecurity não retornado pela Xiaomi mesmo em modo cliente.\n"
            f"Dados: {data}\nHeaders: {last_headers}"
        )

    uid = str(data.get("userId") or user_id)

    if nonce is not None:
        raw_sig = f"nonce={nonce}".encode("utf-8") + b"&" + ssecurity.encode("utf-8")
        client_sign = urllib.parse.quote_plus(b64encode(hashlib.sha1(raw_sig).digest()))
        sts_url = f"{location}&clientSign={client_sign}"
    else:
        sts_url = location

    sts_resp = sess.get(sts_url, headers={"User-Agent": USER_AGENT}, timeout=20)
    if sts_resp.status_code != 200:
        raise AuthError(f"Erro no handshake STS (HTTP {sts_resp.status_code}).")

    cookies = {c.name: c.value for c in sess.cookies}
    if "serviceToken" not in cookies:
        raise AuthError(
            f"Handshake STS respondeu HTTP {sts_resp.status_code}, mas sem cookie serviceToken."
        )

    return UnlockSession(
        user_id=uid,
        pass_token=data.get("passToken", pass_token),
        ssecurity=ssecurity,
        cookies=cookies,
        device_id=device_id,
    )


def complete_web_login(
    user_id: str,
    pass_token: str,
    device_id: str | None,
) -> UnlockSession:
    sess, dev_id = _new_session(device_id)
    return complete_service_handshake(
        sess=sess,
        user_id=user_id,
        pass_token=pass_token,
        device_id=dev_id,
    )


def request_qr_login() -> dict:
    sess, dev_id = _new_session()
    init_resp = sess.get(
        "https://account.xiaomi.com/pass/serviceLogin",
        params={"sid": "unlockApi", "checkSafeAddress": "true", "_json": "true"},
        timeout=20,
    )
    init_data = _parse_xiaomi_json(init_resp.text)
    qs = init_data.get("qs", "%3Fsid%3DunlockApi%26_json%3Dtrue")
    callback = init_data.get("callback", "https://unlock.update.intl.miui.com/sts")

    qr_resp = sess.get(
        "https://account.xiaomi.com/longPolling/loginUrl",
        params={
            "_qrsize": "260",
            "qs": qs,
            "callback": callback,
            "_hasLogo": "false",
            "sid": "unlockApi",
            "serviceParam": "",
            "_locale": "en_US",
            "_dc": str(int(time.time() * 1000)),
        },
        timeout=20,
    )
    qr_data = _parse_xiaomi_json(qr_resp.text)
    if qr_data.get("code") != 0 or "qr" not in qr_data or "lp" not in qr_data:
        raise AuthError(f"Não foi possível gerar o QR Code: {qr_data}")

    img_resp = sess.get(qr_data["qr"], timeout=20)
    img_resp.raise_for_status()

    return {
        "session": sess,
        "device_id": dev_id,
        "qr_bytes": img_resp.content,
        "lp_url": qr_data["lp"],
        "timeout": int(qr_data.get("timeout", 300)),
    }


def poll_qr_login(qr_ctx: dict) -> UnlockSession:
    sess: requests.Session = qr_ctx["session"]
    lp_url: str = qr_ctx["lp_url"]
    dev_id: str = qr_ctx["device_id"]
    deadline = time.time() + qr_ctx.get("timeout", 300)

    while time.time() < deadline:
        try:
            resp = sess.get(lp_url, timeout=45)
        except requests.exceptions.Timeout:
            continue

        data = _parse_xiaomi_json(resp.text)
        code = data.get("code")
        if code == 0 and data.get("passToken") and data.get("userId"):
            return complete_service_handshake(
                sess=sess,
                user_id=str(data["userId"]),
                pass_token=data["passToken"],
                device_id=dev_id,
            )
        if code in (700, 701, 702):
            raise AuthError("QR Code expirado. Gere um novo código.")

    raise AuthError("Tempo limite de leitura do QR Code atingido.")


def login_with_password(user: str, password: str) -> UnlockSession:
    sess, dev_id = _new_session()
    pre_resp = sess.get(
        "https://account.xiaomi.com/pass/serviceLogin",
        params={"sid": "unlockApi", "checkSafeAddress": "true", "_json": "true"},
        timeout=20,
    )
    pre_data = _parse_xiaomi_json(pre_resp.text)

    payload = {
        "sid": "unlockApi",
        "hash": hashlib.md5(password.encode("utf-8")).hexdigest().upper(),
        "callback": pre_data.get("callback", "https://unlock.update.intl.miui.com/sts"),
        "qs": pre_data.get("qs", "%3Fsid%3DunlockApi%26_json%3Dtrue"),
        "user": user,
        "_sign": pre_data.get("_sign", ""),
        "_json": "true",
    }

    auth_resp = sess.post(
        "https://account.xiaomi.com/pass/serviceLoginAuth2",
        data=payload,
        timeout=20,
    )
    data = _parse_xiaomi_json(auth_resp.text)

    if data.get("code") == 70016:
        raise AuthError("Usuário ou senha incorretos.")

    if data.get("code") != 0 or not data.get("passToken"):
        if data.get("notificationUrl") or data.get("captchaUrl"):
            raise AuthError(
                "A Xiaomi exigiu verificação de segurança (2FA/Captcha) para este login.",
                requires_web_2fa=True,
            )
        raise AuthError(f"Falha no login: {data.get('desc') or data}")

    return complete_service_handshake(
        sess=sess,
        user_id=str(data["userId"]),
        pass_token=data["passToken"],
        device_id=dev_id,
    )


def save_session(unlock_sess: UnlockSession) -> None:
    SESSION_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "user_id": unlock_sess.user_id,
        "pass_token": unlock_sess.pass_token,
        "device_id": unlock_sess.device_id,
    }
    SESSION_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")
    if not IS_WINDOWS:
        SESSION_FILE.chmod(0o600)


def load_saved_session() -> UnlockSession | None:
    if not SESSION_FILE.exists():
        return None
    try:
        saved = json.loads(SESSION_FILE.read_text(encoding="utf-8"))
        sess, dev_id = _new_session(saved.get("device_id"))
        return complete_service_handshake(
            sess=sess,
            user_id=saved["user_id"],
            pass_token=saved["pass_token"],
            device_id=dev_id,
        )
    except Exception:
        return None


def clear_saved_session() -> None:
    SESSION_FILE.unlink(missing_ok=True)


# ==============================================================================
# 4. API DE DESBLOQUEIO XIAOMI
# ==============================================================================

class MiUnlockApiError(Exception):
    pass


def _send_encrypted(host: str, path: str, raw_params: dict, unlock_sess: UnlockSession) -> dict:
    signed_data = build_signed_payload(path, raw_params, unlock_sess.ssecurity)
    resp = requests.post(
        f"https://{host}{path}",
        data=signed_data,
        headers={"User-Agent": USER_AGENT},
        cookies=unlock_sess.cookies,
        timeout=30,
    )
    resp.raise_for_status()
    return aes_decrypt_json(resp.text, unlock_sess.ssecurity)


def translate_error(res: dict) -> str:
    code = res.get("code")
    desc = res.get("descEN") or res.get("description") or res.get("desc") or ""

    if code == 20036:
        hours = res.get("data", {}).get("waitHour", "?")
        return (
            f"Tempo de espera ativo (Código 20036).\n"
            f"Aguarde aproximadamente {hours} hora(s) sem desvincular a conta do aparelho."
        )
    if code == 20031:
        return (
            "Aparelho não vinculado a esta Conta Xiaomi (Código 20031).\n"
            "No celular, vá em Opções do Desenvolvedor > Status do Mi Unlock e "
            "vincule sua conta usando os dados móveis (4G/5G)."
        )
    if code == 20033:
        return "Verifique sua conta ou aguarde o prazo exigido pela Xiaomi (Código 20033)."
    if code == 20041:
        return (
            "Conta sem permissão ou erro de autorização HyperOS (Código 20041).\n"
            "Para HyperOS, solicite permissão de desbloqueio antes no app Xiaomi Community."
        )
    if code == 10000:
        return "Parâmetros inválidos ou sessão expirada (Código 10000). Faça login novamente."

    return f"Erro da API Xiaomi (Código {code}): {desc}\nResposta: {res}"


def request_unlock_signature(
    host: str,
    unlock_sess: UnlockSession,
    product: str,
    device_token: str,
) -> str:
    r_str = "".join(random.choices(string.ascii_lowercase, k=16))
    nonce_res = _send_encrypted(
        host=host,
        path="/api/v2/nonce",
        raw_params={"r": r_str, "sid": "miui_unlocktool_client"},
        unlock_sess=unlock_sess,
    )
    if nonce_res.get("code") != 0 or not nonce_res.get("nonce"):
        raise MiUnlockApiError(f"Falha ao obter nonce: {nonce_res}")

    unlock_data = {
        "clientId": "2",
        "clientVersion": "7.6.727.43",
        "deviceInfo": {
            "boardVersion": "",
            "deviceName": "",
            "product": product,
            "socId": "",
        },
        "deviceToken": device_token,
        "language": "en",
        "operate": "unlock",
        "pcId": hashlib.md5(unlock_sess.device_id.encode("utf-8")).hexdigest(),
        "region": "",
        "uid": unlock_sess.user_id,
    }

    unlock_res = _send_encrypted(
        host=host,
        path="/api/v3/ahaUnlock",
        raw_params={
            "appId": "1",
            "data": unlock_data,
            "nonce": nonce_res["nonce"],
            "sid": "miui_unlocktool_client",
        },
        unlock_sess=unlock_sess,
    )

    if unlock_res.get("code") == 0 and unlock_res.get("encryptData"):
        return unlock_res["encryptData"]

    raise MiUnlockApiError(translate_error(unlock_res))


# ==============================================================================
# 5. INTERFACE GRÁFICA (PySide6 + WebEngine para 2FA/Captcha)
# ==============================================================================

DARK_STYLESHEET = """
QMainWindow, QWidget, QDialog {
    background-color: #16181d;
    color: #e6e8ec;
    font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif;
    font-size: 13px;
}
QGroupBox {
    border: 1px solid #2c313c;
    border-radius: 8px;
    margin-top: 12px;
    padding: 12px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #ff6900;
}
QPushButton {
    background-color: #272c36;
    border: 1px solid #3a4150;
    border-radius: 6px;
    padding: 8px 12px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #323946;
}
QPushButton:disabled {
    color: #6b7280;
    background-color: #1e2128;
}
QPushButton#primaryBtn {
    background-color: #ff6900;
    border: none;
    color: #ffffff;
    font-size: 14px;
    padding: 10px 18px;
}
QPushButton#primaryBtn:hover {
    background-color: #ff7e24;
}
QPushButton#primaryBtn:disabled {
    background-color: #5c371d;
    color: #9ca3af;
}
QLineEdit, QComboBox, QTextEdit {
    background-color: #0f1115;
    border: 1px solid #2c313c;
    border-radius: 6px;
    padding: 7px 10px;
    color: #e6e8ec;
}
QTabWidget::pane {
    border: 1px solid #2c313c;
    border-radius: 6px;
    padding: 8px;
}
QTabBar::tab {
    background: #1f232b;
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 4px;
}
QTabBar::tab:selected {
    background: #2c313c;
    color: #ff6900;
    font-weight: 600;
}
QProgressBar {
    border: 1px solid #2c313c;
    border-radius: 6px;
    background: #0f1115;
    text-align: center;
    height: 18px;
}
QProgressBar::chunk {
    background-color: #ff6900;
    border-radius: 5px;
}
"""


class WebLoginDialog(QDialog):
    """Janela oficial da Conta Xiaomi para resolver Captcha e 2FA (SMS/E-mail)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Login Conta Xiaomi (2FA / Captcha)")
        self.resize(520, 660)

        self.pass_token: str | None = None
        self.user_id: str | None = None
        self.device_id: str = f"wb_{uuid.uuid4()}"
        self.current_url: str = ""

        layout = QVBoxLayout(self)
        info = QLabel(
            "Entre com sua Conta Xiaomi abaixo e conclua o Captcha / código 2FA.\n"
            "A janela fechará automaticamente assim que a autenticação concluir."
        )
        info.setStyleSheet("color: #cbd5e1; padding: 4px;")
        layout.addWidget(info)

        self.profile = QWebEngineProfile(self)
        dev_cookie = QNetworkCookie(b"deviceId", self.device_id.encode("utf-8"))
        dev_cookie.setDomain(".xiaomi.com")
        dev_cookie.setPath("/")
        self.profile.cookieStore().setCookie(dev_cookie, QUrl("https://account.xiaomi.com"))
        self.profile.cookieStore().cookieAdded.connect(self._on_cookie_added)

        self.webview = QWebEngineView(self)
        self.webview.setPage(self.webview.page().__class__(self.profile, self.webview))
        self.webview.urlChanged.connect(self._on_url_changed)
        self.webview.loadFinished.connect(lambda _: self._check_done())
        layout.addWidget(self.webview, stretch=1)

        btn_row = QHBoxLayout()
        self.status_lbl = QLabel("Aguardando login...")
        self.status_lbl.setStyleSheet("color: #fbbf24;")
        self.continue_btn = QPushButton("Concluir Login")
        self.continue_btn.setEnabled(False)
        self.continue_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)

        btn_row.addWidget(self.status_lbl)
        btn_row.addStretch()
        btn_row.addWidget(cancel_btn)
        btn_row.addWidget(self.continue_btn)
        layout.addLayout(btn_row)

        self.webview.setUrl(QUrl(WEB_LOGIN_URL))

    def _on_cookie_added(self, cookie: "QNetworkCookie"):
        name = bytes(cookie.name()).decode("utf-8", errors="ignore")
        val = bytes(cookie.value()).decode("utf-8", errors="ignore")
        if name == "passToken" and val:
            self.pass_token = val
        elif name == "userId" and val:
            self.user_id = val
        elif name == "deviceId" and val:
            self.device_id = val
        self._check_done()

    def _on_url_changed(self, qurl: QUrl):
        self.current_url = qurl.toString()
        parsed = urllib.parse.urlparse(self.current_url)
        qs_d = urllib.parse.parse_qs(parsed.query).get("d")
        if qs_d and qs_d[0]:
            self.device_id = qs_d[0]
        self._check_done()

    def _check_done(self):
        if self.pass_token and self.user_id:
            self.status_lbl.setText("Sessão detectada!")
            self.status_lbl.setStyleSheet("color: #4ade80;")
            self.continue_btn.setEnabled(True)
            if "unlock.update" in self.current_url:
                self.accept()


class WorkerThread(QThread):
    finished_ok = Signal(object)
    failed = Signal(str, bool)

    def __init__(self, fn, *args, **kwargs):
        super().__init__()
        self.fn = fn
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            self.finished_ok.emit(self.fn(*self.args, **self.kwargs))
        except AuthError as exc:
            self.failed.emit(str(exc), exc.requires_web_2fa)
        except Exception as exc:
            self.failed.emit(str(exc), False)


class DownloadToolsThread(QThread):
    progress = Signal(int)
    finished_ok = Signal(str)
    failed = Signal(str)

    def run(self):
        try:
            self.finished_ok.emit(download_platform_tools(progress_cb=self.progress.emit))
        except Exception as exc:
            self.failed.emit(str(exc))


class MiUnlockWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        os_name = "Windows" if IS_WINDOWS else "Linux"
        self.setWindowTitle(f"MiUnlock ({os_name}) — Desbloqueio de Bootloader Xiaomi")
        self.setMinimumSize(820, 720)

        self.session: UnlockSession | None = None
        self.fastboot_bin: str | None = find_fastboot()
        self.device_info: dict[str, str] | None = None
        self._workers: list[QThread] = []

        self._build_ui()
        self._refresh_fastboot_status()
        self._try_restore_session()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(12)
        root.setContentsMargins(16, 16, 16, 16)

        header = QHBoxLayout()
        title = QLabel("MiUnlock Tool")
        title.setFont(QFont("Segoe UI", 20, QFont.Bold))
        title.setStyleSheet("color: #ff6900;")
        subtitle = QLabel("Cliente aberto para a API oficial de desbloqueio da Xiaomi")
        subtitle.setStyleSheet("color: #9ca3af;")
        title_box = QVBoxLayout()
        title_box.addWidget(title)
        title_box.addWidget(subtitle)
        header.addLayout(title_box)
        header.addStretch()

        self.region_combo = QComboBox()
        self.region_combo.addItems(list(REGIONS.keys()))
        header.addWidget(QLabel("Região:"))
        header.addWidget(self.region_combo)
        root.addLayout(header)

        # 1. Conta Xiaomi
        auth_group = QGroupBox("1. Conta Xiaomi")
        auth_layout = QVBoxLayout(auth_group)

        self.account_status = QLabel("Status: Não conectado")
        self.account_status.setStyleSheet("font-weight: 600; color: #f87171;")

        status_row = QHBoxLayout()
        status_row.addWidget(self.account_status)
        status_row.addStretch()
        self.remember_chk = QCheckBox("Manter sessão salva")
        self.remember_chk.setChecked(True)
        self.logout_btn = QPushButton("Sair da conta")
        self.logout_btn.setEnabled(False)
        self.logout_btn.clicked.connect(self._on_logout)
        status_row.addWidget(self.remember_chk)
        status_row.addWidget(self.logout_btn)
        auth_layout.addLayout(status_row)

        self.auth_tabs = QTabWidget()

        # Aba 1: Navegador Oficial (2FA / Captcha)
        web_tab = QWidget()
        web_layout = QVBoxLayout(web_tab)
        web_desc = QLabel(
            "Recomendado se você precisa fazer login com senha, resolver Captcha ou código SMS/E-mail (2FA).\n"
            "Abre a página oficial da Conta Xiaomi dentro do aplicativo."
        )
        web_desc.setStyleSheet("color: #cbd5e1;")
        self.web_login_btn = QPushButton("Abrir Login Oficial (2FA / Captcha)")
        self.web_login_btn.setObjectName("primaryBtn")
        self.web_login_btn.setEnabled(HAS_WEBENGINE)
        self.web_login_btn.clicked.connect(self._on_web_login)
        if not HAS_WEBENGINE:
            web_desc.setText("QtWebEngine não disponível neste ambiente. Use a aba 'QR Code'.")
        web_layout.addWidget(web_desc)
        web_layout.addWidget(self.web_login_btn, alignment=Qt.AlignLeft)
        web_layout.addStretch()
        self.auth_tabs.addTab(web_tab, "Navegador (2FA / Captcha)")

        # Aba 2: QR Code
        qr_tab = QWidget()
        qr_layout = QHBoxLayout(qr_tab)
        self.qr_label = QLabel("Clique em 'Gerar QR Code'")
        self.qr_label.setFixedSize(190, 190)
        self.qr_label.setAlignment(Qt.AlignCenter)
        self.qr_label.setStyleSheet("background: #0f1115; border: 1px solid #2c313c; border-radius: 6px;")

        qr_right = QVBoxLayout()
        qr_help = QLabel(
            "Escaneie o QR Code no celular usando:\n"
            "• Configurações > Conta Xiaomi > Scanner, ou\n"
            "• App Xiaomi Home / Mi Account.\n"
            "Em seguida, confirme o login no aparelho."
        )
        qr_help.setStyleSheet("color: #cbd5e1;")
        self.gen_qr_btn = QPushButton("Gerar QR Code")
        self.gen_qr_btn.clicked.connect(self._on_generate_qr)
        qr_right.addWidget(qr_help)
        qr_right.addWidget(self.gen_qr_btn)
        qr_right.addStretch()
        qr_layout.addWidget(self.qr_label)
        qr_layout.addLayout(qr_right)
        self.auth_tabs.addTab(qr_tab, "QR Code")

        # Aba 3: Usuário e Senha direto
        pwd_tab = QWidget()
        pwd_layout = QGridLayout(pwd_tab)
        self.user_input = QLineEdit()
        self.user_input.setPlaceholderText("ID Mi, e-mail ou telefone (+55...)")
        self.pwd_input = QLineEdit()
        self.pwd_input.setEchoMode(QLineEdit.Password)
        self.pwd_input.setPlaceholderText("Senha da Conta Xiaomi")
        self.login_btn = QPushButton("Entrar")
        self.login_btn.clicked.connect(self._on_password_login)

        pwd_layout.addWidget(QLabel("Conta:"), 0, 0)
        pwd_layout.addWidget(self.user_input, 0, 1)
        pwd_layout.addWidget(QLabel("Senha:"), 1, 0)
        pwd_layout.addWidget(self.pwd_input, 1, 1)
        pwd_layout.addWidget(self.login_btn, 2, 1, alignment=Qt.AlignRight)
        self.auth_tabs.addTab(pwd_tab, "Usuário e Senha")

        auth_layout.addWidget(self.auth_tabs)
        root.addWidget(auth_group)

        # 2. Fastboot e USB
        dev_group = QGroupBox("2. Dispositivo em Modo Fastboot")
        dev_layout = QVBoxLayout(dev_group)

        fb_row = QHBoxLayout()
        self.fb_label = QLabel()
        self.usb_btn = QPushButton("Ajuda Drivers USB" if IS_WINDOWS else "Configurar USB (udev)")
        self.usb_btn.clicked.connect(self._on_usb_setup)
        self.dl_tools_btn = QPushButton("Baixar platform-tools")
        self.dl_tools_btn.clicked.connect(self._on_download_tools)
        self.detect_btn = QPushButton("Detectar Aparelho")
        self.detect_btn.clicked.connect(self._on_detect_device)
        fb_row.addWidget(self.fb_label)
        fb_row.addStretch()
        fb_row.addWidget(self.usb_btn)
        fb_row.addWidget(self.dl_tools_btn)
        fb_row.addWidget(self.detect_btn)
        dev_layout.addLayout(fb_row)

        self.dev_info_label = QLabel("Nenhum aparelho detectado.")
        self.dev_info_label.setStyleSheet(
            "background: #0f1115; padding: 10px; border-radius: 6px; border: 1px solid #2c313c;"
        )
        dev_layout.addWidget(self.dev_info_label)
        root.addWidget(dev_group)

        # 3. Ação e Log
        action_row = QHBoxLayout()
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self.unlock_btn = QPushButton("Desbloquear Bootloader")
        self.unlock_btn.setObjectName("primaryBtn")
        self.unlock_btn.setEnabled(False)
        self.unlock_btn.clicked.connect(self._on_unlock)
        action_row.addWidget(self.progress, stretch=1)
        action_row.addWidget(self.unlock_btn)
        root.addLayout(action_row)

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMinimumHeight(130)
        root.addWidget(self.log_box)

    def _log(self, msg: str):
        self.log_box.append(msg)
        self.log_box.moveCursor(QTextCursor.End)

    def _run_worker(self, fn, on_ok, on_err, *args):
        worker = WorkerThread(fn, *args)
        self._workers.append(worker)
        worker.finished_ok.connect(on_ok)
        worker.failed.connect(on_err)
        worker.finished.connect(
            lambda: self._workers.remove(worker) if worker in self._workers else None
        )
        worker.start()

    def _update_unlock_ready(self):
        self.unlock_btn.setEnabled(
            self.session is not None
            and self.fastboot_bin is not None
            and self.device_info is not None
        )

    def _refresh_fastboot_status(self):
        self.fastboot_bin = find_fastboot()
        if self.fastboot_bin:
            self.fb_label.setText(f"Fastboot: {self.fastboot_bin}")
            self.fb_label.setStyleSheet("color: #4ade80;")
            self.detect_btn.setEnabled(True)
        else:
            self.fb_label.setText("Fastboot não encontrado.")
            self.fb_label.setStyleSheet("color: #fbbf24;")
            self.detect_btn.setEnabled(False)
        self._update_unlock_ready()

    def _set_authenticated(self, sess: UnlockSession):
        self.session = sess
        self.account_status.setText(f"Conectado — ID da Conta: {sess.user_id}")
        self.account_status.setStyleSheet("font-weight: 600; color: #4ade80;")
        self.logout_btn.setEnabled(True)
        if self.remember_chk.isChecked():
            save_session(sess)
        self._log(f"[Auth] Sessão autenticada para usuário {sess.user_id}.")
        self._update_unlock_ready()

    def _try_restore_session(self):
        self._log("[Auth] Verificando sessão salva...")
        self._run_worker(
            load_saved_session,
            lambda s: self._set_authenticated(s) if s else self._log("[Auth] Nenhuma sessão ativa."),
            lambda err, _: self._log(f"[Auth] Sessão anterior expirada: {err}"),
        )

    def _on_logout(self):
        clear_saved_session()
        self.session = None
        self.account_status.setText("Status: Não conectado")
        self.account_status.setStyleSheet("font-weight: 600; color: #f87171;")
        self.logout_btn.setEnabled(False)
        self._log("[Auth] Sessão encerrada.")
        self._update_unlock_ready()

    def _on_web_login(self):
        if not HAS_WEBENGINE:
            QMessageBox.warning(self, "Indisponível", "QtWebEngine não está disponível.")
            return

        dlg = WebLoginDialog(self)
        if dlg.exec() == QDialog.Accepted and dlg.pass_token and dlg.user_id:
            self._log("[WebAuth] Trocando passToken por credenciais unlockApi...")
            self.web_login_btn.setEnabled(False)

            def ok(sess: UnlockSession):
                self.web_login_btn.setEnabled(True)
                self._set_authenticated(sess)

            def fail(err: str, _):
                self.web_login_btn.setEnabled(True)
                self._log(f"[Erro WebAuth] {err}")
                QMessageBox.critical(self, "Erro no Login Web", err)

            self._run_worker(
                complete_web_login,
                ok,
                fail,
                dlg.user_id,
                dlg.pass_token,
                dlg.device_id,
            )

    def _on_generate_qr(self):
        self.gen_qr_btn.setEnabled(False)
        self.qr_label.setText("Carregando...")
        self._log("[QR] Solicitando QR Code à Xiaomi...")

        def on_qr_ready(ctx: dict):
            pix = QPixmap()
            pix.loadFromData(ctx["qr_bytes"])
            self.qr_label.setPixmap(
                pix.scaled(184, 184, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
            self._log("[QR] QR Code pronto. Aguardando leitura no celular...")
            self._run_worker(
                poll_qr_login,
                self._on_qr_authenticated,
                self._on_qr_error,
                ctx,
            )

        def on_qr_fail(err: str, _):
            self.gen_qr_btn.setEnabled(True)
            self.qr_label.setText("Erro ao gerar QR")
            self._log(f"[Erro QR] {err}")

        self._run_worker(request_qr_login, on_qr_ready, on_qr_fail)

    def _on_qr_authenticated(self, sess: UnlockSession):
        self.gen_qr_btn.setEnabled(True)
        self.qr_label.setText("Autenticado!")
        self._set_authenticated(sess)

    def _on_qr_error(self, err: str, _):
        self.gen_qr_btn.setEnabled(True)
        self.qr_label.setText("Expirado / Erro")
        self._log(f"[Erro QR] {err}")

    def _on_password_login(self):
        user = self.user_input.text().strip()
        pwd = self.pwd_input.text()
        if not user or not pwd:
            QMessageBox.warning(self, "Dados incompletos", "Informe usuário e senha.")
            return

        self.login_btn.setEnabled(False)
        self._log("[Auth] Autenticando usuário e senha...")

        def ok(sess: UnlockSession):
            self.login_btn.setEnabled(True)
            self._set_authenticated(sess)

        def fail(err: str, needs_web: bool):
            self.login_btn.setEnabled(True)
            self._log(f"[Erro Auth] {err}")
            if needs_web and HAS_WEBENGINE:
                resp = QMessageBox.question(
                    self,
                    "Verificação 2FA / Captcha Exigida",
                    f"{err}\n\nDeseja abrir a janela oficial de Login (com Captcha e 2FA) agora?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes,
                )
                if resp == QMessageBox.Yes:
                    self.auth_tabs.setCurrentIndex(0)
                    self._on_web_login()
            else:
                QMessageBox.critical(self, "Erro de Login", err)

        self._run_worker(login_with_password, ok, fail, user, pwd)

    def _on_usb_setup(self):
        self.usb_btn.setEnabled(False)

        def ok(msg: str):
            self.usb_btn.setEnabled(True)
            self._log(f"[USB] {msg}")
            QMessageBox.information(self, "USB", msg)

        def fail(err: str, _):
            self.usb_btn.setEnabled(True)
            self._log(f"[Erro USB] {err}")
            QMessageBox.warning(self, "Erro USB", err)

        self._run_worker(configure_usb_permissions, ok, fail)

    def _on_download_tools(self):
        self.dl_tools_btn.setEnabled(False)
        self.progress.setValue(0)
        self._log("[Fastboot] Baixando Android platform-tools oficial...")

        dl_thread = DownloadToolsThread()
        self._workers.append(dl_thread)
        dl_thread.progress.connect(self.progress.setValue)

        def ok(path: str):
            self.dl_tools_btn.setEnabled(True)
            self.progress.setValue(100)
            self._log(f"[Fastboot] platform-tools instalado em: {path}")
            self._refresh_fastboot_status()

        def fail(err: str):
            self.dl_tools_btn.setEnabled(True)
            self._log(f"[Erro Fastboot] {err}")
            QMessageBox.critical(self, "Erro ao baixar", err)

        dl_thread.finished_ok.connect(ok)
        dl_thread.failed.connect(fail)
        dl_thread.finished.connect(
            lambda: self._workers.remove(dl_thread) if dl_thread in self._workers else None
        )
        dl_thread.start()

    def _on_detect_device(self):
        if not self.fastboot_bin:
            return
        self.detect_btn.setEnabled(False)
        self._log("[Fastboot] Buscando dispositivo conectado...")

        def ok(info: dict):
            self.detect_btn.setEnabled(True)
            self.device_info = info
            self.dev_info_label.setText(
                f"Serial: {info['serial']}   |   Codinome (product): {info['product']}   |   "
                f"Unlocked: {info['unlocked']}\n"
                f"Token: {info['token'][:48]}..."
            )
            self._log(f"[Fastboot] Detectado: {info['product']} (unlocked={info['unlocked']})")
            self._update_unlock_ready()

        def fail(err: str, _):
            self.detect_btn.setEnabled(True)
            self.device_info = None
            self.dev_info_label.setText("Nenhum aparelho válido detectado.")
            self._log(f"[Fastboot] {err}")
            self._update_unlock_ready()

        self._run_worker(get_device_info, ok, fail, self.fastboot_bin)

    def _on_unlock(self):
        if not self.session or not self.device_info or not self.fastboot_bin:
            return

        confirm = QMessageBox.warning(
            self,
            "Confirmar Desbloqueio do Bootloader",
            f"Aparelho: {self.device_info['product']} ({self.device_info['serial']})\n\n"
            "ATENÇÃO: O desbloqueio do bootloader APAGARÁ TODOS OS DADOS do celular "
            "(fotos, apps, arquivos e contas).\n\nDeseja continuar?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if confirm != QMessageBox.Yes:
            return

        host = REGIONS[self.region_combo.currentText()]
        self.unlock_btn.setEnabled(False)
        self.progress.setValue(20)
        self._log(f"[API] Solicitando assinatura ao servidor ({host})...")

        def execute_unlock():
            encrypt_hex = request_unlock_signature(
                host=host,
                unlock_sess=self.session,
                product=self.device_info["product"],
                device_token=self.device_info["token"],
            )
            return apply_unlock_signature(encrypt_hex, self.fastboot_bin)

        def ok(fb_output: str):
            self.progress.setValue(100)
            self.unlock_btn.setEnabled(True)
            self._log(f"[Sucesso] Desbloqueio concluído!\n{fb_output}")
            QMessageBox.information(
                self,
                "Sucesso!",
                "Bootloader desbloqueado com sucesso!\nO aparelho será reiniciado.",
            )

        def fail(err: str, _):
            self.progress.setValue(0)
            self.unlock_btn.setEnabled(True)
            self._log(f"[Falha no Desbloqueio]\n{err}")
            QMessageBox.critical(self, "Não foi possível desbloquear", err)

        self._run_worker(execute_unlock, ok, fail)


def run_app():
    app = QApplication(sys.argv)
    app.setStyleSheet(DARK_STYLESHEET)
    win = MiUnlockWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    try:
        run_app()
    except Exception:
        traceback.print_exc()
        input("\nErro inesperado ao iniciar. Pressione ENTER para fechar...")