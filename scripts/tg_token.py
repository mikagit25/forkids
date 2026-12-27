"""Telegram bot token, read from credentials/telegram_bot_token.txt (credentials/ is in .gitignore).
27.12.2026: the token used to be hard-coded in 5 scripts of the public repo — never put it back into code."""
from pathlib import Path

_F = Path(__file__).resolve().parent.parent / "credentials" / "telegram_bot_token.txt"
BOT_TOKEN = _F.read_text().strip() if _F.exists() else ""
