# -*- coding: utf-8 -*-
import io, json, ast, operator, logging, time, asyncio
from collections import defaultdict
import aiohttp
from aiogram import types
from config import (
    BOT_TOKEN, CHANNEL_ID, CHANNEL2_ID, TYPE_STYLES if False else None,
    WCODES, EIGHTBALL, SPAM_DELAY
)
# -*- coding: utf-8 -*-
import io, json, ast, operator, logging, time, asyncio
from collections import defaultdict
import aiohttp
from aiogram import types
from config import BOT_TOKEN, WCODES

# === Дедупликация апдейтов ===
processed_updates = {}
DEDUP_WINDOW = 5

def is_duplicate(cid, uid, txt):
    now = time.time()
    key = (cid, uid, (txt or "")[:100])
    last = processed_updates.get(key)
    if last and (now - last) < DEDUP_WINDOW:
        return True
    processed_updates[key] = now
    if len(processed_updates) > 500:
        for k in [k for k, v in processed_updates.items() if now - v > 60]:
            processed_updates.pop(k, None)
    return False

# === Удалённые ботом сообщения (TTL) ===
deleted_by_bot = {}
DELETED_BY_BOT_TTL = 10

def mark_deleted_by_bot(mid):
    deleted_by_bot[mid] = time.time()

def is_deleted_by_bot(mid):
    ts = deleted_by_bot.get(mid)
    if ts is None:
        return False
    if time.time() - ts > DELETED_BY_BOT_TTL:
        deleted_by_bot.pop(mid, None)
        return False
    return True

def cleanup_deleted_by_bot():
    now = time.time()
    for k in [k for k, v in deleted_by_bot.items() if now - v > DELETED_BY_BOT_TTL]:
        deleted_by_bot.pop(k, None)

# === Кеш сообщений ===
message_cache = {}
CACHE_LIMIT = 200

def cache_message(msg):
    try:
        cid = msg.chat.id
        if cid not in message_cache:
            message_cache[cid] = {}
        entry = {
            "from_id": msg.from_user.id if msg.from_user else None,
            "from_name": msg.from_user.full_name if msg.from_user else "?",
            "text": msg.text or msg.caption,
            "photo": msg.photo[-1].file_id if msg.photo else None,
            "video": msg.video.file_id if msg.video else None,
            "video_note": msg.video_note.file_id if msg.video_note else None,
            "voice": msg.voice.file_id if msg.voice else None,
            "audio": msg.audio.file_id if msg.audio else None,
            "document": msg.document.file_id if msg.document else None,
            "sticker": msg.sticker.file_id if msg.sticker else None,
            "animation": msg.animation.file_id if msg.animation else None,
            "date": msg.date.isoformat() if msg.date else None,
        }
        message_cache[cid][msg.message_id] = entry
        if len(message_cache[cid]) > CACHE_LIMIT:
            for old in sorted(message_cache[cid].keys())[:-CACHE_LIMIT]:
                message_cache[cid].pop(old, None)
    except Exception as e:
        logging.error(f"cache_message: {e}")

# === Погода ===
async def get_weather(city):
    try:
        t = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=t) as s:
            async with s.get("https://geocoding-api.open-meteo.com/v1/search",
                             params={"name": city, "count": 1, "language": "ru", "format": "json"}) as r:
                if r.status != 200:
                    return None
                d = await r.json()
                if not d.get("results"):
                    return None
                loc = d["results"][0]
                lat, lon = loc["latitude"], loc["longitude"]
                name = loc.get("name", city)
                country = loc.get("country", "")
            async with s.get("https://api.open-meteo.com/v1/forecast",
                             params={"latitude": lat, "longitude": lon,
                                     "current": "temperature_2m,relative_humidity_2m,weather_code,wind_speed_10m,apparent_temperature",
                                     "timezone": "auto"}) as r:
                if r.status != 200:
                    return None
                w = await r.json()
                c = w.get("current", {})
                return (f"🌍 <b>{name}</b>, {country}\n"
                        f"━━━━━━━━━━━━━━━━━━━━\n"
                        f"{WCODES.get(c.get('weather_code', 0), '🌡')}\n"
                        f"🌡 <b>{c.get('temperature_2m')}°C</b> (ощущается {c.get('apparent_temperature')}°C)\n"
                        f"💧 {c.get('relative_humidity_2m')}% | 💨 {c.get('wind_speed_10m')} км/ч")
    except Exception as e:
        logging.error(f"get_weather: {e}")
        return None

# === Перевод ===
async def translate_text(text, tl="ru"):
    try:
        t = aiohttp.ClientTimeout(total=10)
        async with aiohttp.ClientSession(timeout=t) as s:
            async with s.get("https://translate.googleapis.com/translate_a/single",
                             params={"client": "gtx", "sl": "auto", "tl": tl, "dt": "t", "q": text}) as r:
                if r.status != 200:
                    return None
                d = await r.json()
                if d and isinstance(d, list) and d[0]:
                    tr = "".join(p[0] for p in d[0] if p and p[0])
                    det = d[2] if len(d) > 2 else "auto"
                    return tr, det
                return None
    except Exception as e:
        logging.error(f"translate: {e}")
        return None

# === Калькулятор (безопасный) ===
_SAFE_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
    ast.USub: operator.neg, ast.UAdd: operator.pos, ast.FloorDiv: operator.floordiv,
}

def _eval(n):
    if isinstance(n, ast.Expression):
        return _eval(n.body)
    if isinstance(n, ast.Constant):
        if isinstance(n.value, (int, float)):
            return n.value
        raise ValueError()
    if isinstance(n, ast.BinOp):
        op = _SAFE_OPS.get(type(n.op))
        if not op:
            raise ValueError()
        return op(_eval(n.left), _eval(n.right))
    if isinstance(n, ast.UnaryOp):
        op = _SAFE_OPS.get(type(n.op))
        if not op:
            raise ValueError()
        return op(_eval(n.operand))
    raise ValueError()

def calc_expr(e):
    try:
        r = _eval(ast.parse(e, mode="eval"))
        if isinstance(r, float) and (r != r or abs(r) == float("inf")):
            return None
        return r
    except Exception:
        return None

# === Скачивание файлов ===
async def download_file(fid):
    try:
        async with aiohttp.ClientSession() as s:
            async with s.post(f"https://api.telegram.org/bot{BOT_TOKEN}/getFile",
                              json={"file_id": fid}) as r:
                d = await r.json()
                if not d.get("ok"):
                    return None
                fp = d["result"]["file_path"]
            async with s.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{fp}") as r:
                return await r.read()
    except Exception as e:
        logging.error(f"download_file: {e}")
        return None
