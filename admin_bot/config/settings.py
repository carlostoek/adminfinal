"""
Configuration settings for the Telegram bot.
"""
import os
from pathlib import Path
from typing import List

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# Bot settings
BOT_TOKEN = os.getenv("BOT_TOKEN", "")

# Channel settings
FREE_CHANNEL_ID = int(os.getenv("FREE_CHANNEL_ID", "0"))
VIP_CHANNEL_ID = int(os.getenv("VIP_CHANNEL_ID", "0"))

# Admin settings
ADMIN_USER_IDS: List[int] = [
    int(admin_id) for admin_id in os.getenv("ADMIN_USER_IDS", "").split(",") if admin_id
]

# Join settings
JOIN_DELAY_SECONDS = int(os.getenv("JOIN_DELAY_SECONDS", "300"))  # 5 minutes default
REMINDER_DAYS_BEFORE = int(os.getenv("REMINDER_DAYS_BEFORE", "3"))  # 3 days before expiration

# Database settings
DATABASE_URL = os.getenv("DATABASE_URL", str(BASE_DIR / "admin_bot" / "database" / "bot.db"))