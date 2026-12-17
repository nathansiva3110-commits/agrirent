from functools import wraps
from flask import flash, redirect, session, url_for
from db import query_one


def current_user():
    uid = session.get("user_id")
    if not uid:
        return None
    return query_one("SELECT * FROM users WHERE id = ?", (uid,))


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user = current_user()
        if not user or not user["is_active"]:
            session.clear()
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login"))
        return fn(*args, **kwargs)

    return wrapper


def role_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = current_user()
            if not user or not user["is_active"]:
                session.clear()
                flash("Please log in to continue.", "warning")
                return redirect(url_for("auth.login"))
            if user["role"] not in roles:
                flash("You do not have permission to access this page.", "danger")
                return redirect(dashboard_url_for_role(user["role"]))
            return fn(*args, **kwargs)

        return wrapper

    return decorator


def dashboard_url_for_role(role: str) -> str:
    mapping = {
        "farmer": "farmer.dashboard",
        "owner": "owner.dashboard",
        "operator": "operator.dashboard",
        "admin": "admin.dashboard",
    }
    return url_for(mapping.get(role, "main.index"))
