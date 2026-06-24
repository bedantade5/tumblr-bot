import os
import logging
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


def _require(key: str) -> str:
    value = os.getenv(key)
    if not value or "your_" in value:
        raise RuntimeError(
            f"Missing or unconfigured environment variable: {key}. "
            f"Check your .env file."
        )
    return value


GROQ_API_KEY = _require("GROQ_API_KEY")
GROQ_BASE_URL = os.getenv("GROQ_BASE_URL", "https://api.groq.com/openai/v1")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

TUMBLR_CONSUMER_KEY = _require("TUMBLR_CONSUMER_KEY")
TUMBLR_CONSUMER_SECRET = _require("TUMBLR_CONSUMER_SECRET")
TUMBLR_OAUTH_TOKEN = _require("TUMBLR_OAUTH_TOKEN")
TUMBLR_OAUTH_TOKEN_SECRET = _require("TUMBLR_OAUTH_TOKEN_SECRET")
TUMBLR_BLOG_NAME = os.getenv("TUMBLR_BLOG_NAME", "visiblyfrustrated")

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()

POST_HISTORY_PATH = BASE_DIR / "post_history.json"
MAX_HISTORY_ENTRIES = 30

SCHEDULE_STATE_PATH = BASE_DIR / "schedule_state.json"
POSTS_PER_DAY_MIN = int(os.getenv("POSTS_PER_DAY_MIN", "4"))
POSTS_PER_DAY_MAX = int(os.getenv("POSTS_PER_DAY_MAX", "5"))
ACTIVE_HOUR_START = int(os.getenv("ACTIVE_HOUR_START", "9"))
ACTIVE_HOUR_END = int(os.getenv("ACTIVE_HOUR_END", "23"))
MIN_GAP_MINUTES = int(os.getenv("MIN_GAP_MINUTES", "45"))


def setup_logging() -> logging.Logger:
    logger = logging.getLogger("sunny_bot")
    if logger.handlers:
        return logger

    logger.setLevel(LOG_LEVEL)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    file_handler = logging.FileHandler(BASE_DIR / "sunny_bot.log")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger


logger = setup_logging()
