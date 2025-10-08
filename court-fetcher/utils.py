# utils.py
import re
import os
from datetime import datetime
from dateutil import parser as dateparser

def sanitize_filename(s: str) -> str:
    s = re.sub(r'[\\/*?:"<>|]', "_", s)
    s = s.strip().replace(" ", "_")
    return s[:200]

def try_parse_date(text: str):
    try:
        dt = dateparser.parse(text, fuzzy=True)
        return dt.date().isoformat()
    except Exception:
        return None

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)
