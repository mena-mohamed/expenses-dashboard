import sqlite3
import pandas as pd

DB_PATH = "app.db"


def get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with get_conn() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                date TEXT NOT NULL,
                category TEXT NOT NULL,
                amount REAL NOT NULL
            )"""
        )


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
