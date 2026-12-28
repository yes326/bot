# -*- coding: utf-8 -*-
import json, hmac, hashlib, logging, time, sqlite3, urllib.parse
from flask import request, jsonify, send_from_directory

from config import BOT_TOKEN, DB_PATH
from db import invalidate_settings_cache

_start_time = time.time()


def _validate_init_data(init_data):
    try:
        parsed = dict(urllib.parse.parse_qsl(init_data, strict_parsing=True))
    except Exception:
        return None
    if "hash" not in parsed:
        return None
    received = parsed.pop("hash")
    dcs = "\n".join(f"{k}={v}" for k, v in sorted(parsed.items()))
    secret = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, dcs.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, received):
        return None
    try:
        if time.time() - int(parsed.get("auth_date", "0")) > 86400:
            return None
    except Exception:
        return None
    try:
        parsed["user"] = json.loads(parsed.get("user", "{}"))
    except Exception:
        parsed["user"] = {}
    return parsed


def register_routes(app):

    @app.route("/")
    def home():
        return "Bot is running"

    @app.route("/webapp")
    def webapp_page():
        try:
            return send_from_directory(".", "webapp.html", mimetype="text/html")
        except Exception as e:
            return f"webapp.html not found: {e}", 500

    @app.route("/api/status")
    def api_status():
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.execute("SELECT value FROM meta WHERE key='maintenance'")
            row = cur.fetchone()
            conn.close()
            maint = bool(row and row[0] == "1")
        except Exception:
            maint = False
        uptime = int(time.time() - _start_time)
        h = uptime // 3600
        m = (uptime % 3600) // 60
        uptime_text = f"В сети {h}ч {m}мин" if h else f"В сети {m}мин"
        return jsonify({"ok": True, "status": {"maintenance": maint, "health": "ok", "uptime_text": uptime_text}})

    @app.route("/api/settings", methods=["GET"])
    def api_settings_get():
        parsed = _validate_init_data(request.headers.get("X-Init-Data", ""))
        if not parsed:
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        uid = parsed["user"].get("id")
        if not uid:
            return jsonify({"ok": False, "error": "no user"}), 400
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cur = conn.execute("SELECT * FROM user_settings WHERE user_id=?", (uid,))
            row = cur.fetchone()
            if not row:
                conn.execute("INSERT OR IGNORE INTO user_settings(user_id) VALUES(?)", (uid,))
                conn.commit()
                data = {"notify_edit": 1, "notify_delete": 1, "cmd_prefix": ".", "excluded_chats": []}
            else:
                try:
                    excl = json.loads(row["excluded_chats"] or "[]")
                except Exception:
                    excl = []
                data = {
                    "notify_edit": int(row["notify_edit"]),
                    "notify_delete": int(row["notify_delete"]),
                    "cmd_prefix": row["cmd_prefix"] or ".",
                    "excluded_chats": excl,
                }
            conn.close()
            return jsonify({"ok": True, "settings": data})
        except Exception as e:
            logging.exception("api_get_settings")
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/settings", methods=["POST"])
    def api_settings_post():
        parsed = _validate_init_data(request.headers.get("X-Init-Data", ""))
        if not parsed:
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        uid = parsed["user"].get("id")
        if not uid:
            return jsonify({"ok": False, "error": "no user"}), 400
        payload = request.get_json(silent=True) or {}
        updates = {}
        if "notify_edit" in payload:
            updates["notify_edit"] = 1 if payload["notify_edit"] else 0
        if "notify_delete" in payload:
            updates["notify_delete"] = 1 if payload["notify_delete"] else 0
        if "cmd_prefix" in payload:
            p = str(payload["cmd_prefix"]).strip()[:3]
            updates["cmd_prefix"] = p or "."
        if "excluded_chats" in payload and isinstance(payload["excluded_chats"], list):
            updates["excluded_chats"] = [str(x) for x in payload["excluded_chats"]][:200]
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("INSERT OR IGNORE INTO user_settings(user_id) VALUES(?)", (uid,))
            if updates:
                cols, vals = [], []
                for k, v in updates.items():
                    if k == "excluded_chats":
                        v = json.dumps(v, ensure_ascii=False)
                    cols.append(f"{k}=?")
                    vals.append(v)
                vals.append(uid)
                conn.execute(
                    f"UPDATE user_settings SET {', '.join(cols)}, updated_at=CURRENT_TIMESTAMP WHERE user_id=?",
                    vals)
            conn.commit()
            conn.close()
            invalidate_settings_cache(uid)
            return jsonify({"ok": True})
        except Exception as e:
            logging.exception("api_post_settings")
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/history", methods=["GET"])
    def api_history_get():
        parsed = _validate_init_data(request.headers.get("X-Init-Data", ""))
        if not parsed:
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        uid = parsed["user"].get("id")
        if not uid:
            return jsonify({"ok": False, "error": "no user"}), 400
        try:
            limit = int(request.args.get("limit", 50))
            limit = max(1, min(limit, 200))
        except Exception:
            limit = 50
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cur = conn.execute(
                "SELECT * FROM message_history WHERE owner_id=? ORDER BY id DESC LIMIT ?",
                (uid, limit))
            rows = cur.fetchall()
            conn.close()
            items = [{
                "id": r["id"], "action": r["action"],
                "author_id": r["author_id"], "author_name": r["author_name"],
                "chat_id": r["chat_id"], "msg_id": r["msg_id"],
                "old_text": r["old_text"], "new_text": r["new_text"],
                "created_at": r["created_at"],
            } for r in rows]
            return jsonify({"ok": True, "items": items})
        except Exception as e:
            logging.exception("api_history_get")
            return jsonify({"ok": False, "error": str(e)}), 500

    @app.route("/api/history", methods=["DELETE"])
    def api_history_clear():
        parsed = _validate_init_data(request.headers.get("X-Init-Data", ""))
        if not parsed:
            return jsonify({"ok": False, "error": "unauthorized"}), 401
        uid = parsed["user"].get("id")
        if not uid:
            return jsonify({"ok": False, "error": "no user"}), 400
        try:
            conn = sqlite3.connect(DB_PATH)
            conn.execute("DELETE FROM message_history WHERE owner_id=?", (uid,))
            conn.commit()
            conn.close()
            return jsonify({"ok": True})
        except Exception as e:
            logging.exception("api_history_clear")
            return jsonify({"ok": False, "error": str(e)}), 500
