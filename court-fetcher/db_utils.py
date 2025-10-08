# db_utils.py
import sqlite3
import json
from typing import Dict, Any, Optional

DB_PATH = "db.sqlite"

def init_db(db_path: Optional[str] = None):
    path = db_path or DB_PATH
    conn = sqlite3.connect(path, check_same_thread=False)
    c = conn.cursor()
    c.execute("""
    CREATE TABLE IF NOT EXISTS queries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cnr TEXT,
        raw_response TEXT,
        parsed_json TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    c.execute("""
    CREATE TABLE IF NOT EXISTS downloads (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        query_id INTEGER,
        filename TEXT,
        filepath TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )""")
    conn.commit()
    return conn

def save_query(conn: sqlite3.Connection, cnr: str, raw_response: Dict[str, Any], parsed_json: Dict[str, Any]) -> int:
    c = conn.cursor()
    c.execute("INSERT INTO queries (cnr, raw_response, parsed_json) VALUES (?, ?, ?)",
              (cnr, json.dumps(raw_response), json.dumps(parsed_json)))
    conn.commit()
    return c.lastrowid

def record_download(conn: sqlite3.Connection, query_id: int, filename: str, filepath: str) -> int:
    c = conn.cursor()
    c.execute("INSERT INTO downloads (query_id, filename, filepath) VALUES (?, ?, ?)", (query_id, filename, filepath))
    conn.commit()
    return c.lastrowid
