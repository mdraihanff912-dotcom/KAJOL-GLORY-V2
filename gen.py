import asyncio
import base64
import concurrent.futures
import hashlib
import hmac
import json
import os
import random
import re
import shutil
import socket
import ssl
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import aiohttp
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
ACCOUNTS_FILE = os.path.join(CURRENT_DIR, "accounts.json")
ACCOUNTS_TXT_FILE = os.path.join(CURRENT_DIR, "accounts.txt")
ACCOUNT_BD_TXT_FILE = os.path.join(CURRENT_DIR, "Account_bd.txt")
ACCOUNT_IND_TXT_FILE = os.path.join(CURRENT_DIR, "Account_ind.txt")
DEVICES_FILE = os.path.join(CURRENT_DIR, "devices.json")
PROXIES_FILE = os.path.join(CURRENT_DIR, "proxy.txt")
PROXIES_ALT_FILE = os.path.join(CURRENT_DIR, "proxies.txt")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

GEN_UVER = "2018.4.12f1"
GEN_UA_UNITY = f"UnityPlayer/{GEN_UVER} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)"
GEN_RELEASE_VER = "OB56"
GEN_APP_VER = "1.135.3"
GEN_APP_VER_CODE = "2019121489"
DEFAULT_ACTIVE_PROXIES = 4
DEFAULT_REQ_PER_PROXY = 4
DEFAULT_DIRECT_THREADS = 2
MAX_ACTIVE_PROXIES = 20
MAX_REQ_PER_PROXY = 10
MAX_DIRECT_THREADS = 8

REQ_TIMEOUT = aiohttp.ClientTimeout(total=14.0, connect=6.0, sock_read=10.0)
POST_ACT_TIMEOUT = aiohttp.ClientTimeout(total=6.0, connect=3.5, sock_read=4.5)

GEN_HKEY = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
GEN_AKEY = GEN_HKEY.encode("utf-8")

OB56_AES_KEY = base64.b64decode("ND4hP0RNRio0VSs6VCQuNA==")
OB56_AES_IV = base64.b64decode("dHJ1MSplTiF0SUMuYn1qfg==")
OB56_F102 = base64.b64decode("SlIXF1haXwhIUw4XDlgRDRc6XQUIVFxzCRQHahUHUltDa1oBYg==")
OB56_F108 = base64.b64decode(
    "R0dSRQEBAQB0AgAAocAy2pc5/KnUJnWzauLYux62I2Pbnpqs9eMbabukKfGWryqNB/xhMkFxj3thQQn6Otc3907QfYECcZYGq+Sgi5U1tO3ryCDzKnG17GwTaRuV/ybcP8BMe1aWF0O6OYWAzIL+ZTAF9BegWBT02ackpLDIiVTBQcdl3n7kgzz3LbVstlsEFED7yFy5AetqjDkZiWReGCM9QOtIhBHXHNqa8Ce5dG0FqNTq+nN9ud1Kh27ujMtafXaumsPHhqLmAbwOvVBpajSzsODmunS0YIzXOzpROs2p7dwF0j2tdLSEDZnhx6u32IDBUZgGEkumOu2kKlZY5FtzEdWn0OHR4XyVu4PJ8jxtX/oy7yqhMUCEcn//lXBPUZTi95zQLF3VQHox+t5l9TJG1/HyZy662Oy9XO8vVTWPIDB7gGQvK2lLs0u1Gj7r9hX54NyBV/Fa3qT7EYfa6vERQcX0KZvf6/XagC/8qi0sHc2g7Loq8vuVoDqTpgGJUI8dVaPodZ/BLxWJpAvndvlBJQEno6TFDPs8UnIgEYHGFaR5/3OyafTQrUJ+yVef7HFM5Ggh2xKF86psSsCMGNIJ3R22ZcSX8kkm+2P/wpkja8EriwqO7HsC+hvSoNFjtSUgcGqWrtpbcVFErW9DdgrBuOZNVRPE6wp7648fxFrMkqj3zud/7j40EalPuBkhqzR6YShNIDGJlneg7+EaT6QKRuU/89nh4zPeIV7qqxbY8WiFxF8aEc8o1P49CPWNNKCjJrubxDdPxevz+N94FjCwTRBnkTl8JqN/iRrrFyK3LDwheJ8HU9Y9UIsnBdYqS1Zxrvro6QLAQd6gS9v3FSOoW7uzeY4WITMBfUdRZlzR9vOVndXUjXhzVBuMCt5XMelLgXf2sIk="
)
OB56_GLD_F108 = base64.b64decode(
    "R0dSRQEBAQB0AgAACvxSrSjJYjIPwJpQPAIP9BlZKx/1fJSGGGpB9FDYIenNhi2evkYRUcPiM4EU+nE/SJwDPJEUy2c3V5oOOYTZ5T0y7nPaOdH1XVEAqeQMifIPnZ1A/1JL7u7RooGzsPPP/Bzf4t9CfBdLDGgZEEmkVohs3/zsV8DBefhyrKzZePUF2PzzHjnp+wWdcsbkH2efqHjr6avTWNpwDmqe/N6rgJj/aaF8f6679eY0ms+0n67Gm/jzWAimS6HU6071woh8HxKe+B0Au0nfx2QL+ekzx3AtpNzqKtYGmIGQjxjd6hqQqx5tERvXxs7WGR1DTuvj4I6s2tziJGboo8h2BS+jdp1LZvrol/ELusBfj75BGb04ooc5iN6qYbQeuXg/KtdJCICsm9J2+/eW/B8xy/7JyAf+BeG6ADw+8ANreTggYJbJXEdYweTofXHkZ8l8ecZ/PJWOO2e0DaxN7oOnBYprH4HvhR7e0g2RrvWVqYERgq+e0oVjXusL88mzDgsfEOV/9EtW124+VF4/zo95kQXosp8v8bE4I8fTInL6rydVFGZAc3R8KhwMQ7ct2aN8YQ6aPKssmuf3HGDnQU0VTG2k+aYrcVcxzyTH6fSargA+Au3shReleAK2O4vywfywVLD92u7wA7/ZsEJOeyUv34VfEE4960tg/FsTqa9os6Yjh6A4NlBqwUyUOmLhF/JWul5J2r9/EDyzuMJ5rzVdxHGjMMe8pgt8yL7+nHQ6vLYMAMZC9NUZnVLWBZvmIDxHSxkob+sDx/ddGDKUbTfiiTv2mHdN1xLepD6rtOcOx2+jM+lVz8wEvWzpAC0EMRZAKJdu784dlAV4em3gHwRAXbeaZp2u1Q14xLwrfayJ+sxNroYre2pLl5Y0k8sbnDU="
)
OB56_BAK_F102 = base64.b64decode("QlAWEgBdXgBKVw9EXgcWDkpuDwIPXQ99XA98C1NdbQ8CYg==")
OB56_BAK_F108 = base64.b64decode(
    "R0dSRQEBAQB6AgAAz/iDOlvuWQblSRxjjm+hFKdE4+XhMerIIxCnaIR/uDWKgXSJwZRWJaE0RWjHVOrTb4jyUxO1dJ7sqqo6gfkda/Lvq1euxh9FkmGTPUasCDXxVpBoRdK/Cja8Lcv67NUvOYRR8CepYBA8VpKSlsJ5u0KKL7h31RpFOFPaba4Ipc9xd/+ZC3itz44T5Ow3up1lc/P8uzPyTEVc3wYv7D/5wvkg2+xAvSfxcD2/JYxqM1z8xqHaDqbY8TmMPDDLcWZP2lFbgepXS9Xp0X4PSJOh/Lya0Dl0dq4pxhgda9qu9ROd2mEg8juhVlTtu/m2Vq2Ikt6+jiyhS+YMWe+OAq+FIcP8e2ynK+aaASSZKmFJzjcgMQU6DekR0Laf2rXrMRHnvKQhTscMdw3OAlSWcw3g4GdOOpV0hyWWGTs5mqSseKd7qRSZu57d1Q1bt2t07ZuzT/3frRRcqoxifgmxuYRccaOLxLhVHXBqi8t5BqHbRqjii5MRDmSq/hnGX8oihxs0ehuxJ07zSqPcpaE1OAOZaZcAI1ZZaEcPAhYn+EBi6NaoalJ/1h6L8OX+anaga/M49DaasOvh8ZaNgUztdQTMx/5q+Gux6zouJD7e3DjXK0G0FMOYUA0xMhR7mRxYnNEJax09d3ws+ugHbwROGBLN/GRa9O6sqlfryGNq5TkMUrcgZ1TtVnS5TN8SSHj1ZoLPwQtMnCaVp0r7Y6R7EGrXZojPk2VU2dyjvPINo8X1KELcdEnDLEMju3SHU+tYOTA8SC47JUcatPdcUHNUpHjx8MbKtgHU5jZTxbx1bdXNaH1HsIJb2gtyj67zap22DNLo4t/gAalPxfd3MRfBPKfZfqNXjvOTPObbj1OUZlrr69TqNLfgCXRFGSVdoY4OjBHNPlQ="
)

JWT_RE = re.compile(rb"eyJ[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+\.[A-Za-z0-9\-_]+")
XOR_KS = bytes([
    0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
    0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
    0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
    0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
])

REGION_LANG: Dict[str, str] = {
    "BD": "bn", "IND": "hi", "ID": "id", "SG": "en", "VN": "vi",
    "TH": "th", "PK": "ur", "ME": "ar", "BR": "pt", "SAC": "es",
    "TW": "zh", "CIS": "ru",
}

REGION_LABELS: List[Tuple[str, str]] = [
    ("BD", "Bangladesh"),
    ("IND", "India"),
    ("ID", "Indonesia"),
    ("SG", "Singapore"),
    ("PK", "Pakistan"),
    ("ME", "Middle East"),
    ("VN", "Vietnam"),
    ("TH", "Thailand"),
    ("BR", "Brazil"),
    ("SAC", "South America"),
]

CLIENTBP_SERVERS: Dict[str, List[str]] = {
    "DEFAULT": ["https://clientbp.ppmainecoonghj.com", "https://clientbp.ggblueshark.com"],
    "IND": ["https://client.ind.freefiremobile.com", "https://clientbp.freefireind.in"],
    "BR": ["https://client.us.freefiremobile.com"],
    "SAC": ["https://client.us.freefiremobile.com"],
}

