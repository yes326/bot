# -*- coding: utf-8 -*-
import json, logging, aiosqlite
from datetime import datetime
from config import DB_PATH

user_settings_cache = {}


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY, username TEXT, first_name TEXT, joined_at TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY, value TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
            user_id INTEGER PRIMARY KEY, until TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS trials (
            user_id INTEGER PRIMARY KEY, used_at TEXT)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS user_settings (
            user_id INTEGER PRIMARY KEY,
            notify_edit INTEGER DEFAULT 1,
            notify_delete INTEGER DEFAULT 1,
            cmd_prefix TEXT DEFAULT '.',
            excluded_chats TEXT DEFAULT '[]',
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS warns (
            chat_id INTEGER, user_id INTEGER, count INTEGER DEFAULT 0,
            updated_at TEXT DEFAULT CURRENT_TIMESTAMP,
            PRIMARY KEY (chat_id, user_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS mutes (
            chat_id INTEGER, user_id INTEGER, until TEXT,
            PRIMARY KEY (chat_id, user_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS contacts (
            owner_id INTEGER, peer_id INTEGER,
            peer_username TEXT, peer_name TEXT,
            first_seen TEXT, last_seen TEXT, msg_count INTEGER DEFAULT 0,
            PRIMARY KEY (owner_id, peer_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS referrals (
            referrer_id INTEGER, referred_id INTEGER,
            created_at TEXT,
            PRIMARY KEY (referrer_id, referred_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS chat_modes (
            chat_id INTEGER PRIMARY KEY,
            avto_enabled INTEGER DEFAULT 0,
            avto_text TEXT DEFAULT '',
            avto_last_at TEXT DEFAULT '',
            st_enabled INTEGER DEFAULT 0,
            angl_enabled INTEGER DEFAULT 0)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS warn_progress (
            chat_id INTEGER, user_id INTEGER,
            target INTEGER DEFAULT 0,
            current INTEGER DEFAULT 0,
            PRIMARY KEY (chat_id, user_id))""")
        await db.execute("""CREATE TABLE IF NOT EXISTS message_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER,
            chat_id INTEGER,
            msg_id INTEGER,
            author_id INTEGER,
            author_name TEXT,
            action TEXT,
            old_text TEXT,
            new_text TEXT,
            created_at TEXT)""")
        await db.commit()
    logging.info("✅ БД готова")


async def register_user(uid, un, fn):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, first_name, joined_at) VALUES (?,?,?,?)",
            (uid, un, fn, datetime.now().isoformat()))
        await db.commit()


async def get_total_users():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        row = await cur.fetchone()
        return row[0] if row else 0


async def get_last_users(limit=10):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM users ORDER BY joined_at DESC LIMIT ?", (limit,))
        return await cur.fetchall()


async def get_subscription(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT until FROM subscriptions WHERE user_id=?", (user_id,))
        row = await cur.fetchone()
        if not row or not row[0]:
            return None
        try:
            return datetime.fromisoformat(row[0])
        except Exception:
            return None


async def set_subscription(user_id, until_dt):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO subscriptions (user_id, until) VALUES (?,?)",
                         (user_id, until_dt.isoformat()))
        await db.commit()


async def count_active_subs():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM subscriptions WHERE until > ?",
                               (datetime.now().isoformat(),))
        row = await cur.fetchone()
        return row[0] if row else 0


async def has_used_trial(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT 1 FROM trials WHERE user_id=?", (user_id,))
        return (await cur.fetchone()) is not None


async def mark_trial_used(user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO trials (user_id, used_at) VALUES (?,?)",
                         (user_id, datetime.now().isoformat()))
        await db.commit()


async def count_trials():
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COUNT(*) FROM trials")
        row = await cur.fetchone()
        return row[0] if row else 0


async def add_referral(referrer_id, referred_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT 1 FROM referrals WHERE referrer_id=? AND referred_id=?",
            (referrer_id, referred_id))
        if await cur.fetchone():
            return False
        await db.execute(
            "INSERT INTO referrals (referrer_id, referred_id, created_at) VALUES (?,?,?)",
            (referrer_id, referred_id, datetime.now().isoformat()))
        await db.commit()
        return True


async def db_get_settings(uid):
    if uid in user_settings_cache:
        return user_settings_cache[uid]
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM user_settings WHERE user_id=?", (uid,))
        row = await cur.fetchone()
        if not row:
            await db.execute("INSERT OR IGNORE INTO user_settings(user_id) VALUES(?)", (uid,))
            await db.commit()
            data = {"user_id": uid, "notify_edit": 1, "notify_delete": 1,
                    "cmd_prefix": ".", "excluded_chats": []}
        else:
            try:
                excl = json.loads(row["excluded_chats"] or "[]")
            except Exception:
                excl = []
            data = {
                "user_id": row["user_id"],
                "notify_edit": int(row["notify_edit"]),
                "notify_delete": int(row["notify_delete"]),
                "cmd_prefix": row["cmd_prefix"] or ".",
                "excluded_chats": excl,
            }
    user_settings_cache[uid] = data
    return data


def invalidate_settings_cache(uid):
    user_settings_cache.pop(uid, None)


async def db_get_warn(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?",
                               (chat_id, user_id))
        row = await cur.fetchone()
        return row[0] if row else 0


async def db_add_warn(chat_id, user_id, delta):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO warns (chat_id, user_id, count, updated_at)
               VALUES (?, ?, ?, CURRENT_TIMESTAMP)
               ON CONFLICT(chat_id, user_id) DO UPDATE SET
                   count = warns.count + ?,
                   updated_at = CURRENT_TIMESTAMP""",
            (chat_id, user_id, delta, delta))
        await db.commit()
        cur = await db.execute("SELECT count FROM warns WHERE chat_id=? AND user_id=?",
                               (chat_id, user_id))
        row = await cur.fetchone()
        return row[0] if row else delta


async def db_reset_warn(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?",
                         (chat_id, user_id))
        await db.commit()


async def db_set_mute(chat_id, user_id, until_dt):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("INSERT OR REPLACE INTO mutes (chat_id, user_id, until) VALUES (?,?,?)",
                         (chat_id, user_id, until_dt.isoformat()))
        await db.commit()


async def db_get_mute(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT until FROM mutes WHERE chat_id=? AND user_id=?",
                               (chat_id, user_id))
        row = await cur.fetchone()
        if not row or not row[0]:
            return None
        try:
            return datetime.fromisoformat(row[0])
        except Exception:
            return None


async def db_clear_mute(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM mutes WHERE chat_id=? AND user_id=?",
                         (chat_id, user_id))
        await db.commit()


async def db_touch_contact(owner_id, peer_id, peer_username, peer_name):
    now = datetime.now().isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT msg_count FROM contacts WHERE owner_id=? AND peer_id=?",
            (owner_id, peer_id))
        row = await cur.fetchone()
        if row:
            await db.execute(
                """UPDATE contacts SET peer_username=?, peer_name=?, last_seen=?,
                   msg_count=msg_count+1 WHERE owner_id=? AND peer_id=?""",
                (peer_username, peer_name, now, owner_id, peer_id))
        else:
            await db.execute(
                """INSERT INTO contacts (owner_id, peer_id, peer_username, peer_name,
                   first_seen, last_seen, msg_count) VALUES (?,?,?,?,?,?,1)""",
                (owner_id, peer_id, peer_username, peer_name, now, now))
        await db.commit()


async def db_find_contact_by_username(username):
    username = username.strip().lstrip("@").lower()
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        if username:
            cur = await db.execute(
                "SELECT * FROM contacts WHERE LOWER(peer_username)=? ORDER BY last_seen DESC LIMIT 5",
                (username,))
            rows = await cur.fetchall()
            if rows:
                return rows
        try:
            pid = int(username)
            cur = await db.execute(
                "SELECT * FROM contacts WHERE peer_id=? ORDER BY last_seen DESC LIMIT 5",
                (pid,))
            return await cur.fetchall()
        except ValueError:
            return []


async def db_get_mode(chat_id):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM chat_modes WHERE chat_id=?", (chat_id,))
        row = await cur.fetchone()
        if not row:
            await db.execute("INSERT OR IGNORE INTO chat_modes(chat_id) VALUES(?)", (chat_id,))
            await db.commit()
            return {"chat_id": chat_id, "avto_enabled": 0, "avto_text": "",
                    "avto_last_at": "", "st_enabled": 0, "angl_enabled": 0}
        return dict(row)


async def db_set_mode(chat_id, **kwargs):
    await db_get_mode(chat_id)
    async with aiosqlite.connect(DB_PATH) as db:
        if not kwargs:
            return
        cols = ", ".join(f"{k}=?" for k in kwargs.keys())
        vals = list(kwargs.values()) + [chat_id]
        await db.execute(f"UPDATE chat_modes SET {cols} WHERE chat_id=?", vals)
        await db.commit()


async def db_set_warn_target(chat_id, user_id, target):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO warn_progress (chat_id, user_id, target, current)
               VALUES (?, ?, ?, 0)
               ON CONFLICT(chat_id, user_id) DO UPDATE SET
                   target = ?, current = 0""",
            (chat_id, user_id, target, target))
        await db.commit()


async def db_get_warn_target(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT target, current FROM warn_progress WHERE chat_id=? AND user_id=?",
            (chat_id, user_id))
        row = await cur.fetchone()
        return (row[0], row[1]) if row else (0, 0)


async def db_inc_warn_progress(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE warn_progress SET current = current + 1 WHERE chat_id=? AND user_id=?",
            (chat_id, user_id))
        await db.commit()
        cur = await db.execute(
            "SELECT target, current FROM warn_progress WHERE chat_id=? AND user_id=?",
            (chat_id, user_id))
        row = await cur.fetchone()
        return (row[0], row[1]) if row else (0, 0)


async def db_clear_warn_progress(chat_id, user_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "DELETE FROM warn_progress WHERE chat_id=? AND user_id=?",
            (chat_id, user_id))
        await db.commit()


async def db_add_history(owner_id, chat_id, msg_id, author_id, author_name, action, old_text, new_text):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """INSERT INTO message_history
               (owner_id, chat_id, msg_id, author_id, author_name, action,
                old_text, new_text, created_at)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (owner_id, chat_id, msg_id, author_id, author_name, action,
             old_text, new_text, datetime.now().isoformat()))
        await db.execute(
            """DELETE FROM message_history WHERE owner_id=? AND id NOT IN (
                   SELECT id FROM message_history WHERE owner_id=? ORDER BY id DESC LIMIT 1000
               )""",
            (owner_id, owner_id))
        await db.commit()


async def db_get_history(owner_id, limit=50):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM message_history WHERE owner_id=? ORDER BY id DESC LIMIT ?",
            (owner_id, limit))
        return await cur.fetchall()


async def db_clear_history(owner_id):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM message_history WHERE owner_id=?", (owner_id,))
        await db.commit()
