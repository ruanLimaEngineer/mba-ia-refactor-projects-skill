import re
import uuid
from datetime import datetime, timezone

from config.settings import Settings


def utcnow():
    """UTC "naive" (compatível com as colunas DateTime atuais), sem usar datetime.utcnow() (deprecated)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def format_date(date_obj):
    return str(date_obj) if date_obj else None


def calculate_percentage(part, total):
    if total == 0:
        return 0
    return round((part / total) * 100, 2)


def validate_email(email):
    return bool(re.match(Settings.EMAIL_PATTERN, email or ""))


def sanitize_string(value):
    return value.strip() if value else value


def generate_id():
    return str(uuid.uuid4())


def parse_date(date_string, formats=("%Y-%m-%d", "%d/%m/%Y")):
    for fmt in formats:
        try:
            return datetime.strptime(date_string, fmt)
        except (TypeError, ValueError):
            continue
    return None


def is_valid_color(color):
    return bool(color) and len(color) == 7 and color[0] == "#"