DEVICE_SPECS = [
    ("samsung SM-A155F", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "390", 5600),
    ("samsung SM-A525F", "ARM64 FP ASIMD AES | 2300 | 8", "Adreno (TM) 618", 1610, 720, "405", 6144),
    ("Redmi Note 11", "ARM64 FP ASIMD AES | 2400 | 8", "Adreno (TM) 610", 1610, 720, "409", 6144),
    ("realme RMX3630", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144),
    ("vivo V2149", "ARM64 FP ASIMD AES | 2200 | 8", "Mali-G57 MC2", 1610, 720, "400", 6144),
]

STYLISH_TAGS = [
    "NOVA", "APEX", "VEX", "KAI", "NEO", "ZEN", "REX", "LUX",
    "SKY", "VIP", "ACE", "FOX", "RAY", "ZED", "MAX", "PRO",
    "RYU", "KNG", "ZYN", "AXE", "ONYX", "FURY", "VOLT", "ECHO",
]

C_RST = "\033[0m"
C_DIM = "\033[90m"
C_WHT = "\033[1;97m"
C_GRN = "\033[1;92m"
C_RED = "\033[1;91m"
C_YLW = "\033[1;93m"
C_CYN = "\033[1;96m"
C_MAG = "\033[1;95m"

BANNER_WIDE = [
    "███████╗██╗  ██╗         ██╗██╗██╗  ██╗ █████╗ ██████╗ ",
    "╚══███╔╝╚██╗██╔╝         ██║██║██║  ██║██╔══██╗██╔══██╗",
    "  ███╔╝  ╚███╔╝          ██║██║███████║███████║██║  ██║",
    " ███╔╝   ██╔██╗     ██   ██║██║██╔══██║██╔══██║██║  ██║",
    "███████╗██╔╝ ██╗    ╚█████╔╝██║██║  ██║██║  ██║██████╔╝",
    "╚══════╝╚═╝  ╚═╝     ╚════╝ ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝╚═════╝ ",
]

BANNER_COMPACT = [
    "▀█ █▄█   █ █ █▄█ ▄▀█ █▀▄",
    "█▄ █ █ ▀▄█ █ █ █ █▀█ █▄▀",
]

_USED_NAMES = set()
_SAVE_LOCK = threading.Lock()
_UI_LOCK = threading.Lock()
_IO_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=4)
_PROXIES: List[str] = []
_DIRECT_PACE_PENALTY = 0.0
_DIRECT_PACE_LOCK: Optional[asyncio.Lock] = None
_LAST_DIRECT_AT = 0.0
_LAST_UI_AT = 0.0
_WIN_VARIANT: Dict[str, str] = {}
_WIN_LOGIN_HOST: Dict[str, str] = {}
_VERCFG_CACHE: Dict[str, Tuple[str, str, str]] = {}
_VERCFG_SIGN_CACHE: Dict[str, str] = {}

_CACHE_LOADED = False
_ACCOUNTS_CACHE: List[Dict[str, Any]] = []
_ACCOUNTS_UID_SET = set()
_TXT_UID_SET = set()
_BD_TXT_UID_SET = set()
_IND_TXT_UID_SET = set()
_DEVICES_CACHE: Dict[str, Any] = {}
_DIRTY_ACCOUNTS = 0
_DIRTY_DEVICES = 0
_LAST_FLUSH_AT = 0.0


def _normalize_region(reg: Any) -> str:
    r = str(reg or "").upper().strip()
    if r in ("IN", "IND", "INDIA"):
        return "IND"
    if r == "RU":
        return "CIS"
    if r in REGION_LANG or r in ("US", "NA", "EU"):
        return r
    return ""


def _is_ind_server(url: Any) -> bool:
    u = str(url or "").lower()
    return ("freefireind" in u) or (".ind." in u) or ("clientind" in u) or ("loginind" in u)


class ProxyBatchPool:
    def __init__(self, proxies: List[str]):
        self._lock = asyncio.Lock()
        self._proxies = list(proxies)
        self.total = len(self._proxies)
        self._cursor = 0
        self.retired_count = 0

    @property
    def remaining(self) -> int:
        return max(0, self.total - self.retired_count)

    async def take_next(self) -> Tuple[int, Optional[str]]:
        async with self._lock:
            if self._cursor >= self.total:
                return -1, None
            idx = self._cursor
            self._cursor += 1
            return idx, self._proxies[idx]

    async def mark_retired(self) -> None:
        async with self._lock:
            self.retired_count += 1


def _term_width() -> int:
    try:
        cols = shutil.get_terminal_size((64, 24)).columns
    except Exception:
        cols = 64
    return max(38, min(cols - 2, 96))


def _vis_len(s: str) -> int:
    return len(ANSI_RE.sub("", s))


def _fit_text(s: str, max_len: int) -> str:
    if _vis_len(s) <= max_len:
        return s
    plain = ANSI_RE.sub("", s)
    if max_len <= 1:
        return plain[:max_len]
    return plain[: max_len - 1] + "…"


def _box_top(w: int, bc: str = C_GRN) -> str:
    return f"{bc}┏{'━' * w}┓{C_RST}"


def _box_mid(w: int, bc: str = C_GRN) -> str:
    return f"{bc}┣{'━' * w}┫{C_RST}"


def _box_bot(w: int, bc: str = C_GRN) -> str:
    return f"{bc}┗{'━' * w}┛{C_RST}"


def _box_row(text: str, w: int, bc: str = C_GRN, align: str = "left") -> str:
    inner = w - 2
    t = _fit_text(text, inner)
    vl = _vis_len(t)
    rem = max(0, inner - vl)
    if align == "center":
        left_p = rem // 2
        right_p = rem - left_p
        return f"{bc}┃{C_RST} {' ' * left_p}{t}{' ' * right_p} {bc}┃{C_RST}"
    return f"{bc}┃{C_RST} {t}{' ' * rem} {bc}┃{C_RST}"


def _clear_screen() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def _print_banner(w: int, color: str = C_GRN) -> None:
    lines = BANNER_WIDE if w >= 58 else BANNER_COMPACT
    for line in lines:
        print(_box_row(f"{color}{line}{C_RST}", w, color, align="center"))


def _rand_hex(length: int) -> str:
    return os.urandom((length + 1) // 2).hex()[:length]


def _rand_digits(length: int) -> str:
    return "".join(random.choice("⁰¹²³⁴⁵⁶⁷⁸⁹") for _ in range(length))


def _deterministic_uuid(seed: str) -> str:
    h = hashlib.sha256(seed.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-4{h[13:16]}-a{h[17:20]}-{h[20:32]}"


def _deterministic_ip(seed: str, region: str) -> str:
    h = hashlib.sha256(f"ip:{region}:{seed}".encode()).digest()
    if _normalize_region(region) == "IND":
        pairs = [(27, 56), (49, 36), (106, 200), (157, 48), (223, 178)]
    else:
        pairs = [(103, 108), (103, 230), (27, 147), (118, 179), (103, 145)]
    a, b = pairs[h[0] % len(pairs)]
    return f"{a}.{b}.{1 + (h[1] % 253)}.{2 + (h[2] % 251)}"


SUPERSCRIPT_DIGITS = "⁰¹²³⁴⁵⁶⁷⁸⁹"


def _random_name(prefix: str = "KAJOL") -> str:
    """KAJOL followed by 4-5 random superscript digits."""
    for _ in range(25):
        cand = "KAJOL" + "".join(random.choices(SUPERSCRIPT_DIGITS, k=random.choice((4, 5))))
        if cand not in _USED_NAMES:
            _USED_NAMES.add(cand)
            return cand
    return "KAJOL" + "".join(random.choices(SUPERSCRIPT_DIGITS, k=5))


def _normalize_proxy(raw: str) -> Optional[str]:
    p = (raw or "").strip()
    if not p or p.startswith("#"):
        return None
    if p.startswith(("http://", "https://", "socks5://", "socks4://")):
        return p
    parts = p.split(":")
    if len(parts) == 4:
        return f"http://{parts[2]}:{parts[3]}@{parts[0]}:{parts[1]}"
    if len(parts) == 2 and parts[1].isdigit():
        return f"http://{p}"
    return None


def load_proxies() -> List[str]:
    out: List[str] = []
    for path in (PROXIES_FILE, PROXIES_ALT_FILE):
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    norm = _normalize_proxy(line)
                    if norm and norm not in out:
                        out.append(norm)
        except Exception:
            pass
    return out


def aes_encrypt_ob56(data: bytes) -> bytes:
    return AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).encrypt(pad(data, AES.block_size))


def encode_varint(n: int) -> bytes:
    n = int(n) & 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while True:
        b = n & 0x7F
        n >>= 7
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            break
    return bytes(out)


def _create_proto_field(field_num: int, value: Any) -> bytes:
    if value is None:
        return b""
    if isinstance(value, bool):
        return encode_varint((field_num << 3) | 0) + encode_varint(1 if value else 0)
    if isinstance(value, int):
        return encode_varint((field_num << 3) | 0) + encode_varint(value)
    if isinstance(value, (str, bytes)):
        ev = value.encode("utf-8") if isinstance(value, str) else value
        return encode_varint((field_num << 3) | 2) + encode_varint(len(ev)) + ev
    if isinstance(value, dict):
        nested = build_proto(value)
        return encode_varint((field_num << 3) | 2) + encode_varint(len(nested)) + nested
    return b""


def build_proto(fields: Dict[int, Any]) -> bytes:
    return b"".join(_create_proto_field(k, fields[k]) for k in sorted(int(x) for x in fields))


ONBOARD_P1 = aes_encrypt_ob56(build_proto({1: 1}))
ONBOARD_P2 = aes_encrypt_ob56(b"\x08\xa5\xcb\xd10\x10\x01")
ONBOARD_P3 = aes_encrypt_ob56(b"\x08\xea\xe4\x8f\xae\x03")


def _encode_f14(s: str) -> bytes:
    raw = s.encode("latin1", errors="ignore")
    return bytes((raw[i] ^ XOR_KS[i % len(XOR_KS)]) & 0xFF for i in range(len(raw)))


def _read_varint(buf: bytes, pos: int) -> Tuple[Optional[int], int]:
    val = 0
    shift = 0
    n = len(buf)
    while pos < n:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
        if shift > 63:
            return None, pos
    return None, pos


def _decode_proto_raw_bytes(buf: bytes) -> Tuple[Dict[int, bytes], int]:
    out: Dict[int, bytes] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            break
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            break
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                break
        elif wt == 1:
            if pos + 8 > n:
                break
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                break
            out[fn] = buf[pos:pos + ln]
            pos += ln
        elif wt == 5:
            if pos + 4 > n:
                break
            pos += 4
        else:
            break
    return out, pos


def _parse_proto_raw_bytes(raw: bytes) -> Dict[int, bytes]:
    if not raw:
        return {}
    best: Dict[int, bytes] = {}
    for off in (0, 64, 32, 48, 80, 16, 8):
        if off >= len(raw):
            continue
        m, _ = _decode_proto_raw_bytes(raw[off:])
        if m and (22 in m and 23 in m):
            return m
        if m and (22 in m or 8 in m or len(m) > len(best)):
            best = m
    if best and (22 in best or 8 in best):
        return best
    max_off = min(128, len(raw))
    for off in range(1, max_off):
        if off in (64, 32, 48, 80, 16, 8):
            continue
        m, _ = _decode_proto_raw_bytes(raw[off:])
        if m and (22 in m and 23 in m):
            return m
        if m and (22 in m or 8 in m or len(m) > len(best)):
            best = m
    return best


def _decode_proto_tree(buf: bytes, depth: int = 0) -> Tuple[Optional[Dict[int, Any]], int]:
    if not buf or depth > 14:
        return None, 0
    out: Dict[int, Any] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            return None, 0
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            return None, 0
        val: Any
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                return None, 0
            val = v
        elif wt == 1:
            if pos + 8 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 8], "little")
            pos += 8
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                return None, 0
            raw = buf[pos:pos + ln]
            pos += ln
            if not raw:
                val = ""
            else:
                nested, consumed = _decode_proto_tree(raw, depth + 1)
                if nested is not None and consumed == len(raw):
                    val = nested
                else:
                    try:
                        s = raw.decode("utf-8")
                        val = s if "\ufffd" not in s else raw.hex()
                    except UnicodeDecodeError:
                        val = raw.hex()
        elif wt == 5:
            if pos + 4 > n:
                return None, 0
            val = int.from_bytes(buf[pos:pos + 4], "little")
            pos += 4
        else:
            return None, 0
        out[fn] = val
    return (out, pos) if pos == n else (None, 0)


