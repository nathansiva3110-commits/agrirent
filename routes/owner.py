from datetime import datetime
import os
import uuid
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from werkzeug.utils import secure_filename
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, role_required

owner_bp = Blueprint("owner", __name__, url_prefix="/owner")

CATEGORY_DEFAULT_IMAGES = {
    "Tractor": "uploads/equipment/tractor.svg",
    "Harvester": "uploads/equipment/harvester.svg",
    "Rotavator": "uploads/equipment/rotavator.svg",
    "Seed Drill": "uploads/equipment/seed_drill.svg",
    "Cultivator": "uploads/equipment/cultivator.svg",
    "Sprayer": "uploads/equipment/sprayer.svg",
}


def _save_equipment_image(file_storage, category_name: str, fallback: str = "") -> str:
    if file_storage and file_storage.filename:
        ext = file_storage.filename.rsplit(".", 1)[-1].lower() if "." in file_storage.filename else ""
        if ext in current_app.config["ALLOWED_EXTENSIONS"]:
            safe_name = f"{uuid.uuid4().hex[:8]}_{secure_filename(file_storage.filename)}"
            upload_dir = current_app.config["UPLOAD_FOLDER"]
            os.makedirs(upload_dir, exist_ok=True)
            file_storage.save(os.path.join(upload_dir, safe_name))
            return f"uploads/equipment/{safe_name}"
    if fallback:
        return fallback
    return CATEGORY_DEFAULT_IMAGES.get(category_name, "uploads/equipment/tractor.svg")


@owner_bp.route("/dashboard")
@role_required("owner")
def dashboard():
    user = current_user()
    equipment_list = query_all(
        """SELECT e.*, c.name_en AS category_name_en, c.name_ta AS category_name_ta
           FROM equipment e
           JOIN categories c ON c.id = e.category_id
           WHERE e.owner_id = ?
           ORDER BY e.id DESC""",
        (user["id"],),
    )
    bookings = query_all(
        """SELECT b.*, e.name AS equipment_name, e.id AS equip_id,
                  f.full_name AS farmer_name, f.phone AS farmer_phone, f.location AS farmer_location,
                  p.payment_status, p.transaction_ref,
                  a.id AS assignment_id, a.status AS assignment_status, a.operator_id,
                  op_u.full_name AS operator_name
           FROM bookings b
           JOIN equipment e ON e.id = b.equipment_id
           JOIN users f ON f.id = b.farmer_id
           LEFT JOIN payments p ON p.booking_id = b.id
           LEFT JOIN assignments a ON a.booking_id = b.id
           LEFT JOIN operators op ON op.id = a.operator_id
           LEFT JOIN users op_u ON op_u.id = op.user_id
           WHERE e.owner_id = ?
           ORDER BY b.created_at DESC, b.id DESC""",
        (user["id"],),
    )
    operators = query_all(
        """SELECT op.*, u.full_name, u.phone, u.location
           FROM operators op
           JOIN users u ON u.id = op.user_id
           WHERE op.is_available = 1 AND u.is_active = 1
           ORDER BY u.full_name ASC"""
    )
    summary = {
        "equipment_count": len(equipment_list),
        "pending_requests": sum(1 for b in bookings if b["status"] == "pending"),
        "active_bookings": sum(1 for b in bookings if b["status"] in ("approved", "confirmed", "in_progress")),
        "revenue": sum(float(b["total_amount"]) for b in bookings if b["payment_status"] == "paid"),
    }
    return render_template(
        "dashboard_owner.html",
        equipment_list=equipment_list,
        bookings=bookings,
        operators=operators,
        summary=summary,
    )


