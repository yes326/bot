# -*- coding: utf-8 -*-
import io, json, ast, operator, logging, time, asyncio
from collections import defaultdict
import aiohttp
from aiogram import types
from config import (
    BOT_TOKEN, CHANNEL_ID, CHANNEL2_ID, TYPE_STYLES if False else None,
    WCODES, EIGHTBALL, SPAM_DELAY
)