def _decode_proto_loose(buf: bytes) -> Dict[int, Any]:
    out: Dict[int, Any] = {}
    pos = 0
    n = len(buf)
    while pos < n:
        key, pos = _read_varint(buf, pos)
        if key is None or key == 0:
            break
        fn = key >> 3
        wt = key & 7
        if fn == 0:
            break
        if wt == 0:
            v, pos = _read_varint(buf, pos)
            if v is None:
                break
            out[fn] = v
        elif wt == 2:
            ln, pos = _read_varint(buf, pos)
            if ln is None or ln < 0 or pos + ln > n:
                break
            raw = buf[pos:pos + ln]
            pos += ln
            try:
                s = raw.decode("utf-8")
                out[fn] = s if "\ufffd" not in s else raw.hex()
            except UnicodeDecodeError:
                out[fn] = raw.hex()
        elif wt == 5:
            pos += 4
        elif wt == 1:
            pos += 8
        else:
            break
    return out


def parse_proto_response(raw: bytes) -> Dict[int, Any]:
    if not raw:
        return {}
    candidates = [raw]
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            if dec:
                candidates.insert(0, dec)
        except Exception:
            pass
    for buf in candidates:
        for off in (0, 64, 48, 32, 80, 16, 8):
            if off >= len(buf):
                continue
            tree, consumed = _decode_proto_tree(buf[off:])
            if tree is not None and consumed == len(buf) - off and tree:
                return tree
    for buf in candidates:
        for off in range(1, min(128, len(buf))):
            if off in (64, 48, 32, 80, 16, 8):
                continue
            tree, consumed = _decode_proto_tree(buf[off:])
            if tree is not None and consumed == len(buf) - off and tree:
                return tree
    for buf in candidates:
        for off in (0, 64, 48, 32, 80, 16, 8):
            if off >= len(buf):
                continue
            loose = _decode_proto_loose(buf[off:])
            if loose and (8 in loose or 1 in loose or len(loose) >= 3):
                return loose
    return {}


def _extract_jwt_fallback(raw: bytes) -> str:
    if not raw:
        return ""
    m = JWT_RE.search(raw)
    if m:
        return m.group(0).decode("utf-8", errors="ignore")
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            m2 = JWT_RE.search(dec)
            if m2:
                return m2.group(0).decode("utf-8", errors="ignore")
        except Exception:
            pass
    return ""


def _extract_aes_key_iv(raw_map: Dict[int, bytes]) -> Tuple[Optional[bytes], Optional[bytes]]:
    for kf, vf in ((22, 23), (24, 25), (6, 7)):
        k = raw_map.get(kf)
        v = raw_map.get(vf)
        if k and len(k) == 16 and v and len(v) == 16:
            return k, v
    return None, None


def _decode_jwt_payload(jwt_token: str) -> Dict[str, Any]:
    try:
        parts = str(jwt_token).split(".")
        if len(parts) != 3:
            return {}
        padded = parts[1] + "=" * (-len(parts[1]) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded).decode("utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _extract_account_id_from_jwt(jwt_token: str) -> str:
    payload = _decode_jwt_payload(jwt_token)
    aid = str(payload.get("account_id") or payload.get("AccountId") or "").strip()
    return aid if re.match(r"^\d{5,16}$", aid) else ""


def _detect_actual_region(jwt_token: str, raw_srv: str, tree: Dict[int, Any]) -> str:
    meta = _decode_jwt_payload(jwt_token)
    lock_reg = _normalize_region(meta.get("lock_region"))
    if lock_reg:
        return lock_reg
    if _is_ind_server(raw_srv):
        return "IND"
    jwt_reg = _normalize_region(meta.get("region"))
    if jwt_reg:
        return jwt_reg
    noti_reg = _normalize_region(meta.get("noti_region"))
    if noti_reg:
        return noti_reg
    for fn in (2, 3, 12, 13):
        val = tree.get(fn)
        if isinstance(val, str):
            cand = _normalize_region(val)
            if cand:
                return cand
    return _normalize_region(meta.get("country"))


def _valid_numeric_id(val: Any) -> str:
    s = str(val or "").strip()
    return s if re.match(r"^\d{5,16}$", s) and s != "0" else ""


def _is_ban_indicator(raw: Any) -> bool:
    s = raw.decode("latin1", errors="ignore") if isinstance(raw, (bytes, bytearray)) else str(raw or "")
    s = s.lower()
    return any(k in s for k in (
        "protection bypass", "account banned", "suspended",
        "frozen", "cheat", "permanently banned",
    ))


def _is_readable_err(text: str) -> bool:
    if not text or len(text) < 3:
        return False
    good = sum(1 for ch in text if ch.isalnum() or ch in " _-.:/")
    return (good / len(text)) >= 0.78


def _decode_err_body(raw: bytes) -> str:
    if not raw:
        return ""
    texts: List[str] = []
    if len(raw) % 16 == 0 and len(raw) >= 16:
        try:
            dec = unpad(AES.new(OB56_AES_KEY, AES.MODE_CBC, OB56_AES_IV).decrypt(raw), AES.block_size)
            if dec:
                s = re.sub(r"[^\x20-\x7E]+", " ", dec.decode("latin1", errors="ignore")).strip()
                if s:
                    texts.append(s)
        except Exception:
            pass
    s_raw = re.sub(r"[^\x20-\x7E]+", " ", raw[:120].decode("latin1", errors="ignore")).strip()
    if s_raw:
        texts.append(s_raw)
    keywords = ("ERR", "Error", "Sign", "BAN", "VERSION", "NOT_FOUND", "DIRTY", "INVALID", "FAIL", "TOKEN", "EXPIRE", "LIMIT")
    for t in texts:
        for w in keywords:
            if w in t:
                idx = t.find(w)
                return t[idx:idx + 36].strip()
    for t in texts:
        if _is_readable_err(t):
            return t[:36]
    return ""


def build_ob56_login_fields(
    dev_uuid: str,
    stable_ip: str,
    reg_upper: str,
    sync_str: str,
    open_id: str,
    access_token: str,
    ver: str = GEN_APP_VER,
    ver_code: str = GEN_APP_VER_CODE,
    variant: str = "OB56_EXACT",
    vercfg_sign: str = "",
    for_get_login: bool = False,
    city: str = "",
    state: str = "",
    model: str = "samsung SM-S908E",
) -> Dict[int, Any]:
    reg_norm = _normalize_region(reg_upper) or "BD"
    is_ind = reg_norm == "IND"
    use_ffi_paths = variant == "OB56_IND_FFI"
    default_city = "Mumbai" if is_ind else "Dhaka"
    default_state = "MH" if is_ind else "C"

    if use_ffi_paths:
        lib_path = "/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/lib/arm64"
        apk_path = "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/~~OlJmIW-Yzl-44x2WnJP4Nw==/com.garena.game.ffi-_eDk_pQQMiFk1YUeqwJBvQ==/base.apk"
        hotfix_106 = "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87"
    else:
        lib_path = "/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/lib/arm64"
        apk_path = "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-luEmAzOfnaLrcevaINXDzw==/base.apk"
        hotfix_106 = "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|6a424c8e961f5b2ca2bb70259b5a2685"

    if variant.startswith("OB56_BAK"):
        sign107 = vercfg_sign if (vercfg_sign and variant.endswith("_LIVE")) else "1.108e74e66cea27d2"
        fields: Dict[int, Any] = {
            3: sync_str,
            4: "free fire",
            5: 1,
            7: ver or GEN_APP_VER,
            8: "Android OS 13 / API-33 (TP1A.220624.014)",
            9: "Handheld",
            10: "WIFI",
            11: "WIFI",
            12: 1610,
            13: 720,
            14: "272",
            15: "ARM64 FP ASIMD AES | 5606 | 8",
            16: 7659,
            17: "Adreno (TM) 610",
            18: "OpenGL ES 3.2 V@0615.98 (GIT@0c393b63cf, I94e2bd5684, 1746191168) (Date:05/02/25)",
            19: f"Google|{dev_uuid}",
            20: stable_ip,
            21: "en",
            22: open_id,
            23: "4",
            24: "Handheld",
            25: model,
            26: reg_norm,
            29: access_token,
            30: 1,
            41: "WIFI",
            42: "WIFI",
            57: "7428b253defc164018c604a1ebbfebdf",
            60: 105308,
            61: 71075,
            62: 2425,
            64: 71203,
            65: 105308,
            66: 71203,
            67: 105308,
            73: 2,
            74: "/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/lib/arm64",
            76: 1,
            77: "2005116b63d621a3d42d55a46afff998|/data/app/com.dts.freefireth-IvlePL3CBy1rVOMJGfd-wA==/base.apk",
            78: 3,
            79: 2,
            81: "64",
            83: ver_code,
            85: 3,
            86: "OpenGLES2",
            87: 4095,
            88: 4,
            92: 10123,
            93: "android",
            94: "KqsHT60SZJ2vbUIUIKXlL1vAhOPCowY+c96F3FQ1xVV6FLAULrqvG8rcurMU2tygUYH9ae+rcUYyH9rNoJ/pdHo7KP0=",
            95: 21111207,
            96: '{"cur_rate":null,"support_etc2":false}',
            97: 1,
            99: "0" if for_get_login else "4",
            100: "4",
            102: OB56_BAK_F102,
            104: 49863,
            105: 1,
            106: "https://dl-bs.ggpolarbear.com/live/ABHotUpdates/|https://core-bs.ggpolarbear.com/live/ABHotUpdates/|ac2c27398b1d5d95a4b6b6e04fa94066",
            107: sign107,
            108: OB56_BAK_F108,
        }
        if for_get_login:
            fields[90] = city or default_city
            fields[91] = state or default_state
            fields[103] = 1
        return fields

    sign107 = vercfg_sign if (vercfg_sign and variant in ("OB56_LIVE", "OB56_IND_FFI")) else "1.d730388340c30660"
    fields = {
        3: sync_str,
        4: "free fire",
        5: 1,
        7: ver or GEN_APP_VER,
        8: "Android OS 9 / API-28 (TP1A.220624.014/S908EXXS2BWA2)",
        9: "Handheld",
        10: "AT&T",
        11: "WIFI",
        12: 1280,
        13: 720,
        14: "240",
        15: "ARMv7 VFPv3 NEON | 2000 | 2",
        16: 2998,
        17: "Adreno (TM) 540",
        18: "OpenGL ES 3.2 (4.5.0 NVIDIA 560.94)",
        19: f"Google|{dev_uuid}",
        20: stable_ip,
        21: "en",
        22: open_id,
        23: "4",
        24: "Handheld",
        25: "samsung SM-S908E",
        26: reg_norm,
        29: access_token,
        30: 1,
        41: "AT&T",
        42: "WIFI",
        57: "7428b253defc164018c604a1ebbfebdf",
        60: 128886,
        61: 113791,
        62: 7998,
        63: 5785,
        64: 120361,
        65: 128886,
        66: 120361,
        67: 128886,
        73: 1,
        74: lib_path,
        76: 1,
        77: apk_path,
        78: 3,
        79: 2,
        81: "64",
        83: ver_code,
        85: 3,
        86: "OpenGLES2",
        87: 4095,
        88: 4,
        92: 9622,
        93: "android",
        94: "KqsHT1hO1xhyQE4gOz5eq2jezkBXoumfV0v2eLvK19diMOQRnISUlcWJWKey66B09v/TlkvzDswFhx5cm+ApsbUHZxg=",
        95: 61111207,
        96: '{"cur_rate":null,"support_etc2":false}',
        97: 1,
        98: 1,
        99: "0" if for_get_login else "4",
        100: "4",
        102: OB56_F102,
        104: 66549,
        105: 1,
        106: hotfix_106,
        107: sign107,
        108: OB56_GLD_F108 if for_get_login else OB56_F108,
    }
    if for_get_login:
        fields[90] = city or default_city
        fields[91] = state or default_state
        fields[103] = 1
    return fields


async def _fetch_live_vercfg(session: aiohttp.ClientSession, region: str) -> Tuple[str, str, str]:
    reg = _normalize_region(region) or "BD"
    if reg in _VERCFG_CACHE:
        return _VERCFG_CACHE[reg]
    lang = REGION_LANG.get(reg, "en")
    hosts = ["https://version.freefireind.in", "https://version.ggwhitehawk.com"] if reg == "IND" else ["https://version.ggwhitehawk.com"]
    for host in hosts:
        url = (
            f"{host}/live/ver.php?version={GEN_APP_VER}"
            f"&lang={lang}&device=android&channel=android&appstore=googleplay"
            f"&region={reg}&whitelist_version=1.3.0&whitelist_sp_version=1.0.0"
        )
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=6)) as r:
                if r.status == 200:
                    d = await r.json(content_type=None)
                    if isinstance(d, dict):
                        rel = str(d.get("latest_release_version") or GEN_RELEASE_VER)
                        cv = str(d.get("remote_version") or GEN_APP_VER)
                        su = str(d.get("server_url") or "").rstrip("/")
                        if d.get("vercfg_sign"):
                            _VERCFG_SIGN_CACHE[reg] = str(d["vercfg_sign"])
                        if reg == "IND" and not _is_ind_server(su):
                            su = "https://client.ind.freefiremobile.com"
                        res = (rel, cv, su)
                        _VERCFG_CACHE[reg] = res
                        return res
        except Exception:
            continue
    default_su = "https://client.ind.freefiremobile.com" if reg == "IND" else "https://loginbp.ppmainecoonghj.com"
    res = (GEN_RELEASE_VER, GEN_APP_VER, default_su)
    _VERCFG_CACHE[reg] = res
    return res


