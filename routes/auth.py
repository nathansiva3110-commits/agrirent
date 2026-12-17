from urllib.parse import urlparse
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, dashboard_url_for_role, login_required

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user():
        return redirect(dashboard_url_for_role(session.get("role", "farmer")))

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "")
        role = request.form.get("role", "farmer").strip()
        location = request.form.get("location", "").strip()
        preferred_lang = request.form.get("preferred_lang", session.get("lang", "en"))

        if role not in ("farmer", "owner", "operator"):
            role = "farmer"
        if preferred_lang not in ("en", "ta"):
            preferred_lang = "en"

        if not full_name or not email or not phone or len(password) < 6 or not location:
            flash("All fields are required and password must be at least 6 characters.", "danger")
            return render_template("register.html")

        existing = query_one("SELECT id FROM users WHERE email = ?", (email,))
        if existing:
            flash("An account with this email already exists.", "warning")
            return render_template("register.html")

        user_id = execute_db(
            """INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (full_name, email, phone, generate_password_hash(password), role, location, preferred_lang),
        )

        if role == "operator":
            license_no = request.form.get("license_number", "TN-AGRI-NEW").strip() or "TN-AGRI-NEW"
            specialty = request.form.get("specialty", "Tractor & Farm Machinery").strip() or "Tractor & Farm Machinery"
            try:
                exp_years = max(0, int(request.form.get("experience_years", 2) or 2))
            except ValueError:
                exp_years = 2
            execute_db(
                """INSERT INTO operators (user_id, license_number, experience_years, specialty, hourly_fee, is_available)
                   VALUES (?, ?, ?, ?, ?, 1)""",
                (user_id, license_no, exp_years, specialty, 150.0),
            )

        create_notification(
            user_id,
            "Welcome to AgriRent",
            f"Your {role} account has been created successfully.",
            "/",
        )
        flash("Registration successful! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user():
        return redirect(dashboard_url_for_role(session.get("role", "farmer")))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = query_one("SELECT * FROM users WHERE email = ?", (email,))

        if not user or not check_password_hash(user["password_hash"], password):
            flash("Invalid email or password.", "danger")
            return render_template("login.html")

        if not user["is_active"]:
            flash("Your account has been deactivated by the administrator.", "danger")
            return render_template("login.html")

        session["user_id"] = user["id"]
        session["role"] = user["role"]
        session["full_name"] = user["full_name"]
        session["lang"] = user["preferred_lang"] or "en"
        flash(f"Welcome back, {user['full_name']}!", "success")
        return redirect(dashboard_url_for_role(user["role"]))

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    lang = session.get("lang", "en")
    session.clear()
    session["lang"] = lang
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


@auth_bp.route("/set-lang/<lang_code>")
def set_language(lang_code):
    if lang_code in ("en", "ta"):
        session["lang"] = lang_code
        uid = session.get("user_id")
        if uid:
            execute_db("UPDATE users SET preferred_lang = ? WHERE id = ?", (lang_code, uid))

    next_url = request.args.get("next") or request.referrer or url_for("main.index")
    parsed = urlparse(next_url)
    if parsed.netloc and parsed.netloc != request.host:
        next_url = url_for("main.index")
    return redirect(next_url)


@auth_bp.route("/notifications/mark-read", methods=["POST"])
@login_required
def mark_notifications_read():
    execute_db("UPDATE notifications SET is_read = 1 WHERE user_id = ?", (session["user_id"],))
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": True})
    return redirect(request.referrer or dashboard_url_for_role(session["role"]))
