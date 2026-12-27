# -*- coding: utf-8 -*-
"""Глобальные in-memory переменные. Импортируется всеми модулями."""

_my_id = None

business_owners = {}      # business_connection_id -> user_id владельца
last_conn_by_chat = {}    # user_id -> последний business_connection_id
username_cache = {}       # username_lower -> user_id

referrals_in_memory = set()  # не используется