async def _apply_newbie_onboarding(
    session: aiohttp.ClientSession,
    jwt_token: str,
    srv_url: str,
    act_ver: str,
    proxy: Optional[str],
) -> Dict[str, bool]:
    host = re.sub(r"^https?://", "", srv_url).split("/")[0]
    base_headers = {
        "Authorization": f"Bearer {jwt_token}",
        "X-GA": "v1 1",
        "X-GA-SV": str(int(time.time())),
        "Content-Type": "application/x-www-form-urlencoded",
        "Accept-Encoding": "deflate, gzip",
        "ReleaseVersion": act_ver,
        "User-Agent": GEN_UA_UNITY,
        "Accept": "*/*",
        "X-Unity-Version": GEN_UVER,
        "Host": host,
    }

    async def _post(path: str, body: bytes) -> bool:
        try:
            async with session.post(f"{srv_url}{path}", headers=base_headers, data=body, proxy=proxy, timeout=POST_ACT_TIMEOUT) as r:
                await r.read()
                return 200 <= r.status < 300
        except Exception:
            return False

    async def _banner_flow() -> bool:
        b1 = await _post("/ClaimAvatarProficiencyAward", ONBOARD_P2)
        await asyncio.sleep(0.05)
        b2 = await _post("/ChooseHeadPic", ONBOARD_P3)
        return b1 and b2

    r1, banner_ok = await asyncio.gather(
        _post("/GiveAccountNewbieRoles", ONBOARD_P1),
        _banner_flow(),
    )
    return {"roles_ok": r1, "banner_ok": banner_ok}


async def _pace_direct() -> None:
    global _DIRECT_PACE_LOCK, _LAST_DIRECT_AT
    if _DIRECT_PACE_LOCK is None:
        _DIRECT_PACE_LOCK = asyncio.Lock()
    async with _DIRECT_PACE_LOCK:
        now = time.perf_counter()
        gap = random.uniform(0.45, 0.75) + _DIRECT_PACE_PENALTY
        wait = (_LAST_DIRECT_AT + gap) - now
        if wait > 0:
            await asyncio.sleep(wait)
        _LAST_DIRECT_AT = time.perf_counter()


async def _post_signed(
    session: aiohttp.ClientSession,
    url: str,
    payload_dict: Dict[str, Any],
    ua: str,
    proxy: Optional[str],
    timeout: Optional[aiohttp.ClientTimeout] = None,
) -> Tuple[int, Dict[str, Any], str]:
    raw = json.dumps(payload_dict, separators=(",", ":"))
    sig = hmac.new(GEN_AKEY, raw.encode("utf-8"), hashlib.sha256).hexdigest()
    hdrs = {
        "User-Agent": ua,
        "Authorization": f"Signature {sig}",
        "Accept": "application/json",
        "Accept-Encoding": "gzip",
        "Connection": "Keep-Alive",
        "Content-Type": "application/json; charset=utf-8",
        "Host": "100067.connect.garena.com",
    }
    try:
        async with session.post(url, data=raw.encode("utf-8"), headers=hdrs, proxy=proxy, timeout=timeout or REQ_TIMEOUT) as resp:
            buf = await resp.read()
            txt = buf.decode("utf-8", errors="ignore")
            try:
                data = json.loads(txt) if txt else {}
            except Exception:
                data = {}
            return resp.status, data, txt
    except Exception as e:
        return 0, {}, f"{type(e).__name__}: {str(e)[:40]}"


def _load_uid_set_from_txt(path: str) -> set:
    uids = set()
    if not os.path.exists(path):
        return uids
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if s and not s.startswith("#"):
                    uids.add(s.replace("|", ":").replace(",", ":").split(":")[0].strip())
    except Exception:
        pass
    return uids


def _init_storage_cache_locked() -> None:
    global _CACHE_LOADED, _ACCOUNTS_CACHE, _ACCOUNTS_UID_SET, _TXT_UID_SET
    global _BD_TXT_UID_SET, _IND_TXT_UID_SET, _DEVICES_CACHE
    if _CACHE_LOADED:
        return
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    _ACCOUNTS_CACHE = loaded
                    _ACCOUNTS_UID_SET = {str(x.get("uid", "")).strip() for x in loaded}
        except Exception:
            _ACCOUNTS_CACHE = []
            _ACCOUNTS_UID_SET = set()
    _TXT_UID_SET = _load_uid_set_from_txt(ACCOUNTS_TXT_FILE)
    _BD_TXT_UID_SET = _load_uid_set_from_txt(ACCOUNT_BD_TXT_FILE)
    _IND_TXT_UID_SET = _load_uid_set_from_txt(ACCOUNT_IND_TXT_FILE)
    if os.path.exists(DEVICES_FILE):
        try:
            with open(DEVICES_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, dict):
                    _DEVICES_CACHE = loaded
        except Exception:
            _DEVICES_CACHE = {}
    _CACHE_LOADED = True


def _flush_storage_locked(force: bool = False) -> None:
    global _DIRTY_ACCOUNTS, _DIRTY_DEVICES, _LAST_FLUSH_AT
    now = time.time()
    if not force and _DIRTY_ACCOUNTS < 6 and _DIRTY_DEVICES < 6 and (now - _LAST_FLUSH_AT) < 2.0:
        return
    if _DIRTY_ACCOUNTS > 0:
        tmp = ACCOUNTS_FILE + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_ACCOUNTS_CACHE, f, indent=2, ensure_ascii=False)
            os.replace(tmp, ACCOUNTS_FILE)
            _DIRTY_ACCOUNTS = 0
        except Exception:
            pass
    if _DIRTY_DEVICES > 0:
        tmp = DEVICES_FILE + ".tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(_DEVICES_CACHE, f, indent=2, ensure_ascii=False)
            os.replace(tmp, DEVICES_FILE)
            _DIRTY_DEVICES = 0
        except Exception:
            pass
    _LAST_FLUSH_AT = now


