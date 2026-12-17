import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "agrirent-dev-secret-key-2026")
    DB_BACKEND = os.environ.get("DB_BACKEND", "sqlite").lower()  # "sqlite" or "mysql"
    SQLITE_PATH = os.environ.get("SQLITE_PATH", os.path.join(BASE_DIR, "agrirent.db"))

    # MySQL configuration (AgriRent DB)
    MYSQL_HOST = os.environ.get("MYSQL_HOST", "127.0.0.1")
    MYSQL_PORT = int(os.environ.get("MYSQL_PORT", "3306"))
    MYSQL_USER = os.environ.get("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "agrirent_db")

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploads", "equipment")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5 MB max upload
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "svg"}
    DEFAULT_LANG = "en"