@owner_bp.route("/equipment/new", methods=["GET", "POST"])
@role_required("owner")
def add_equipment():
    user = current_user()
    categories = query_all("SELECT * FROM categories ORDER BY id ASC")

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_id = request.form.get("category_id", type=int)
        brand_model = request.form.get("brand_model", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        specs = request.form.get("specs", "").strip()
        operator_available = 1 if request.form.get("operator_available") == "1" else 0
        try:
            hourly_rate = float(request.form.get("hourly_rate", 0))
            daily_rate = float(request.form.get("daily_rate", 0))
        except ValueError:
            hourly_rate = daily_rate = 0

        if not name or not category_id or not brand_model or not location or hourly_rate <= 0 or daily_rate <= 0:
            flash("Please fill in all required equipment details with valid positive rates.", "danger")
            return render_template("equipment_form.html", categories=categories, item=None)

        cat = query_one("SELECT * FROM categories WHERE id = ?", (category_id,))
        image_path = _save_equipment_image(request.files.get("image"), cat["name_en"] if cat else "Tractor")

        execute_db(
            """INSERT INTO equipment
               (owner_id, category_id, name, brand_model, description, location, hourly_rate, daily_rate,
                image_path, operator_available, is_available, is_verified, verification_status, specs)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, 0, 'pending', ?)""",
            (user["id"], category_id, name, brand_model, description or brand_model, location, hourly_rate, daily_rate, image_path, operator_available, specs),
        )
        admins = query_all("SELECT id FROM users WHERE role = 'admin'")
        for admin in admins:
            create_notification(admin["id"], "New Equipment Listed", f"{user['full_name']} listed '{name}' for verification.", "/admin/dashboard")

        flash(f"Equipment '{name}' added! It will appear publicly once verified by Admin.", "success")
        return redirect(url_for("owner.dashboard"))

    return render_template("equipment_form.html", categories=categories, item=None)


@owner_bp.route("/equipment/<int:equipment_id>/edit", methods=["GET", "POST"])
@role_required("owner")
def edit_equipment(equipment_id):
    user = current_user()
    item = query_one("SELECT * FROM equipment WHERE id = ? AND owner_id = ?", (equipment_id, user["id"]))
    if not item:
        flash("Equipment not found.", "danger")
        return redirect(url_for("owner.dashboard"))

    categories = query_all("SELECT * FROM categories ORDER BY id ASC")
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        category_id = request.form.get("category_id", type=int)
        brand_model = request.form.get("brand_model", "").strip()
        description = request.form.get("description", "").strip()
        location = request.form.get("location", "").strip()
        specs = request.form.get("specs", "").strip()
        operator_available = 1 if request.form.get("operator_available") == "1" else 0
        try:
            hourly_rate = float(request.form.get("hourly_rate", 0))
            daily_rate = float(request.form.get("daily_rate", 0))
        except ValueError:
            hourly_rate = daily_rate = 0

        if not name or not category_id or not brand_model or not location or hourly_rate <= 0 or daily_rate <= 0:
            flash("Please provide valid details and positive rates.", "danger")
            return render_template("equipment_form.html", categories=categories, item=item)

        cat = query_one("SELECT * FROM categories WHERE id = ?", (category_id,))
        image_path = _save_equipment_image(request.files.get("image"), cat["name_en"] if cat else "Tractor", fallback=item["image_path"])

        execute_db(
            """UPDATE equipment
               SET category_id = ?, name = ?, brand_model = ?, description = ?, location = ?,
                   hourly_rate = ?, daily_rate = ?, image_path = ?, operator_available = ?, specs = ?
               WHERE id = ? AND owner_id = ?""",
            (category_id, name, brand_model, description or brand_model, location, hourly_rate, daily_rate, image_path, operator_available, specs, equipment_id, user["id"]),
        )
        flash("Equipment updated successfully.", "success")
        return redirect(url_for("owner.dashboard"))

    return render_template("equipment_form.html", categories=categories, item=item)


@owner_bp.route("/equipment/<int:equipment_id>/toggle", methods=["POST"])
@role_required("owner")
def toggle_availability(equipment_id):
    user = current_user()
    item = query_one("SELECT * FROM equipment WHERE id = ? AND owner_id = ?", (equipment_id, user["id"]))
    if item:
        new_val = 0 if item["is_available"] else 1
        execute_db("UPDATE equipment SET is_available = ? WHERE id = ?", (new_val, equipment_id))
        flash("Equipment availability updated.", "success")
    return redirect(url_for("owner.dashboard"))


@owner_bp.route("/bookings/<int:booking_id>/decision", methods=["POST"])
@role_required("owner")
def booking_decision(booking_id):
    user = current_user()
    booking = query_one(
        """SELECT b.*, e.owner_id, e.name AS equipment_name
           FROM bookings b JOIN equipment e ON e.id = b.equipment_id
           WHERE b.id = ? AND e.owner_id = ?""",
        (booking_id, user["id"]),
    )
    if not booking or booking["status"] != "pending":
        flash("Pending booking not found.", "warning")
        return redirect(url_for("owner.dashboard"))

    decision = request.form.get("decision", "")
    if decision not in ("approved", "rejected"):
        flash("Invalid decision.", "danger")
        return redirect(url_for("owner.dashboard"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    execute_db("UPDATE bookings SET status = ?, updated_at = ? WHERE id = ?", (decision, now, booking_id))
    create_notification(
        booking["farmer_id"],
        f"Booking {decision.title()}",
        f"Your booking {booking['booking_code']} for {booking['equipment_name']} was {decision}.",
        "/farmer/dashboard",
    )
    flash(f"Booking {booking['booking_code']} marked as {decision}.", "success")
    return redirect(url_for("owner.dashboard"))


@owner_bp.route("/bookings/<int:booking_id>/assign", methods=["POST"])
@role_required("owner")
def assign_operator(booking_id):
    user = current_user()
    booking = query_one(
        """SELECT b.*, e.owner_id, e.name AS equipment_name
           FROM bookings b JOIN equipment e ON e.id = b.equipment_id
           WHERE b.id = ? AND e.owner_id = ?""",
        (booking_id, user["id"]),
    )
    if not booking or booking["status"] not in ("approved", "confirmed", "in_progress"):
        flash("Operators can only be assigned to approved or confirmed bookings.", "warning")
        return redirect(url_for("owner.dashboard"))

    operator_id = request.form.get("operator_id", type=int)
    work_notes = request.form.get("work_notes", "").strip() or f"Operate {booking['equipment_name']} on schedule."
    op = query_one("SELECT op.*, u.full_name FROM operators op JOIN users u ON u.id = op.user_id WHERE op.id = ?", (operator_id,))
    if not op:
        flash("Please select a valid operator.", "danger")
        return redirect(url_for("owner.dashboard"))

    existing = query_one("SELECT id FROM assignments WHERE booking_id = ?", (booking_id,))
    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    if existing:
        execute_db(
            "UPDATE assignments SET operator_id = ?, assigned_by = ?, status = 'assigned', work_notes = ?, updated_at = ? WHERE booking_id = ?",
            (operator_id, user["id"], work_notes, now, booking_id),
        )
    else:
        execute_db(
            "INSERT INTO assignments (booking_id, operator_id, assigned_by, status, work_notes) VALUES (?, ?, ?, 'assigned', ?)",
            (booking_id, operator_id, user["id"], work_notes),
        )

    create_notification(
        op["user_id"],
        "New Assignment",
        f"You were assigned to {booking['booking_code']} ({booking['equipment_name']}).",
        "/operator/dashboard",
    )
    create_notification(
        booking["farmer_id"],
        "Operator Assigned",
        f"Operator {op['full_name']} has been assigned to booking {booking['booking_code']}.",
        "/farmer/dashboard",
    )
    flash(f"Operator {op['full_name']} assigned to {booking['booking_code']}.", "success")
    return redirect(url_for("owner.dashboard"))


@owner_bp.route("/bookings/<int:booking_id>/status", methods=["POST"])
@role_required("owner")
def update_booking_status(booking_id):
    user = current_user()
    booking = query_one(
        """SELECT b.*, e.owner_id, e.name AS equipment_name
           FROM bookings b JOIN equipment e ON e.id = b.equipment_id
           WHERE b.id = ? AND e.owner_id = ?""",
        (booking_id, user["id"]),
    )
    new_status = request.form.get("status", "")
    if not booking or new_status not in ("in_progress", "completed"):
        flash("Invalid status transition.", "warning")
        return redirect(url_for("owner.dashboard"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    execute_db("UPDATE bookings SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, booking_id))
    create_notification(
        booking["farmer_id"],
        f"Booking {new_status.replace('_', ' ').title()}",
        f"Your booking {booking['booking_code']} is now {new_status.replace('_', ' ')}.",
        "/farmer/dashboard",
    )
    flash(f"Booking {booking['booking_code']} updated to {new_status}.", "success")
    return redirect(url_for("owner.dashboard"))
