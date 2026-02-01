import os

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

ADMIN_IDS = [int(x.strip()) for x in os.environ.get("ADMIN_IDS", "").split(",") if x.strip()]

REQUIRED_CHANNELS = [x.strip() for x in os.environ.get("REQUIRED_CHANNELS", "").split(",") if x.strip()]

AUTO_DELETE_MINUTES = 20

LANGUAGES = {
    "en": "English 🇬🇧",
    "hi": "हिन्दी 🇮🇳",
    "ja": "日本語 🇯🇵"
}

DUBBED_LANGUAGES = {
    "ENG": "English 🇬🇧",
    "HIN": "Hindi 🇮🇳",
    "JPN": "Japanese 🇯🇵"
}

QUALITY_OPTIONS = ["480p", "720p", "HD", "Full HD"]