def flush_storage() -> None:
    with _SAVE_LOCK:
        if _CACHE_LOADED:
            _flush_storage_locked(force=True)


def _save_device_entry(uid: str, dev: Dict[str, Any]) -> None:
    global _DIRTY_DEVICES
    with _SAVE_LOCK:
        _init_storage_cache_locked()
        _DEVICES_CACHE[str(uid)] = dev
        _DIRTY_DEVICES += 1
        _flush_storage_locked(force=False)


def save_account(acc: Dict[str, Any]) -> None:
    global _DIRTY_ACCOUNTS
    uid_s = str(acc["uid"]).strip()
    pwd_s = str(acc["password"]).strip()
    reg_s = _normalize_region(acc.get("region")) or "BD"
    with _SAVE_LOCK:
        _init_storage_cache_locked()
        if uid_s not in _TXT_UID_SET:
            _TXT_UID_SET.add(uid_s)
            try:
                with open(ACCOUNTS_TXT_FILE, "a", encoding="utf-8") as f:
                    f.write(f"{uid_s}:{pwd_s}\n")
            except Exception:
                pass
        if reg_s == "IND":
            if uid_s not in _IND_TXT_UID_SET:
                _IND_TXT_UID_SET.add(uid_s)
                try:
                    with open(ACCOUNT_IND_TXT_FILE, "a", encoding="utf-8") as f:
                        f.write(f"{uid_s}:{pwd_s}\n")
                except Exception:
                    pass
        else:
            if uid_s not in _BD_TXT_UID_SET:
                _BD_TXT_UID_SET.add(uid_s)
                try:
                    with open(ACCOUNT_BD_TXT_FILE, "a", encoding="utf-8") as f:
                        f.write(f"{uid_s}:{pwd_s}\n")
                except Exception:
                    pass
        if uid_s not in _ACCOUNTS_UID_SET:
            _ACCOUNTS_UID_SET.add(uid_s)
            _ACCOUNTS_CACHE.append(acc)
            _DIRTY_ACCOUNTS += 1
        _flush_storage_locked(force=False)


