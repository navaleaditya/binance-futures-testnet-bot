"""
logging_config.py

Sets up a single, shared logger for the whole application.

Why a dedicated module?
------------------------
Every other file just does:

    from bot.logging_config import get_logger
    logger = get_logger(__name__)

...and gets a logger that already knows how to write to both the console
(for quick feedback) and a log file (for the deliverable / audit trail),
without every module having to repeat the setup code.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

# Folder where log files are stored. Created automatically if missing.
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_configured = False  # guard so we don't add duplicate handlers


def _configure_root_logger() -> None:
    """Configure the root 'trading_bot' logger exactly once per process."""
    global _configured
    if _configured:
        return

    os.makedirs(LOG_DIR, exist_ok=True)

    root_logger = logging.getLogger("trading_bot")
    root_logger.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # File handler: keeps a rotating log file, useful as the "log file" deliverable.
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Console handler: only INFO and above, so the terminal isn't noisy.
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)

    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)

    _configured = True


def get_logger(name: str) -> logging.Logger:
    """
    Return a named logger (e.g. 'trading_bot.client') that writes to both
    the console and logs/trading_bot.log.
    """
    _configure_root_logger()
    return logging.getLogger(f"trading_bot.{name}")
