import json
import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("DB_PATH") or "bot.db"
db = sqlite3.connect(DB_PATH, isolation_level=None)  # autocommit

SCHEMA = """
CREATE TABLE IF NOT EXISTS warnings(chat_id INT, user_id INT, count INT, PRIMARY KEY(chat_id, user_id));
CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY, send_at REAL, every_min INT, text TEXT);
CREATE TABLE IF NOT EXISTS pending(chat_id INT, user_id INT, msg_id INT, deadline REAL, PRIMARY KEY(chat_id, user_id));
CREATE TABLE IF NOT EXISTS stats(name TEXT PRIMARY KEY, n INT);
CREATE TABLE IF NOT EXISTS ai_usage(user_id INT, day TEXT, n INT, PRIMARY KEY(user_id, day));
CREATE TABLE IF NOT EXISTS queue(
    id INTEGER PRIMARY KEY, send_at REAL, every_min INT, from_chat INT, msg_id INT, button TEXT,
    kind TEXT DEFAULT '', body TEXT DEFAULT '', entities TEXT DEFAULT '', footer INT DEFAULT 1);
CREATE TABLE IF NOT EXISTS users(user_id INT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE);
CREATE TABLE IF NOT EXISTS content(
    id INTEGER PRIMARY KEY, cat_id INT, title TEXT, body TEXT, link TEXT, created REAL);
CREATE TABLE IF NOT EXISTS feedback(
    id INTEGER PRIMARY KEY, user_id INT, name TEXT, text TEXT, created REAL);
"""


def init_db():
    """টেবিল বানায় ও পুরনো ডাটাবেস আপগ্রেড করে। রিস্টোরের পরেও চলে।"""
    db.executescript(SCHEMA)
    cols = {row[1] for row in db.execute("PRAGMA table_info(queue)")}
    for col, ddl in (("kind", "TEXT DEFAULT ''"), ("body", "TEXT DEFAULT ''"),
                     ("entities", "TEXT DEFAULT ''"), ("footer", "INT DEFAULT 1")):
        if col not in cols:
            db.execute(f"ALTER TABLE queue ADD COLUMN {col} {ddl}")
    try:  # পুরনো সাবস্ক্রাইবাররা যেন ইউজার তালিকায় থাকে
        db.execute("INSERT OR IGNORE INTO users SELECT user_id FROM subs")
    except sqlite3.OperationalError:  # নতুন ডাটাবেসে subs নেই
        pass


init_db()


def repo_file(name: str) -> Path:
    """প্রজেক্টের সাথে আসা ডিফল্ট ফাইল (banned_words.txt, faq.json)।"""
    return Path(__file__).parent / name


def bump(name: str):
    db.execute("INSERT INTO stats VALUES(?,1) ON CONFLICT(name) DO UPDATE SET n=n+1", (name,))


def add_warning(chat_id: int, user_id: int) -> int:
    return db.execute(
        "INSERT INTO warnings VALUES(?,?,1) ON CONFLICT(chat_id,user_id) "
        "DO UPDATE SET count=count+1 RETURNING count", (chat_id, user_id)).fetchone()[0]


def get_setting(key: str, default=None):
    row = db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row[0] if row else default


def set_setting(key: str, value: str):
    db.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
               (key, value))


def get_json(key: str, default):
    """ডাটাবেসে রাখা JSON সেটিং; না থাকলে বা নষ্ট হলে default।"""
    raw = get_setting(key)
    if raw is None:
        return default
    try:
        return json.loads(raw)
    except ValueError:
        return default


def set_json(key: str, value):
    set_setting(key, json.dumps(value, ensure_ascii=False))