def load_accounts() -> List[Dict[str, Any]]:
    accounts: List[Dict[str, Any]] = []
    seen = set()
    for path in (ACCOUNTS_TXT_FILE, ACCOUNT_IND_TXT_FILE, ACCOUNT_BD_TXT_FILE):
        if not os.path.exists(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line or line.startswith("#"):
                        continue
                    uid, pwd = "", ""
                    for sep in (":", "|", ","):
                        if sep in line:
                            parts = line.split(sep, 1)
                            uid, pwd = parts[0].strip(), parts[1].strip()
                            break
                    if not uid:
                        parts = line.split()
                        if len(parts) >= 2:
                            uid, pwd = parts[0].strip(), parts[1].strip()
                    if uid and pwd and uid not in seen:
                        seen.add(uid)
                        accounts.append({"uid": uid, "password": pwd})
        except Exception:
            pass
    if accounts:
        return accounts
    if os.path.exists(ACCOUNTS_FILE):
        try:
            with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    return loaded
        except Exception:
            pass
    return []


async def generate_and_activate_one(
    session: aiohttp.ClientSession,
    region: str,
    name_prefix: str,
    used_proxy: Optional[str],
    live_vc: Tuple[str, str, str],
    on_created: Optional[Callable[[str], None]] = None,
) -> Tuple[Optional[Dict[str, Any]], str]:
    global _DIRECT_PACE_PENALTY
    t0 = time.perf_counter()
    reg_upper = _normalize_region(region) or str(region or "BD").upper()
    is_ind = reg_upper == "IND"
    lang = REGION_LANG.get(reg_upper, "en")
    reg_ua_country = "IN" if is_ind else reg_upper
    tz_offset = 19800 if is_ind else 21600

    seed = str(uuid.uuid4())
    model, cpu, gpu, w, h, dpi, ram = random.choice(DEVICE_SPECS)
    dev_uuid = _deterministic_uuid(f"dev:{seed}")
    device_id = f"02-{dev_uuid}"
    stable_ip = _deterministic_ip(seed, reg_upper)

    gen_ua = f"GarenaMSDK/4.0.44({model};Android 13;{lang};{reg_ua_country};app {GEN_APP_VER} {GEN_APP_VER_CODE};)"
    password = _rand_hex(16).upper()
    name = _random_name(name_prefix)

    if used_proxy is None:
        await _pace_direct()

    st_reg, res_reg, txt_reg = await _post_signed(
        session,
        "https://100067.connect.garena.com/api/v2/oauth/guest:register",
        {"app_id": 100067, "client_type": 2, "password": password, "source": 2},
        gen_ua,
        used_proxy,
        timeout=REQ_TIMEOUT,
    )
    uid = str(res_reg.get("data", {}).get("uid") or "")
    if st_reg != 200 or not uid:
        code_r = res_reg.get("code") or res_reg.get("error") or ""
        is_rl = st_reg in (429, 403) or str(code_r) == "1006" or "too_many" in txt_reg.lower()
        if used_proxy is None and is_rl:
            _DIRECT_PACE_PENALTY = min(1.50, _DIRECT_PACE_PENALTY + 0.25)
        return None, f"Reg {st_reg} {code_r or txt_reg[:24]}".strip()

    if used_proxy is None and _DIRECT_PACE_PENALTY > 0.0:
        _DIRECT_PACE_PENALTY = max(0.0, _DIRECT_PACE_PENALTY - 0.05)

    st_tok, res_tok, txt_tok = await _post_signed(
        session,
        "https://100067.connect.garena.com/api/v2/oauth/guest/token:grant",
        {
            "client_id": 100067,
            "client_secret": GEN_HKEY,
            "client_type": 2,
            "device_id": device_id,
            "password": password,
            "response_type": "token",
            "uid": int(uid),
        },
        gen_ua,
        used_proxy,
        timeout=REQ_TIMEOUT,
    )
    tok_data = res_tok.get("data") if isinstance(res_tok.get("data"), dict) else res_tok
    open_id = tok_data.get("open_id") or ""
    access_token = tok_data.get("access_token") or ""
    if st_tok != 200 or not open_id or not access_token:
        return None, f"Tok {st_tok} {txt_tok[:24]}".strip()

    if on_created:
        on_created(uid)

    loop = asyncio.get_running_loop()
    loop.run_in_executor(_IO_EXECUTOR, _save_device_entry, uid, {
        "unique_device_id": f"Google|{dev_uuid}",
        "brand": model.split(" ")[0],
        "model": model,
        "gpu_renderer": gpu,
        "system_software": "Android OS 13 / API-33 (TQ3A.230805.001)",
        "screen_width": w,
        "screen_height": h,
        "screen_dpi": dpi,
        "memory": ram,
        "processor_details": cpu,
        "client_ip": stable_ip,
    })

    live_rel, live_cv, live_su = live_vc
    live_sign = _VERCFG_SIGN_CACHE.get(reg_upper, "")

    profiles = [
        (live_rel, GEN_APP_VER, GEN_APP_VER_CODE, "OB56_EXACT"),
    ]
    if live_sign and live_sign != "1.d730388340c30660":
        profiles.append((live_rel, live_cv, GEN_APP_VER_CODE, "OB56_LIVE"))
    if live_cv != GEN_APP_VER:
        profiles.append((live_rel, live_cv, GEN_APP_VER_CODE, "OB56_EXACT"))
    profiles.append((live_rel, GEN_APP_VER, GEN_APP_VER_CODE, "OB56_BAK"))
    if is_ind:
        profiles.append((live_rel, GEN_APP_VER, GEN_APP_VER_CODE, "OB56_IND_FFI"))

    win_v = _WIN_VARIANT.get(reg_upper)
    if win_v:
        profiles.sort(key=lambda p: 0 if p[3] == win_v else 1)

    login_servers: List[str] = []
    if is_ind:
        if _WIN_LOGIN_HOST.get("IND"):
            login_servers.append(_WIN_LOGIN_HOST["IND"])
        if live_su and live_su.startswith("http") and _is_ind_server(live_su):
            if live_su not in login_servers:
                login_servers.append(live_su)
        for cand_srv in (
            "https://client.ind.freefiremobile.com",
            "https://loginbp.freefireind.in",
            "https://clientbp.freefireind.in",
        ):
            if cand_srv not in login_servers:
                login_servers.append(cand_srv)
    else:
        if _WIN_LOGIN_HOST.get(reg_upper):
            login_servers.append(_WIN_LOGIN_HOST[reg_upper])
        if live_su and live_su.startswith("http") and live_su not in login_servers:
            login_servers.append(live_su)
        cand_list = (
            ["https://loginbp.us.freefiremobile.com", "https://loginbp.ppmainecoonghj.com"]
            if reg_upper in ("BR", "SAC", "US", "NA") else
            ["https://loginbp.ppmainecoonghj.com", "https://loginbp.ggblueshark.com"]
        )
        for cand_srv in cand_list:
            if cand_srv not in login_servers:
                login_servers.append(cand_srv)

    last_err = "act_fail"
    mr_done_hosts = set()
    for act_rel, act_ver, act_ver_code, variant in profiles:
        for login_base in login_servers:
            login_host = re.sub(r"^https?://", "", login_base).split("/")[0]
            mr_f22 = OB56_BAK_F108 if variant.startswith("OB56_BAK") else OB56_F108

            def _make_act_headers(ts_val: int) -> Dict[str, str]:
                return {
                    "Accept": "*/*",
                    "Accept-Encoding": "deflate, gzip",
                    "Authorization": "Bearer",
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Host": login_host,
                    "ReleaseVersion": act_rel,
                    "User-Agent": GEN_UA_UNITY,
                    "X-GA": "v1 1",
                    "X-GA-SV": str(ts_val),
                    "X-Unity-Version": GEN_UVER,
                }

            async def _do_major_register() -> Tuple[int, str]:
                nonlocal name, last_err
                st_mr = 0
                mr_err = ""
                for _ in range(3):
                    mr_ts = int(datetime.now(timezone.utc).timestamp())
                    hdrs_mr = _make_act_headers(mr_ts)
                    reg_fields = {
                        1: name,
                        2: access_token,
                        3: open_id,
                        5: 102000007,
                        6: 4,
                        7: 1,
                        13: 1,
                        14: _encode_f14(open_id),
                        15: lang,
                        16: 2,
                        20: act_ver,
                        21: 1,
                        22: mr_f22,
                    }
                    try:
                        async with session.post(
                            f"{login_base}/MajorRegister",
                            headers={**hdrs_mr, "Authorization": f"Bearer {access_token}"},
                            data=aes_encrypt_ob56(build_proto(reg_fields)),
                            proxy=used_proxy,
                            timeout=REQ_TIMEOUT,
                        ) as mr:
                            mr_buf = await mr.read()
                            st_mr = mr.status
                            mr_dec = _decode_err_body(mr_buf)
                            if 200 <= mr.status < 300 and "DIRTY" not in mr_dec.upper():
                                mr_done_hosts.add(login_base)
                                return st_mr, "OK"
                            mr_err = mr_dec
                            last_err = f"MajReg {mr.status} {mr_dec}".strip()
                            if mr.status in (403, 429, 503):
                                return st_mr, mr_err
                    except Exception as e:
                        st_mr = 0
                        mr_err = type(e).__name__
                        last_err = f"MajReg {mr_err}"
                        return st_mr, mr_err
                    name = f"KAJOL{_rand_digits(4)}"
                return st_mr, mr_err

            if login_base in mr_done_hosts:
                mr_status, mr_err = 200, "OK"
            else:
                mr_status, mr_err = await _do_major_register()

            if mr_status == 0:
                return None, f"MajReg {mr_err}".strip()
            if mr_status in (403, 429):
                if used_proxy is None:
                    _DIRECT_PACE_PENALTY = min(1.50, _DIRECT_PACE_PENALTY + 0.25)
                return None, f"MajReg {mr_status} {mr_err}".strip()
            if mr_status == 503:
                await asyncio.sleep(0.35)
                continue
            if not (200 <= mr_status < 300):
                last_err = f"MajReg {mr_status} {mr_err}".strip()
                continue

            await asyncio.sleep(0.25)

            ml1_buf = b""
            st_ml1 = 0
            act_headers: Dict[str, str] = {}
            for ml_try in range(3):
                sync_ts = int(datetime.now(timezone.utc).timestamp())
                sync_str = datetime.fromtimestamp(sync_ts + tz_offset, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                act_headers = _make_act_headers(sync_ts)
                login_fields = build_ob56_login_fields(
                    dev_uuid, stable_ip, reg_upper, sync_str, open_id, access_token,
                    ver=act_ver, ver_code=act_ver_code, variant=variant,
                    vercfg_sign=live_sign, for_get_login=False, model=model,
                )
                login_payload = aes_encrypt_ob56(build_proto(login_fields))
                try:
                    async with session.post(
                        f"{login_base}/MajorLogin",
                        headers=act_headers,
                        data=login_payload,
                        proxy=used_proxy,
                        timeout=REQ_TIMEOUT,
                    ) as ml1:
                        ml1_buf = await ml1.read()
                        st_ml1 = ml1.status
                except Exception as e:
                    last_err = f"MajLogin {type(e).__name__}"
                    st_ml1 = 0
                    break
                if st_ml1 == 404:
                    if ml_try == 0:
                        await asyncio.sleep(0.45)
                        continue
                    if ml_try == 1:
                        mr_done_hosts.discard(login_base)
                        name = f"KAJOL{_rand_digits(5)}"
                        mr_status, mr_err = await _do_major_register()
                        await asyncio.sleep(0.55)
                        continue
                if st_ml1 == 503 and ml_try < 2:
                    await asyncio.sleep(random.uniform(0.35, 0.60))
                    continue
                break

            if st_ml1 == 0:
                return None, last_err
            if _is_ban_indicator(ml1_buf) or st_ml1 in (403, 429):
                if used_proxy is None:
                    _DIRECT_PACE_PENALTY = min(1.50, _DIRECT_PACE_PENALTY + 0.25)
                return None, f"MajLogin {st_ml1} BANNED/RL"
            if st_ml1 != 200:
                ml_dec = _decode_err_body(ml1_buf)
                detail = ml_dec or ("NOT_SYNCED" if st_ml1 == 404 else f"HTTP_{st_ml1}")
                last_err = f"MajLogin {st_ml1} (MR:{mr_status}) {detail}".strip()
                continue

            t1 = parse_proto_response(ml1_buf)
            r1_raw = _parse_proto_raw_bytes(ml1_buf)
            jwt_token = t1.get(8) if isinstance(t1.get(8), str) else ""
            if not jwt_token:
                jwt_token = _extract_jwt_fallback(ml1_buf)
            if not jwt_token:
                last_err = "MajLogin No JWT"
                continue

            final_tree = t1
            raw_srv = t1.get(10) if isinstance(t1.get(10), str) else ""
            ml_city = t1.get(19) if isinstance(t1.get(19), str) else ""
            ml_state = t1.get(20) if isinstance(t1.get(20), str) else ""
            account_id = _extract_account_id_from_jwt(jwt_token) or _valid_numeric_id(t1.get(1))
            aes_buf, iv_buf = _extract_aes_key_iv(r1_raw)
            server_time = t1.get(21) if isinstance(t1.get(21), int) else int(time.time())

            jwt_meta1 = _decode_jwt_payload(jwt_token)
            lock_reg1 = _normalize_region(jwt_meta1.get("lock_region"))
            has_valid_srv = bool(raw_srv and raw_srv.startswith("http"))
            if is_ind:
                need_choose = (not has_valid_srv) or (not _is_ind_server(raw_srv)) or (lock_reg1 != "IND")
            else:
                need_choose = (not has_valid_srv) or (bool(lock_reg1) and lock_reg1 != reg_upper)

            if need_choose:
                region_code = "RU" if reg_upper == "CIS" else reg_upper
                try:
                    async with session.post(
                        f"{login_base}/ChooseRegion",
                        headers={**act_headers, "Authorization": f"Bearer {jwt_token}"},
                        data=aes_encrypt_ob56(build_proto({1: region_code})),
                        proxy=used_proxy,
                        timeout=REQ_TIMEOUT,
                    ) as cr:
                        await cr.read()
                except Exception:
                    pass
                await asyncio.sleep(0.22)
                sync_ts2 = int(datetime.now(timezone.utc).timestamp())
                sync_str2 = datetime.fromtimestamp(sync_ts2 + tz_offset, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                act_headers = _make_act_headers(sync_ts2)
                login_payload = aes_encrypt_ob56(build_proto(build_ob56_login_fields(
                    dev_uuid, stable_ip, reg_upper, sync_str2, open_id, access_token,
                    ver=act_ver, ver_code=act_ver_code, variant=variant,
                    vercfg_sign=live_sign, for_get_login=False, model=model,
                )))
                try:
                    async with session.post(
                        f"{login_base}/MajorLogin",
                        headers=act_headers,
                        data=login_payload,
                        proxy=used_proxy,
                        timeout=REQ_TIMEOUT,
                    ) as ml2:
                        ml2_buf = await ml2.read()
                    if _is_ban_indicator(ml2_buf):
                        return None, "Login2 BANNED"
                    t2 = parse_proto_response(ml2_buf)
                    r2_raw = _parse_proto_raw_bytes(ml2_buf)
                    jt2 = t2.get(8) if isinstance(t2.get(8), str) else _extract_jwt_fallback(ml2_buf)
                    if jt2:
                        jwt_token = jt2
                        final_tree = t2
                    if isinstance(t2.get(10), str) and t2[10]:
                        raw_srv = t2[10]
                    if isinstance(t2.get(19), str) and t2[19]:
                        ml_city = t2[19]
                    if isinstance(t2.get(20), str) and t2[20]:
                        ml_state = t2[20]
                    account_id = _extract_account_id_from_jwt(jwt_token) or _valid_numeric_id(t2.get(1)) or account_id
                    pair2 = _extract_aes_key_iv(r2_raw)
                    if pair2[0]:
                        aes_buf = pair2[0]
                    if pair2[1]:
                        iv_buf = pair2[1]
                    if isinstance(t2.get(21), int):
                        server_time = t2[21]
                except Exception as e:
                    last_err = f"Login2 {type(e).__name__}"
                    continue

            if not account_id:
                last_err = "No account_id"
                continue

            actual_region = _detect_actual_region(jwt_token, raw_srv, final_tree) or reg_upper
            if is_ind and actual_region != "IND":
                return None, f"Got {actual_region} (Need IND Proxy)"
            if reg_upper == "BD" and actual_region in ("BR", "US", "NA", "SAC"):
                # Garena put this guest in another region (decided by the generating IP);
                # a guild from BD can not be joined from there, so do not use the account.
                return None, f"Got {actual_region} (Need BD)"

            _WIN_VARIANT[reg_upper] = variant
            _WIN_LOGIN_HOST[reg_upper] = login_base

            client_candidates: List[str] = []
            if raw_srv:
                norm_srv = (raw_srv if raw_srv.startswith("http") else f"https://{raw_srv}").rstrip("/")
                if (not is_ind) or _is_ind_server(norm_srv):
                    client_candidates.append(norm_srv)
            for c_url in CLIENTBP_SERVERS.get(actual_region, CLIENTBP_SERVERS["DEFAULT"]):
                if c_url not in client_candidates:
                    client_candidates.append(c_url)

            primary_srv = client_candidates[0]
            gld_ts = int(datetime.now(timezone.utc).timestamp())
            gld_str = datetime.fromtimestamp(gld_ts + tz_offset, timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
            gld_payload = aes_encrypt_ob56(build_proto(build_ob56_login_fields(
                dev_uuid, stable_ip, actual_region, gld_str, open_id, access_token,
                ver=act_ver, ver_code=act_ver_code, variant=variant,
                vercfg_sign=live_sign, for_get_login=True,
                city=ml_city, state=ml_state, model=model,
            )))

            async def _fetch_gld() -> Tuple[str, Dict[int, Any]]:
                for c_url in client_candidates:
                    c_host = re.sub(r"^https?://", "", c_url).split("/")[0]
                    try:
                        async with session.post(
                            f"{c_url}/GetLoginData",
                            headers={**act_headers, "Host": c_host, "X-GA-SV": str(gld_ts), "Authorization": f"Bearer {jwt_token}"},
                            data=gld_payload,
                            proxy=used_proxy,
                            timeout=POST_ACT_TIMEOUT,
                        ) as gld:
                            if gld.status == 200:
                                return c_url, parse_proto_response(await gld.read())
                    except Exception:
                        continue
                return primary_srv, {}

            (srv_url, gtree), onboard = await asyncio.gather(
                _fetch_gld(),
                _apply_newbie_onboarding(session, jwt_token, primary_srv, act_rel, used_proxy),
            )

            level = 1
            exp = 0
            likes = 0
            real_nickname = name
            func_addrs = "202.81.106.63:39698"
            info_addrs = "202.81.106.105:39800"
            if gtree:
                if isinstance(gtree.get(4), str) and gtree[4]:
                    real_nickname = gtree[4]
                if isinstance(gtree.get(6), int):
                    level = gtree[6]
                if isinstance(gtree.get(7), int):
                    exp = gtree[7]
                if isinstance(gtree.get(8), int):
                    likes = gtree[8]
                if isinstance(gtree.get(14), str) and ":" in gtree[14]:
                    func_addrs = gtree[14]
                if isinstance(gtree.get(32), str) and ":" in gtree[32]:
                    info_addrs = gtree[32]

            elapsed_one = round(time.perf_counter() - t0, 1)

            return {
                "name": real_nickname,
                "region": actual_region,
                "uid": int(uid) if str(uid).isdigit() else uid,
                "password": password,
                "account_id": str(account_id),
                "level": level,
                "exp": exp,
                "likes": likes,
                "gen_release_version": GEN_RELEASE_VER,
                "act_release_version": act_rel,
                "server_url": srv_url,
                "functional_addrs": func_addrs,
                "informational_addrs": info_addrs,
                "server_time": int(server_time),
                "aes_ak": aes_buf.hex() if aes_buf else OB56_AES_KEY.hex(),
                "iv_i": iv_buf.hex() if iv_buf else OB56_AES_IV.hex(),
                "open_id": open_id,
                "access_token": access_token,
                "jwt_token": jwt_token,
                "roles_ok": onboard["roles_ok"],
                "banner_ok": onboard["banner_ok"],
                "proxy_used": used_proxy or "DIRECT",
                "elapsed_sec": elapsed_one,
                "date_created": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }, "OK"

    return None, last_err


def _print_run_header(
    w: int,
    region: str,
    proxy_cnt: int,
    active_proxies: int,
    req_per_proxy: int,
    direct_threads: int,
) -> None:
    _clear_screen()
    if proxy_cnt > 0:
        total_conc = active_proxies * req_per_proxy
        mode_lbl = f"{C_GRN}PX:{active_proxies}x{req_per_proxy} ({total_conc} REQ){C_RST}"
    else:
        mode_lbl = f"{C_CYN}DIRECT ({direct_threads}T){C_RST}"
    print(_box_top(w, C_GRN))
    _print_banner(w, C_GRN)
    print(_box_mid(w, C_GRN))
    print(_box_row(
        f"{C_YLW}✦{C_RST} {C_WHT}CREATE {C_GRN}+ {C_WHT}ACTIVATOR{C_RST} {C_YLW}✦{C_RST}  {C_DIM}│{C_RST}  {C_CYN}{region}{C_RST}  {C_DIM}│{C_RST}  {mode_lbl}",
        w,
        C_GRN,
        align="center",
    ))
    print(_box_mid(w, C_GRN))


def _print_account_line(w: int, idx: int, acc: Dict[str, Any]) -> None:
    nick = str(acc.get("name") or "KAJOL")[:12]
    aid = str(acc.get("account_id") or acc.get("uid"))[:12]
    reg = str(acc.get("region") or "BD")[:3]
    lv = int(acc.get("level") or 1)
    sec = float(acc.get("elapsed_sec") or 0.0)
    if w >= 70:
        line = (
            f"{C_GRN}✓{C_RST} {C_DIM}#{idx:02d}{C_RST} "
            f"{C_CYN}{reg:<3}{C_RST} {C_GRN}OK{C_RST} "
            f"{C_DIM}│{C_RST} {C_WHT}{nick:<11}{C_RST} "
            f"{C_DIM}│{C_RST} {C_YLW}{aid:<11}{C_RST} "
            f"{C_DIM}│{C_RST} {C_GRN}Lv{lv}{C_RST} {C_DIM}{sec:.1f}s{C_RST}"
        )
    elif w >= 54:
        line = (
            f"{C_GRN}✓{C_RST} {C_DIM}#{idx:02d}{C_RST} "
            f"{C_CYN}{reg:<3}{C_RST} "
            f"{C_DIM}│{C_RST} {C_WHT}{nick[:10]:<10}{C_RST} "
            f"{C_DIM}│{C_RST} {C_YLW}{aid:<11}{C_RST}"
        )
    else:
        line = (
            f"{C_GRN}✓{C_RST} #{idx:02d} {C_CYN}{reg:<3}{C_RST} "
            f"{C_WHT}{nick[:9]:<9}{C_RST} {C_YLW}{aid[:11]}{C_RST}"
        )
    with _UI_LOCK:
        sys.stdout.write("\r\033[2K")
        print(_box_row(line, w, C_GRN), flush=True)


def _render_live_bar(
    w: int,
    created_cnt: int,
    active_cnt: int,
    total: int,
    fail_cnt: int,
    last_err: str,
    start_t: float,
    proxy_pool: Optional[ProxyBatchPool] = None,
    force: bool = False,
) -> None:
    global _LAST_UI_AT
    now = time.perf_counter()
    if not force and (now - _LAST_UI_AT) < 0.12:
        return
    _LAST_UI_AT = now
    elapsed = max(0.1, now - start_t)
    speed = active_cnt / elapsed
    bar_len = 12 if w >= 66 else 8
    filled = int(bar_len * active_cnt / total) if total > 0 else 0
    bar = "█" * filled + "░" * (bar_len - filled)
    pct = int(100 * active_cnt / total) if total > 0 else 0
    px_part = f" {C_MAG}PX:{proxy_pool.remaining}/{proxy_pool.total}{C_RST}" if proxy_pool is not None else ""
    err_hint = f":{last_err[:16]}" if (fail_cnt > 0 and last_err and active_cnt == 0) else ""
    fail_part = f" {C_RED}ERR:{fail_cnt}{err_hint}{C_RST}" if fail_cnt > 0 else ""
    if w >= 62:
        status = (
            f" {C_GRN}[{bar}]{C_RST} {C_WHT}{pct:3d}%{C_RST} "
            f"{C_CYN}CR:{created_cnt}{C_RST} "
            f"{C_GRN}OK:{active_cnt}/{total}{C_RST}"
            f"{px_part}{fail_part} {C_YLW}{speed:.1f}/s{C_RST} {C_DIM}{elapsed:.1f}s{C_RST}"
        )
    else:
        status = (
            f" {C_GRN}[{bar}]{C_RST} {active_cnt}/{total}"
            f"{px_part}{fail_part} {C_YLW}{speed:.1f}/s{C_RST}"
        )
    with _UI_LOCK:
        sys.stdout.write(f"\r\033[2K{status}")
        sys.stdout.flush()


async def auto_generate_accounts(
    count: int = 4,
    region: str = "BD",
    name_prefix: str = "KAJOL",
    threads: int = DEFAULT_DIRECT_THREADS,
    active_proxies: int = DEFAULT_ACTIVE_PROXIES,
    req_per_proxy: int = DEFAULT_REQ_PER_PROXY,
    max_rounds: Optional[int] = None,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> List[Dict[str, Any]]:
    global _PROXIES
    reg = _normalize_region(region) or str(region or "BD").upper()
    _PROXIES = load_proxies()

    if _PROXIES:
        eff_slots = max(1, min(int(active_proxies or DEFAULT_ACTIVE_PROXIES), MAX_ACTIVE_PROXIES, len(_PROXIES)))
        eff_rpp = max(1, min(int(req_per_proxy or DEFAULT_REQ_PER_PROXY), MAX_REQ_PER_PROXY))
        proxy_pool: Optional[ProxyBatchPool] = ProxyBatchPool(_PROXIES)
        total_concurrent = eff_slots * eff_rpp
        eff_direct = 0
    else:
        eff_slots = 0
        eff_rpp = 0
        proxy_pool = None
        eff_direct = max(1, min(int(threads or DEFAULT_DIRECT_THREADS), MAX_DIRECT_THREADS, max(count, 1)))
        total_concurrent = eff_direct

    created_accounts: List[Dict[str, Any]] = []
    loop = asyncio.get_running_loop()

    w = _term_width()
    _print_run_header(w, reg, len(_PROXIES), eff_slots, eff_rpp, eff_direct)

    ssl_ctx = ssl.create_default_context()
    ssl_ctx.check_hostname = False
    ssl_ctx.verify_mode = ssl.CERT_NONE
    conn = aiohttp.TCPConnector(
        family=socket.AF_INET,
        ssl=ssl_ctx,
        limit=max(64, total_concurrent * 4),
        limit_per_host=max(32, total_concurrent * 3),
        ttl_dns_cache=600,
        keepalive_timeout=60,
        force_close=False,
    )

    max_attempts = (
        (max_rounds * count)
        if (max_rounds and max_rounds > 0)
        else max(count * 8, len(_PROXIES) * max(1, eff_rpp), 24)
    )
    state = {
        "created_raw": 0,
        "activated": 0,
        "failed": 0,
        "attempts": 0,
        "in_flight": 0,
        "last_err": "",
        "proxies_exhausted": False,
    }
    state_lock = asyncio.Lock()
    stop_evt = asyncio.Event()
    start_t = time.perf_counter()

    def _on_created(_uid: str) -> None:
        state["created_raw"] += 1
        _render_live_bar(w, state["created_raw"], state["activated"], count, state["failed"], state["last_err"], start_t, proxy_pool)

    _render_live_bar(w, 0, 0, count, 0, "", start_t, proxy_pool, force=True)

    try:
        async with aiohttp.ClientSession(connector=conn, timeout=REQ_TIMEOUT) as session:
            live_vc = await _fetch_live_vercfg(session, reg)

            if proxy_pool is not None:
                async def _proxy_slot_worker() -> None:
                    while not stop_evt.is_set():
                        async with state_lock:
                            if state["activated"] >= count:
                                stop_evt.set()
                                return
                            if state["attempts"] >= max_attempts:
                                stop_evt.set()
                                return
                            needed = count - (state["activated"] + state["in_flight"])
                            if needed <= 0:
                                batch_n = 0
                            else:
                                batch_n = min(eff_rpp, needed)
                                state["attempts"] += batch_n
                                state["in_flight"] += batch_n

                        if batch_n == 0:
                            await asyncio.sleep(0.08)
                            continue

                        p_idx, p_url = await proxy_pool.take_next()
                        if p_idx < 0 or not p_url:
                            async with state_lock:
                                state["attempts"] = max(0, state["attempts"] - batch_n)
                                state["in_flight"] = max(0, state["in_flight"] - batch_n)
                                state["proxies_exhausted"] = True
                                state["last_err"] = "All proxies used"
                            return

                        batch_tasks = [
                            asyncio.create_task(
                                generate_and_activate_one(
                                    session=session,
                                    region=reg,
                                    name_prefix=name_prefix,
                                    used_proxy=p_url,
                                    live_vc=live_vc,
                                    on_created=_on_created,
                                )
                            )
                            for _ in range(batch_n)
                        ]
                        finished_n = 0
                        try:
                            for fut in asyncio.as_completed(batch_tasks):
                                try:
                                    acc_obj, reason = await fut
                                except Exception as e:
                                    acc_obj, reason = None, type(e).__name__
                                finished_n += 1
                                async with state_lock:
                                    state["in_flight"] = max(0, state["in_flight"] - 1)
                                    if acc_obj and state["activated"] < count:
                                        state["activated"] += 1
                                        idx = state["activated"]
                                        created_accounts.append(acc_obj)
                                        if state["activated"] >= count:
                                            stop_evt.set()
                                    elif acc_obj:
                                        idx = 0
                                    else:
                                        idx = -1
                                        state["failed"] += 1
                                        state["last_err"] = reason

                                if idx > 0 and acc_obj:
                                    await loop.run_in_executor(_IO_EXECUTOR, save_account, acc_obj)
                                    _print_account_line(w, idx, acc_obj)
                                    if progress_cb:
                                        progress_cb(idx, count, str(acc_obj.get('name', '')))

                                _render_live_bar(
                                    w,
                                    state["created_raw"],
                                    state["activated"],
                                    count,
                                    state["failed"],
                                    state["last_err"],
                                    start_t,
                                    proxy_pool,
                                )
                                if stop_evt.is_set():
                                    break
                        finally:
                            pending_tasks = [t for t in batch_tasks if not t.done()]
                            if pending_tasks:
                                for pt in pending_tasks:
                                    pt.cancel()
                                await asyncio.gather(*pending_tasks, return_exceptions=True)
                            leftover = batch_n - finished_n
                            if leftover > 0:
                                async with state_lock:
                                    state["in_flight"] = max(0, state["in_flight"] - leftover)
                            await proxy_pool.mark_retired()
                            _render_live_bar(
                                w,
                                state["created_raw"],
                                state["activated"],
                                count,
                                state["failed"],
                                state["last_err"],
                                start_t,
                                proxy_pool,
                            )

                await asyncio.gather(*(_proxy_slot_worker() for _ in range(eff_slots)))
            else:
                async def _direct_worker(rank: int) -> None:
                    if rank > 0:
                        await asyncio.sleep(rank * 0.35)
                    while not stop_evt.is_set():
                        async with state_lock:
                            if state["activated"] >= count:
                                stop_evt.set()
                                return
                            if state["attempts"] >= max_attempts:
                                stop_evt.set()
                                return
                            if state["activated"] + state["in_flight"] >= count:
                                wait_turn = True
                            else:
                                wait_turn = False
                                state["attempts"] += 1
                                state["in_flight"] += 1
                        if wait_turn:
                            await asyncio.sleep(0.08)
                            continue

                        try:
                            acc_obj, reason = await generate_and_activate_one(
                                session=session,
                                region=reg,
                                name_prefix=name_prefix,
                                used_proxy=None,
                                live_vc=live_vc,
                                on_created=_on_created,
                            )
                        except Exception as e:
                            acc_obj, reason = None, type(e).__name__

                        async with state_lock:
                            state["in_flight"] = max(0, state["in_flight"] - 1)
                            if acc_obj and state["activated"] < count:
                                state["activated"] += 1
                                idx = state["activated"]
                                created_accounts.append(acc_obj)
                                if state["activated"] >= count:
                                    stop_evt.set()
                            elif acc_obj:
                                idx = 0
                            else:
                                idx = -1
                                state["failed"] += 1
                                state["last_err"] = reason

                        if idx > 0 and acc_obj:
                            await loop.run_in_executor(_IO_EXECUTOR, save_account, acc_obj)
                            _print_account_line(w, idx, acc_obj)
                            if progress_cb:
                                progress_cb(idx, count, str(acc_obj.get('name', '')))
                        elif idx == -1 and ("429" in state["last_err"] or "1006" in state["last_err"]):
                            await asyncio.sleep(1.2)

                        _render_live_bar(
                            w,
                            state["created_raw"],
                            state["activated"],
                            count,
                            state["failed"],
                            state["last_err"],
                            start_t,
                            None,
                        )

                await asyncio.gather(*(_direct_worker(i) for i in range(eff_direct)))
    finally:
        await loop.run_in_executor(_IO_EXECUTOR, flush_storage)

    elapsed = round(time.perf_counter() - start_t, 1)
    speed_avg = round(len(created_accounts) / max(0.1, elapsed), 2)
    saved_txt = "Account_ind.txt" if reg == "IND" else "Account_bd.txt"
    with _UI_LOCK:
        sys.stdout.write("\r\033[2K")
        bc = C_GRN if created_accounts else C_RED
        print(_box_mid(w, bc))
        if created_accounts:
            px_done = f"  {C_DIM}│{C_RST}  {C_MAG}USED PX:{proxy_pool.retired_count}/{proxy_pool.total}{C_RST}" if proxy_pool is not None else ""
            summary = (
                f"{C_YLW}✦{C_RST} {C_GRN}CREATE + ACTIVATOR DONE{C_RST} {C_YLW}✦{C_RST}  {C_DIM}│{C_RST}  "
                f"{C_WHT}{len(created_accounts)}/{count}{C_RST}  {C_DIM}│{C_RST}  "
                f"{C_YLW}{speed_avg}/s{C_RST}{px_done}  {C_DIM}│{C_RST}  {C_CYN}{elapsed}s{C_RST}"
            )
            print(_box_row(summary, w, bc, align="center"))
            if state["proxies_exhausted"] and len(created_accounts) < count:
                print(_box_row(f"{C_YLW}All proxies used ({proxy_pool.retired_count}/{proxy_pool.total}){C_RST}", w, bc, align="center"))
            print(_box_row(f"{C_DIM}Saved:{C_RST} {C_GRN}{saved_txt}, accounts.json & accounts.txt{C_RST}", w, bc, align="center"))
        else:
            err_txt = state["last_err"] or "Failed"
            print(_box_row(f"{C_RED}FAILED: {err_txt}{C_RST}", w, bc, align="center"))
        print(_box_bot(w, bc))
        print("", flush=True)

    return created_accounts


async def interactive_gen() -> List[Dict[str, Any]]:
    loop = asyncio.get_running_loop()

    async def _ask(prompt: str) -> str:
        return (await loop.run_in_executor(None, input, prompt)).strip()

    w = _term_width()
    px_cnt = len(load_proxies())
    px_lbl = f"{C_GRN}{px_cnt} Proxies ({DEFAULT_ACTIVE_PROXIES}x{DEFAULT_REQ_PER_PROXY}){C_RST}" if px_cnt > 0 else f"{C_CYN}DIRECT{C_RST}"

    _clear_screen()
    print(_box_top(w, C_GRN))
    _print_banner(w, C_GRN)
    print(_box_mid(w, C_GRN))
    print(_box_row(
        f"{C_YLW}✦{C_RST} {C_WHT}CREATE {C_GRN}+ {C_WHT}ACTIVATOR{C_RST} {C_YLW}✦{C_RST}  {C_DIM}│{C_RST}  {C_YLW}{GEN_RELEASE_VER}{C_RST}  {C_DIM}│{C_RST}  {px_lbl}",
        w,
        C_GRN,
        align="center",
    ))
    print(_box_mid(w, C_GRN))

    cols_per_row = 3 if w >= 66 else 2
    for i in range(0, len(REGION_LABELS), cols_per_row):
        chunks = []
        for j in range(cols_per_row):
            idx = i + j
            if idx >= len(REGION_LABELS):
                break
            code_r, label_r = REGION_LABELS[idx]
            col_c = C_GRN if j == 0 else (C_CYN if j == 1 else C_MAG)
            chunks.append(f"{col_c}[{idx + 1:>2}]{C_RST} {C_WHT}{code_r:<3}{C_RST} {C_DIM}{label_r[:9]:<9}{C_RST}")
        print(_box_row("  ".join(chunks), w, C_GRN, align="center"))

    print(_box_bot(w, C_GRN))

    r_in = (await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Region{C_RST} {C_DIM}[1 = BD]{C_RST}: ")).upper()
    region = "BD"
    if r_in.isdigit() and 1 <= int(r_in) <= len(REGION_LABELS):
        region = REGION_LABELS[int(r_in) - 1][0]
    elif r_in in REGION_LANG:
        region = r_in

    c_in = await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Count{C_RST} {C_DIM}[16]{C_RST}: ")
    count = int(c_in) if c_in.isdigit() and int(c_in) > 0 else 16

    active_proxies = DEFAULT_ACTIVE_PROXIES
    req_per_proxy = DEFAULT_REQ_PER_PROXY
    threads = DEFAULT_DIRECT_THREADS

    if px_cnt > 0:
        ap_in = await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Active Proxies{C_RST} {C_DIM}[{DEFAULT_ACTIVE_PROXIES}]{C_RST}: ")
        if ap_in.isdigit() and int(ap_in) > 0:
            active_proxies = max(1, min(int(ap_in), MAX_ACTIVE_PROXIES))

        rp_in = await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Req/Proxy (Burst){C_RST} {C_DIM}[{DEFAULT_REQ_PER_PROXY}]{C_RST}: ")
        if rp_in.isdigit() and int(rp_in) > 0:
            req_per_proxy = max(1, min(int(rp_in), MAX_REQ_PER_PROXY))
    else:
        t_in = await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Threads{C_RST} {C_DIM}[{DEFAULT_DIRECT_THREADS}]{C_RST}: ")
        if t_in.isdigit() and int(t_in) > 0:
            threads = max(1, min(int(t_in), MAX_DIRECT_THREADS))

    p_in = await _ask(f" {C_GRN}╰─➤{C_RST} {C_WHT}Prefix{C_RST} {C_DIM}[KAJOL]{C_RST}: ")
    prefix = p_in.upper() if p_in else "KAJOL"

    return await auto_generate_accounts(
        count=count,
        region=region,
        name_prefix=prefix,
        threads=threads,
        active_proxies=active_proxies,
        req_per_proxy=req_per_proxy,
    )


if __name__ == "__main__":
    try:
        asyncio.run(interactive_gen())
    except KeyboardInterrupt:
        flush_storage()
        print(f"\n{C_RED}Stopped.{C_RST}")
