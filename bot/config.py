# Reads env vars with os.getenv; holds limits and admin IDs.
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "meta/llama-3.1-8b-instruct")
AI_MAX_OUTPUT_TOKENS = 1024
AI_TIMEOUT_SECONDS = 30

USER_DAILY_LIMIT = 10
REFERRAL_BONUS_PER_INVITE = 2  # extra requests, added immediately, inviter only
DAILY_LIMIT_MAX = 20  # total daily requests cap, including referral bonus
GROUP_ACTIVE_MINUTES = 5
GROUP_DAILY_LIMIT = 5
FEEDBACK_COOLDOWN_SECONDS = 60
FEEDBACK_MAX_CHARS = 1000
REMINDER_TZ = "Europe/Berlin"
REMINDER_HOUR = 21
REMINDER_EVERY_DAYS = 2
DB_PATH = os.getenv("DB_PATH", "data/ziyo.db")
BOT_VERSION = "v1"
USER_TZ = "Asia/Tashkent"
USER_REMINDERS_MAX = 10
USER_REMINDER_TEXT_MAX = 200
ALERT_DEDUP_MINUTES = 30
ALERT_ERROR_BURST_COUNT = 5
ALERT_ERROR_BURST_WINDOW_MINUTES = 10
ALERT_TG_FAIL_MINUTES = 5
ALERT_AI_ALL_DOWN_REPEAT_MINUTES = 30
SERVICES = ["Materiallar", "Konspekt va test", "Reja tuzish", "Taqdimot matni", "Rezyume va ariza", "AI Ustoz"]

ADMIN_IDS = [
    int(value.strip())
    for value in os.getenv("ADMIN_IDS", "").split(",")
    if value.strip()
]
