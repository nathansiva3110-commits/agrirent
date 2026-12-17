import os
import sqlite3
from flask import current_app, g


def _adapt_query(sql: str, backend: str) -> str:
    """Convert ? placeholders to %s for PyMySQL when using MySQL backend."""
    if backend == "mysql":
        return sql.replace("?", "%s")
    return sql


def get_db():
    if "db" not in g:
        backend = current_app.config["DB_BACKEND"]
        if backend == "mysql":
            import pymysql
            import pymysql.cursors

            g.db = pymysql.connect(
                host=current_app.config["MYSQL_HOST"],
                port=current_app.config["MYSQL_PORT"],
                user=current_app.config["MYSQL_USER"],
                password=current_app.config["MYSQL_PASSWORD"],
                database=current_app.config["MYSQL_DATABASE"],
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False,
            )
        else:
            conn = sqlite3.connect(current_app.config["SQLITE_PATH"])
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON;")
            g.db = conn
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query_all(sql: str, params=()):
    db = get_db()
    backend = current_app.config["DB_BACKEND"]
    adapted = _adapt_query(sql, backend)
    if backend == "mysql":
        with db.cursor() as cur:
            cur.execute(adapted, params)
            return cur.fetchall()
    cur = db.execute(adapted, params)
    return [dict(row) for row in cur.fetchall()]


def query_one(sql: str, params=()):
    db = get_db()
    backend = current_app.config["DB_BACKEND"]
    adapted = _adapt_query(sql, backend)
    if backend == "mysql":
        with db.cursor() as cur:
            cur.execute(adapted, params)
            return cur.fetchone()
    cur = db.execute(adapted, params)
    row = cur.fetchone()
    return dict(row) if row else None


def execute_db(sql: str, params=()):
    db = get_db()
    backend = current_app.config["DB_BACKEND"]
    adapted = _adapt_query(sql, backend)
    if backend == "mysql":
        with db.cursor() as cur:
            cur.execute(adapted, params)
            last_id = cur.lastrowid
        db.commit()
        return last_id
    cur = db.execute(adapted, params)
    db.commit()
    return cur.lastrowid


def init_db():
    backend = current_app.config["DB_BACKEND"]
    base_dir = os.path.abspath(os.path.dirname(__file__))
    if backend == "mysql":
        import pymysql

        conn = pymysql.connect(
            host=current_app.config["MYSQL_HOST"],
            port=current_app.config["MYSQL_PORT"],
            user=current_app.config["MYSQL_USER"],
            password=current_app.config["MYSQL_PASSWORD"],
            autocommit=True,
        )
        schema_path = os.path.join(base_dir, "schema_mysql.sql")
        with open(schema_path, "r", encoding="utf-8") as f:
            statements = [s.strip() for s in f.read().split(";") if s.strip()]
        with conn.cursor() as cur:
            for stmt in statements:
                cur.execute(stmt)
        conn.close()
    else:
        db = get_db()
        schema_path = os.path.join(base_dir, "schema_sqlite.sql")
        with open(schema_path, "r", encoding="utf-8") as f:
            db.executescript(f.read())
        db.commit()


def create_notification(user_id: int, title: str, message: str, link: str = ""):
    execute_db(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (user_id, title, message, link),
    )
