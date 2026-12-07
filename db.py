import sqlite3

DB_PATH = "meghapips.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                is_premium INTEGER NOT NULL DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS premium_requests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_user(user_id: int, username: str | None, first_name: str | None):
    conn = get_conn()
    try:
        conn.execute(
            "INSERT INTO users (user_id, username, first_name) VALUES (?, ?, ?) "
            "ON CONFLICT(user_id) DO UPDATE SET username=excluded.username, first_name=excluded.first_name",
            (user_id, username, first_name),
        )
        conn.commit()
    finally:
        conn.close()


def get_user(user_id: int):
    conn = get_conn()
    try:
        return conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,)).fetchone()
    finally:
        conn.close()


def is_premium(user_id: int) -> bool:
    row = get_user(user_id)
    return bool(row and row["is_premium"])


def set_premium(user_id: int, value: bool):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE users SET is_premium = ? WHERE user_id = ?",
            (1 if value else 0, user_id),
        )
        conn.commit()
    finally:
        conn.close()


def add_premium_request(user_id: int) -> int:
    conn = get_conn()
    try:
        cur = conn.execute(
            "INSERT INTO premium_requests (user_id, status) VALUES (?, 'pending')",
            (user_id,),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def get_premium_request(request_id: int):
    conn = get_conn()
    try:
        return conn.execute(
            "SELECT * FROM premium_requests WHERE id = ?", (request_id,)
        ).fetchone()
    finally:
        conn.close()


def set_request_status(request_id: int, status: str):
    conn = get_conn()
    try:
        conn.execute(
            "UPDATE premium_requests SET status = ? WHERE id = ?",
            (status, request_id),
        )
        conn.commit()
    finally:
        conn.close()


def add_signal(kind: str, text: str) -> int:
    conn = get_conn()
    try:
        cur = conn.execute("INSERT INTO signals (kind, text) VALUES (?, ?)", (kind, text))
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_signals(limit: int = 10):
    conn = get_conn()
    try:
        return conn.execute(
            "SELECT * FROM signals ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    finally:
        conn.close()


def list_users(limit: int = 1000):
    conn = get_conn()
    try:
        return conn.execute("SELECT * FROM users ORDER BY user_id LIMIT ?", (limit,)).fetchall()
    finally:
        conn.close()


def count_users() -> int:
    conn = get_conn()
    try:
        row = conn.execute("SELECT COUNT(*) AS n FROM users").fetchone()
        return int(row["n"])
    finally:
        conn.close()
