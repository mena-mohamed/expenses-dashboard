
import os
import sqlite3
import hashlib
import pandas as pd

DB_PATH = "app.db"


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS users (
                username TEXT PRIMARY KEY,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL
            )"""
        )


# ---------------- الحسابات ----------------
def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt), 100_000
    ).hex()


def register_user(username, password):
    salt = os.urandom(16).hex()
    try:
        with get_conn() as conn:
            conn.execute(
                "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?)",
                (username, salt, hash_password(password, salt)),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def check_login(username, password):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT salt, password_hash FROM users WHERE username = ?",
            (username,)
        ).fetchone()

    if row is None:
        return False

    salt, stored_hash = row
    return hash_password(password, salt) == stored_hash


# ---------------- المصاريف ----------------
def add_expense(username, date, category, amount):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO expenses
            (username, date, category, amount)
            VALUES (?, ?, ?, ?)""",
            (username, str(date), category, float(amount)),
        )


def add_many(username, rows_df):
    with get_conn() as conn:
        conn.executemany(
            """INSERT INTO expenses
            (username, date, category, amount)
            VALUES (?, ?, ?, ?)""",
            [
                (username, str(r.Date), r.Category, float(r.Amount))
                for r in rows_df.itertuples()
            ],
        )


def get_expenses(username):
    with get_conn() as conn:
        df = pd.read_sql_query(
            """SELECT date AS Date,
                      category AS Category,
                      amount AS Amount
               FROM expenses
               WHERE username = ?
               ORDER BY date""",
            conn,
            params=(username,),
        )

    df["Date"] = pd.to_datetime(df["Date"])
    return df
