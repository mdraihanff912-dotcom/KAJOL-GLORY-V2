"""KAJOL GLORY: access keys and the Telegram key-shop bot.

Storage is plain JSON next to app.py (same as users.json). Keys are created by
the Telegram bot (bought with referral points) and activated on the website.
The bot token is read from TELEGRAM_BOT_TOKEN and is never stored in the repo.
"""
import asyncio
import json
import os
import random
import re
import string
import time
from typing import Optional

import httpx

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
KEYS_FILE = os.path.join(CURRENT_DIR, "keys.json")
TG_USERS_FILE = os.path.join(CURRENT_DIR, "tg_users.json")
TG_SETTINGS_FILE = os.path.join(CURRENT_DIR, "tg_settings.json")

STARTING_BALANCE = 4  # points a brand-new key account starts with
DURATIONS = {"30M": 1800}
BOT_USERNAME = os.environ.get("TELEGRAM_BOT_USERNAME", "KAJOL_GUILD_GLORY_BOT").lstrip("@")
DEFAULT_SITE_URL = os.environ.get("SITE_URL", "https://kajol-glory.up.railway.app")


def _load(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _save(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


# ---------------- settings ----------------
def norm_channel(c):
    """A force-join channel: {chat: @username or -100 id, link: optional join link, title: label}."""
    if isinstance(c, dict):
        chat = str(c.get("chat") or "").strip()
        link = str(c.get("link") or "").strip()
        title = str(c.get("title") or "").strip()
    else:
        chat, link, title = str(c).strip(), "", ""
    if not chat:
        return None
    if chat.startswith("https://t.me/") and not chat.startswith("https://t.me/+"):
        chat = "@" + chat.split("/")[-1]
    return {"chat": chat, "link": link, "title": title}


def load_settings() -> dict:
    s = {"channels": [], "prices": {"30M": 5},
         "refer_points": 1, "site_url": DEFAULT_SITE_URL}
    d = _load(TG_SETTINGS_FILE, {})
    if isinstance(d.get("channels"), list):
        seen = set()
        for c in d["channels"]:
            n = norm_channel(c)
            if n and n["chat"] not in seen:
                seen.add(n["chat"])
                s["channels"].append(n)
    for k in DURATIONS:
        try:
            if k in (d.get("prices") or {}):
                s["prices"][k] = max(0, int(d["prices"][k]))
        except Exception:
            pass
    try:
        s["refer_points"] = max(0, int(d.get("refer_points", s["refer_points"])))
    except Exception:
        pass
    if str(d.get("site_url") or "").strip():
        s["site_url"] = str(d["site_url"]).strip()
    return s


def save_settings(s: dict):
    raw = _load(TG_SETTINGS_FILE, {})
    out = dict(s)
    if raw.get("bot_token"):
        out["bot_token"] = raw["bot_token"]  # never drop the saved token
    _save(TG_SETTINGS_FILE, out)


def get_token() -> str:
    """Token set in the admin panel wins; TELEGRAM_BOT_TOKEN is the fallback."""
    t = str(_load(TG_SETTINGS_FILE, {}).get("bot_token") or "").strip()
    return t or os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()


def token_source() -> str:
    if str(_load(TG_SETTINGS_FILE, {}).get("bot_token") or "").strip():
        return "admin"
    return "env" if os.environ.get("TELEGRAM_BOT_TOKEN", "").strip() else ""


async def check_token(token: str):
    """Returns the bot username if Telegram accepts the token, else None."""
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.get(f"https://api.telegram.org/bot{token}/getMe")
        d = r.json()
        return (d.get("result") or {}).get("username") if d.get("ok") else None
    except Exception:
        return None


async def set_token(token: str):
    """Validates, saves and restarts the bot. Returns (ok, error_or_username)."""
    token = token.strip()
    if not token:
        raw = _load(TG_SETTINGS_FILE, {})
        raw.pop("bot_token", None)
        _save(TG_SETTINGS_FILE, raw)
        restart_bot()
        return True, ""
    name = await check_token(token)
    if not name:
        return False, "Telegram rejected this token"
    raw = _load(TG_SETTINGS_FILE, {})
    raw["bot_token"] = token
    _save(TG_SETTINGS_FILE, raw)
    restart_bot()
    return True, name


_bot_task = None
_bot_name = None


def bot_status() -> dict:
    running = bool(_bot_task and not _bot_task.done() and _bot_name)
    return {"running": running, "username": _bot_name if running else None,
            "token_source": token_source()}


def stop_bot():
    global _bot_task, _bot_name
    if _bot_task and not _bot_task.done():
        _bot_task.cancel()
    _bot_task = None
    _bot_name = None


def restart_bot():
    global _bot_task
    if _bot_task and not _bot_task.done():
        _bot_task.cancel()
    _bot_task = asyncio.create_task(run_bot())
    _bot_task.add_done_callback(_on_bot_done)


# ---------------- keys ----------------
def load_keys() -> dict:
    return _load(KEYS_FILE, {})


def save_keys(keys: dict):
    _save(KEYS_FILE, keys)


def generate_key(owner_tg: int, label: str) -> str:
    keys = load_keys()
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "KAJOL-" + "".join(random.SystemRandom().choice(alphabet) for _ in range(4))
        if code not in keys:
            break
    keys[code] = {"duration": DURATIONS[label], "label": label, "owner_tg": owner_tg,
                  "created": time.time(), "activated_by": None, "activated_at": None, "expires_at": None}
    save_keys(keys)
    return code


def key_is_expired(rec: dict, now: Optional[float] = None) -> bool:
    return bool(rec.get("expires_at")) and (now or time.time()) >= rec["expires_at"]


def verify_or_activate(code: str, username: str):
    """Returns (ok, error, expires_at). First use starts the countdown."""
    code = str(code or "").strip().upper()
    keys = load_keys()
    rec = keys.get(code)
    if not rec:
        return False, "Invalid key", None
    if rec.get("activated_by") and rec["activated_by"] != username:
        return False, "This key is already used by another account", None
    if key_is_expired(rec):
        return False, "This key has expired", None
    if not rec.get("activated_by"):
        rec["activated_by"] = username
        rec["activated_at"] = time.time()
        rec["expires_at"] = rec["activated_at"] + rec["duration"]
        save_keys(keys)
    return True, "", rec["expires_at"]


def sweep_expired(on_expire) -> None:
    """Calls on_expire(username, code) once for each newly expired activated key."""
    keys = load_keys()
    changed = False
    for code, rec in keys.items():
        if rec.get("activated_by") and key_is_expired(rec) and not rec.get("expired_handled"):
            rec["expired_handled"] = True
            changed = True
            try:
                on_expire(rec["activated_by"], code)
            except Exception:
                pass
    if changed:
        save_keys(keys)


# ---------------- telegram bot ----------------
class TgApi:
    def __init__(self, token: str):
        self.base = f"https://api.telegram.org/bot{token}/"
        self.http = httpx.AsyncClient(timeout=40)

    async def call(self, method: str, **params):
        try:
            r = await self.http.post(self.base + method, json=params)
            return r.json()
        except Exception as e:
            return {"ok": False, "network": True, "description": f"{type(e).__name__}: {e}"}

    async def send(self, chat_id, text, markup=None):
        p = {"chat_id": chat_id, "text": text, "disable_web_page_preview": True}
        if markup:
            p["reply_markup"] = markup
        return await self.call("sendMessage", **p)


BTN_ADS = "📺 Ads To Key"
BTN_POINT, BTN_KEY, BTN_NEW, BTN_REFER = "💎 My Point", "🔑 My Key", "🆕 New Key", "🤝 Refer"
MENU = {"keyboard": [[{"text": BTN_POINT, "style": "primary"}, {"text": BTN_KEY, "style": "success"}],
                     [{"text": BTN_NEW, "style": "danger"}, {"text": BTN_REFER, "style": "primary"}],
                     [{"text": BTN_ADS, "style": "success"}]],
        "resize_keyboard": True}


# ---------------- ads to key (vplink.in) ----------------
VPLINK_API_KEY = os.environ.get("VPLINK_API_KEY", "7042492869677aa9a0a5b59c5245fd693ab95eea")
ADS_COUNT = int(os.environ.get("ADS_COUNT", "10"))
ADS_FILE = os.path.join(CURRENT_DIR, "tg_ads.json")
ADS_MIN_SECONDS = 10  # returning faster than this is treated as a bypass


async def make_ad_link(dest: str) -> Optional[str]:
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.get("https://vplink.in/api",
                            params={"api": VPLINK_API_KEY, "url": dest, "format": "json"})
        d = r.json()
        if d.get("status") == "success" and d.get("shortenedUrl"):
            return d["shortenedUrl"]
    except Exception:
        pass
    return None


def _ads_markup() -> dict:
    btns = [{"text": f"Ads {i}", "callback_data": f"ad:{i}", "style": "primary"} for i in range(1, ADS_COUNT + 1)]
    return {"inline_keyboard": [btns[i:i + 2] for i in range(0, len(btns), 2)]}


async def _ad_request(api, uid: int, chat_id, n: int):
    token = "".join(random.SystemRandom().choice(string.ascii_letters + string.digits) for _ in range(16))
    dest = f"https://t.me/{BOT_USERNAME}?start=unlock_{token}"
    link = await make_ad_link(dest)
    if not link:
        await api.send(chat_id, "❌ লিংক তৈরি করা যায়নি, একটু পরে আবার চেষ্টা করুন।")
        return
    ads = _load(ADS_FILE, {})
    now = time.time()
    ads = {t: v for t, v in ads.items() if now - v["created"] < 86400}
    ads[token] = {"uid": uid, "ad": n, "created": now}
    _save(ADS_FILE, ads)
    await api.send(chat_id, f"📺 Ads {n}\n\n1️⃣ নিচের বাটনে ক্লিক করে অ্যাড শেষ করুন\n"
                   "2️⃣ Unlock লিংকে গেলে আপনি অটোমেটিক বটে ফিরে আসবেন এবং নতুন Key পাবেন।",
                   {"inline_keyboard": [[{"text": "🔓 Unlock Key", "url": link, "style": "success"}]]})


async def _ad_unlock(api, uid: int, chat_id, token: str):
    ads = _load(ADS_FILE, {})
    rec = ads.get(token)
    if not rec or rec["uid"] != uid:
        await api.send(chat_id, "❌ এই Unlock লিংকটি বৈধ নয় বা আগেই ব্যবহার হয়েছে।", MENU)
        return
    if time.time() - rec["created"] < ADS_MIN_SECONDS:
        await api.send(chat_id, "⚠️ অ্যাড সম্পূর্ণ না করে স্কিপ করা হয়েছে। আবার চেষ্টা করুন।", MENU)
        return
    del ads[token]
    _save(ADS_FILE, ads)
    users = _load(TG_USERS_FILE, {})
    u = _tg_user(users, uid)
    code = generate_key(uid, "30M")
    u["last_key"] = code
    u["ads_unlocks"] = u.get("ads_unlocks", 0) + 1
    _save(TG_USERS_FILE, users)
    nxt = rec["ad"] % ADS_COUNT + 1
    await api.send(chat_id, f"✅ Ads {rec['ad']} Unlock সফল!\n\n🎉 আপনার নতুন Key:\n🔑 {code}\n\n"
                   "⏱️ সাইটে প্রথমবার ব্যবহার করলে টাইমার শুরু হবে।",
                   {"inline_keyboard": [[{"text": "🌐 Open Site", "url": load_settings()["site_url"], "style": "primary"}],
                                        [{"text": f"➡️ Next: Ads {nxt}", "callback_data": f"ad:{nxt}", "style": "success"}]]})


ADMIN_IDS = {int(x) for x in re.findall(r"-?\d+", os.environ.get("TG_ADMIN_IDS", ""))}


def stats() -> dict:
    users = list(_load(TG_USERS_FILE, {}).values())
    cnt = lambda f: sum(1 for u in users if f(u))
    keys = load_keys()
    return {
        "total": len(users),
        "verified": cnt(lambda u: u.get("verified")),
        "referred": cnt(lambda u: u.get("referred_by")),
        "referrers": cnt(lambda u: u.get("refs", 0) > 0),
        "ads_users": cnt(lambda u: u.get("ads_unlocks", 0) > 0),
        "ads_total": sum(u.get("ads_unlocks", 0) for u in users),
        "buyers": cnt(lambda u: u.get("key_buys", 0) > 0),
        "buys_total": sum(u.get("key_buys", 0) for u in users),
        "keys_total": len(keys),
        "keys_used": sum(1 for k in keys.values() if k.get("activated_by")),
    }


_bc = {"running": False, "total": 0, "sent": 0, "failed": 0, "text": "", "started": 0, "finished": 0}


def broadcast_status() -> dict:
    return dict(_bc)


async def _broadcast(text: str):
    token = get_token()
    api = TgApi(token)
    ids = [int(uid) for uid, u in _load(TG_USERS_FILE, {}).items() if u.get("verified") and uid.lstrip("-").isdigit()]
    _bc.update(running=True, total=len(ids), sent=0, failed=0, text=text[:200], started=time.time(), finished=0)
    try:
        for i, uid in enumerate(ids):
            res = await api.send(uid, text)
            if not res.get("ok") and res.get("error_code") == 429:
                await asyncio.sleep(int((res.get("parameters") or {}).get("retry_after", 3)) + 1)
                res = await api.send(uid, text)
            if res.get("ok"):
                _bc["sent"] += 1
            else:
                _bc["failed"] += 1
            if i % 20 == 19:
                await asyncio.sleep(1)  # stay under Telegram's ~30 msgs/sec limit
    finally:
        _bc.update(running=False, finished=time.time())


_bc_task = None


def start_broadcast(text: str):
    """Returns (ok, error). Sends text to every verified bot user in the background."""
    global _bc_task
    if _bc["running"]:
        return False, "A broadcast is already running"
    if not get_token():
        return False, "Set the bot token first"
    text = text.strip()
    if not text:
        return False, "Write a message first"
    _bc_task = asyncio.create_task(_broadcast(text[:4000]))
    return True, ""


def admin_create_keys(count: int, minutes: int) -> list:
    """Admin keys: no points, no limit on how many. Returns the new codes."""
    keys = load_keys()
    alphabet = string.ascii_uppercase + string.digits
    out = []
    for _ in range(count):
        while True:
            code = "KAJOL-" + "".join(random.SystemRandom().choice(alphabet) for _ in range(4))
            if code not in keys:
                break
        keys[code] = {"duration": minutes * 60, "label": f"{minutes}M", "owner_tg": 0, "admin": True,
                      "created": time.time(), "activated_by": None, "activated_at": None, "expires_at": None}
        out.append(code)
    save_keys(keys)
    return out


def stats_text() -> str:
    users = list(_load(TG_USERS_FILE, {}).values())
    cnt = lambda f: sum(1 for u in users if f(u))
    return ("📊 Bot Stats\n\n"
            f"👥 মোট ইউজার: {len(users)}\n"
            f"✅ ভেরিফাইড: {cnt(lambda u: u.get('verified'))}\n"
            f"🤝 রেফার দিয়ে এসেছে: {cnt(lambda u: u.get('referred_by'))}\n"
            f"🏆 রেফার করেছে (অন্তত ১ জন): {cnt(lambda u: u.get('refs', 0) > 0)}\n"
            f"📺 Ads To Key ব্যবহার করেছে: {cnt(lambda u: u.get('ads_unlocks', 0) > 0)} জন "
            f"(মোট {sum(u.get('ads_unlocks', 0) for u in users)} বার)\n"
            f"🆕 পয়েন্ট দিয়ে Key কিনেছে: {cnt(lambda u: u.get('key_buys', 0) > 0)} জন "
            f"(মোট {sum(u.get('key_buys', 0) for u in users)} বার)\n"
            f"🔑 Key আছে: {cnt(lambda u: u.get('last_key'))}")


def _tg_user(users: dict, uid: int) -> dict:
    return users.setdefault(str(uid), {"points": 0, "refs": 0, "verified": False,
                                       "referred_by": None, "last_key": None, "rewarded": False})


async def _not_joined(api: TgApi, uid: int, channels: list) -> list:
    missing = []
    for ch in channels:
        res = await api.call("getChatMember", chat_id=ch["chat"], user_id=uid)
        st = (res.get("result") or {}).get("status") if res.get("ok") else None
        member = st in ("member", "administrator", "creator") or (
            st == "restricted" and (res.get("result") or {}).get("is_member"))
        if not member:
            missing.append(ch)
    return missing


def _join_markup(channels: list) -> dict:
    rows = []
    for i, ch in enumerate(channels, 1):
        name = ch["chat"].lstrip("@")
        url = ch["link"] or (f"https://t.me/{name}" if not name.lstrip("-").isdigit() else "")
        if not url:
            continue
        label = ch["title"] or (ch["chat"] if ch["chat"].startswith("@") else f"Channel {i}")
        rows.append([{"text": f"📢 Join {label}", "url": url, "style": "primary"}])
    rows.append([{"text": "✅ Verify", "callback_data": "verify", "style": "success"}])
    return {"inline_keyboard": rows}


async def _gate(api: TgApi, uid: int, chat_id) -> bool:
    channels = load_settings()["channels"]
    missing = await _not_joined(api, uid, channels) if channels else []
    if missing:
        await api.send(chat_id, "📢 আগে নিচের সব চ্যানেলে জয়েন করুন, তারপর ✅ Verify চাপুন।", _join_markup(missing))
        return False
    return True


async def _after_verified(api: TgApi, uid: int, chat_id):
    users = _load(TG_USERS_FILE, {})
    u = _tg_user(users, uid)
    u["verified"] = True
    ref = u.get("referred_by")
    notify = None
    if ref and not u.get("rewarded") and str(ref) != str(uid):
        pts = load_settings()["refer_points"]
        r = _tg_user(users, int(ref))
        r["points"] += pts
        r["refs"] += 1
        u["rewarded"] = True
        notify = (int(ref), f"🎁 নতুন রেফার! আপনি {pts} পয়েন্ট পেয়েছেন।\n💎 মোট পয়েন্ট: {r['points']}")
    _save(TG_USERS_FILE, users)
    if notify:
        await api.send(*notify)
    await api.send(chat_id, "🎉 ভেরিফাই সফল! মেইন মেনুতে স্বাগতম 👇", MENU)


async def _handle_message(api: TgApi, m: dict):
    uid = m["from"]["id"]
    chat_id = m["chat"]["id"]
    text = (m.get("text") or "").strip()
    users = _load(TG_USERS_FILE, {})
    new = str(uid) not in users
    u = _tg_user(users, uid)
    if text.split("@")[0] == "/stats":
        if uid in ADMIN_IDS:
            await api.send(chat_id, stats_text())
        else:
            await api.send(chat_id, "⛔ এই কমান্ড শুধু অ্যাডমিনের জন্য।")
        return
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        if new and len(parts) == 2 and parts[1].startswith("ref"):
            rid = parts[1][3:]
            if rid.isdigit() and int(rid) != uid:
                u["referred_by"] = int(rid)
        _save(TG_USERS_FILE, users)
        if await _gate(api, uid, chat_id):
            await _after_verified(api, uid, chat_id)
            if len(parts) == 2 and parts[1].startswith("unlock_"):
                await _ad_unlock(api, uid, chat_id, parts[1][7:])
        return
    _save(TG_USERS_FILE, users)
    if not u.get("verified"):
        await api.send(chat_id, "👉 শুরু করতে /start দিন।")
        return
    label = re.sub(r"^[^A-Za-z/]+", "", text)  # ignore the leading emoji
    if label == "My Point":
        await api.send(chat_id, f"💎 আপনার মোট পয়েন্ট: {u['points']}\n👥 রেফার করেছেন: {u['refs']} জন", MENU)
    elif label == "My Key":
        k = u.get("last_key")
        await api.send(chat_id, f"🔑 আপনার শেষ Key:\n{k}" if k else "😕 আপনি এখনো কোনো Key তৈরি করেননি।", MENU)
    elif label == "New Key":
        icons = {"30M": "⚡"}
        styles = {"30M": "primary"}
        rows = [[{"text": f"{icons[k]} {k} Key", "callback_data": f"k:{k}", "style": styles[k]} for k in DURATIONS]]
        await api.send(chat_id, "🛒 কোন Key কিনতে চান?", {"inline_keyboard": rows})
    elif label == "Ads To Key":
        if await _gate(api, uid, chat_id):
            await api.send(chat_id, "📺 একটি Ads বেছে নিন। অ্যাড শেষ করলেই ফ্রি Key পাবেন 👇", _ads_markup())
    elif label == "Refer":
        link = f"https://t.me/{BOT_USERNAME}?start=ref{uid}"
        pts = load_settings()["refer_points"]
        await api.send(chat_id, f"🤝 আপনার রেফার লিংক:\n{link}\n\n🎁 প্রতি রেফারে {pts} পয়েন্ট\n👥 রেফার করেছেন: {u['refs']} জন", MENU)


async def _handle_callback(api: TgApi, cb: dict):
    uid = cb["from"]["id"]
    chat_id = cb["message"]["chat"]["id"]
    data = cb.get("data", "")
    await api.call("answerCallbackQuery", callback_query_id=cb["id"])
    if data == "verify":
        if await _gate(api, uid, chat_id):
            await _after_verified(api, uid, chat_id)
        return
    users = _load(TG_USERS_FILE, {})
    u = _tg_user(users, uid)
    if not u.get("verified"):
        await api.send(chat_id, "👉 শুরু করতে /start দিন।")
        return
    settings = load_settings()
    if data.startswith("ad:") and data[3:].isdigit() and 1 <= int(data[3:]) <= ADS_COUNT:
        if await _gate(api, uid, chat_id):
            await _ad_request(api, uid, chat_id, int(data[3:]))
        return
    if data.startswith("k:") and data[2:] in DURATIONS:
        label = data[2:]
        await api.send(chat_id, f"🏷️ এই {label} Key এর দাম {settings['prices'][label]} point 💎",
                       {"inline_keyboard": [[{"text": "🛍️ Buy Now", "callback_data": f"b:{label}", "style": "success"}]]})
    elif data.startswith("b:") and data[2:] in DURATIONS:
        label = data[2:]
        if not await _gate(api, uid, chat_id):
            return
        price = settings["prices"][label]
        users = _load(TG_USERS_FILE, {})
        u = _tg_user(users, uid)
        if u["points"] < price:
            await api.send(chat_id, f"❌ পর্যাপ্ত পয়েন্ট নেই। দরকার {price}, আছে {u['points']}।\n🤝 Refer করে পয়েন্ট জমান।")
            return
        u["points"] -= price
        code = generate_key(uid, label)
        u["last_key"] = code
        u["key_buys"] = u.get("key_buys", 0) + 1
        _save(TG_USERS_FILE, users)
        await api.send(chat_id, f"🎉 আপনার {label} Key তৈরি হয়েছে!\n\n🔑 {code}\n\n"
                       "🌐 নিচের বাটনে সাইটে গিয়ে এই Key দিয়ে লগইন করুন।\n"
                       "⏱️ প্রথমবার ব্যবহার করলে টাইমার শুরু হবে।\n"
                       f"💎 বাকি পয়েন্ট: {u['points']}",
                       {"inline_keyboard": [[{"text": "🌐 Open Site", "url": settings["site_url"], "style": "primary"}]]})


def _on_bot_done(task):
    if task.cancelled():
        return
    exc = task.exception()
    if exc:
        print(f"[TG] bot task crashed: {type(exc).__name__}: {exc}")


async def run_bot():
    token = get_token()
    if not token:
        print("[TG] no bot token (set it in the admin panel or TELEGRAM_BOT_TOKEN); Telegram bot disabled")
        return
    global _bot_name
    _bot_name = None
    api = TgApi(token)
    # One failed getMe (network blip, Telegram 5xx) must not switch the bot off:
    # retry until it works; stop only when Telegram says the token is invalid.
    delay = 2
    while True:
        me = await api.call("getMe")
        if me.get("ok"):
            _bot_name = (me.get("result") or {}).get("username")
            print(f"[TG] bot online: {_bot_name}")
            break
        if me.get("error_code") in (401, 404):
            print(f"[TG] Telegram rejected the token: {me.get('description')}")
            return
        print(f"[TG] getMe failed, retrying in {delay}s: {me.get('description')}")
        await asyncio.sleep(delay)
        delay = min(delay * 2, 30)
    await api.call("deleteWebhook")
    offset = 0
    last_err = None
    while True:
        try:
            res = await api.call("getUpdates", offset=offset, timeout=25, allowed_updates=["message", "callback_query"])
            if not res.get("ok"):
                if res.get("error_code") == 401:
                    print("[TG] token revoked; bot stopped")
                    _bot_name = None
                    return
                desc = str(res.get("description"))
                if desc != last_err:
                    print(f"[TG] getUpdates failed: {desc}")
                    last_err = desc
                await asyncio.sleep(5)
                continue
            last_err = None
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                try:
                    if "message" in upd and upd["message"].get("chat", {}).get("type") == "private":
                        await _handle_message(api, upd["message"])
                    elif "callback_query" in upd:
                        await _handle_callback(api, upd["callback_query"])
                except Exception as e:
                    print(f"[TG] update error: {e}")
        except asyncio.CancelledError:
            raise
        except Exception as e:
            print(f"[TG] loop error: {e}")
            await asyncio.sleep(5)
