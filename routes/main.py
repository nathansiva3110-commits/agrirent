from datetime import datetime, timedelta
import uuid
from flask import Blueprint, flash, jsonify, redirect, render_template, request, session, url_for
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, login_required

main_bp = Blueprint("main", __name__)

OPERATOR_HOURLY_RATE = 150.0
OPERATOR_DAILY_RATE = 1200.0


def compute_rental_quote(equipment: dict, rental_type: str, duration_units: int, needs_operator: bool):
    duration_units = max(1, duration_units)
    if rental_type == "daily":
        unit_rate = float(equipment["daily_rate"])
        op_rate = OPERATOR_DAILY_RATE if (needs_operator and equipment["operator_available"]) else 0.0
    else:
        rental_type = "hourly"
        unit_rate = float(equipment["hourly_rate"])
        op_rate = OPERATOR_HOURLY_RATE if (needs_operator and equipment["operator_available"]) else 0.0

    equipment_amount = round(unit_rate * duration_units, 2)
    operator_fee = round(op_rate * duration_units, 2)
    total_amount = round(equipment_amount + operator_fee, 2)
    return {
        "rental_type": rental_type,
        "duration_units": duration_units,
        "unit_rate": unit_rate,
        "equipment_amount": equipment_amount,
        "operator_fee": operator_fee,
        "total_amount": total_amount,
    }


@main_bp.route("/")
def index():
    categories = query_all("SELECT * FROM categories ORDER BY id ASC")
    featured = query_all(
        """SELECT e.*, c.name_en AS category_name_en, c.name_ta AS category_name_ta,
                  u.full_name AS owner_name,
                  COALESCE((SELECT ROUND(AVG(r.rating), 1) FROM reviews r WHERE r.equipment_id = e.id), 0) AS avg_rating,
                  (SELECT COUNT(*) FROM reviews r WHERE r.equipment_id = e.id) AS review_count
           FROM equipment e
           JOIN categories c ON c.id = e.category_id
           JOIN users u ON u.id = e.owner_id
           WHERE e.is_verified = 1 AND e.is_available = 1
           ORDER BY e.id ASC LIMIT 6"""
    )
    stats = {
        "equipment_count": query_one("SELECT COUNT(*) AS cnt FROM equipment WHERE is_verified = 1")["cnt"],
        "farmer_count": query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'farmer'")["cnt"],
        "owner_count": query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'owner'")["cnt"],
        "completed_bookings": query_one("SELECT COUNT(*) AS cnt FROM bookings WHERE status = 'completed'")["cnt"],
    }
    return render_template("index.html", categories=categories, featured=featured, stats=stats)


@main_bp.route("/equipment")
def equipment_list():
    q = request.args.get("q", "").strip()
    category_id = request.args.get("category", "").strip()
    location = request.args.get("location", "").strip()
    rental_type = request.args.get("rental_type", "hourly").strip()
    max_price = request.args.get("max_price", "").strip()
    available_only = request.args.get("available_only", "1")

    sql = """
        SELECT e.*, c.name_en AS category_name_en, c.name_ta AS category_name_ta,
               u.full_name AS owner_name,
               COALESCE((SELECT ROUND(AVG(r.rating), 1) FROM reviews r WHERE r.equipment_id = e.id), 0) AS avg_rating,
               (SELECT COUNT(*) FROM reviews r WHERE r.equipment_id = e.id) AS review_count
        FROM equipment e
        JOIN categories c ON c.id = e.category_id
        JOIN users u ON u.id = e.owner_id
        WHERE e.is_verified = 1
    """
    params = []

    if q:
        sql += " AND (LOWER(e.name) LIKE ? OR LOWER(e.brand_model) LIKE ? OR LOWER(e.description) LIKE ?)"
        like_q = f"%{q.lower()}%"
        params.extend([like_q, like_q, like_q])
    if category_id.isdigit():
        sql += " AND e.category_id = ?"
        params.append(int(category_id))
    if location:
        sql += " AND LOWER(e.location) LIKE ?"
        params.append(f"%{location.lower()}%")
    if available_only == "1":
        sql += " AND e.is_available = 1"
    if max_price:
        try:
            mp = float(max_price)
            rate_col = "e.daily_rate" if rental_type == "daily" else "e.hourly_rate"
            sql += f" AND {rate_col} <= ?"
            params.append(mp)
        except ValueError:
            pass

    sql += " ORDER BY e.is_available DESC, e.id DESC"
    items = query_all(sql, tuple(params))
    categories = query_all("SELECT * FROM categories ORDER BY id ASC")
    locations = [r["location"] for r in query_all("SELECT DISTINCT location FROM equipment WHERE is_verified = 1 ORDER BY location")]
    return render_template(
        "equipment_list.html",
        items=items,
        categories=categories,
        locations=locations,
        filters={
            "q": q,
            "category": category_id,
            "location": location,
            "rental_type": rental_type,
            "max_price": max_price,
            "available_only": available_only,
        },
    )


@main_bp.route("/equipment/<int:equipment_id>")
def equipment_detail(equipment_id):
    item = query_one(
        """SELECT e.*, c.name_en AS category_name_en, c.name_ta AS category_name_ta,
                  u.full_name AS owner_name, u.phone AS owner_phone, u.location AS owner_location
           FROM equipment e
           JOIN categories c ON c.id = e.category_id
           JOIN users u ON u.id = e.owner_id
           WHERE e.id = ?""",
        (equipment_id,),
    )
    if not item:
        flash("Equipment not found.", "warning")
        return redirect(url_for("main.equipment_list"))

    reviews = query_all(
        """SELECT r.*, u.full_name AS farmer_name
           FROM reviews r
           JOIN users u ON u.id = r.farmer_id
           WHERE r.equipment_id = ?
           ORDER BY r.created_at DESC""",
        (equipment_id,),
    )
    avg_rating = round(sum(r["rating"] for r in reviews) / len(reviews), 1) if reviews else 0
    default_start = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%dT08:00")
    return render_template(
        "equipment_detail.html",
        item=item,
        reviews=reviews,
        avg_rating=avg_rating,
        default_start=default_start,
        op_hourly=OPERATOR_HOURLY_RATE,
        op_daily=OPERATOR_DAILY_RATE,
    )


@main_bp.route("/api/calculate-price")
def api_calculate_price():
    equip_id = request.args.get("equipment_id", type=int)
    rental_type = request.args.get("rental_type", "hourly")
    duration = request.args.get("duration", default=1, type=int)
    needs_operator = request.args.get("needs_operator", "0") == "1"

    item = query_one("SELECT * FROM equipment WHERE id = ?", (equip_id,))
    if not item:
        return jsonify({"error": "Equipment not found"}), 404
    quote = compute_rental_quote(item, rental_type, duration, needs_operator)
    return jsonify(quote)


@main_bp.route("/equipment/<int:equipment_id>/book", methods=["POST"])
@login_required
def create_booking(equipment_id):
    user = current_user()
    if user["role"] != "farmer":
        flash("Only registered farmers can submit equipment booking requests.", "warning")
        return redirect(url_for("main.equipment_detail", equipment_id=equipment_id))

    item = query_one("SELECT * FROM equipment WHERE id = ?", (equipment_id,))
    if not item or not item["is_verified"] or not item["is_available"]:
        flash("This equipment is currently unavailable for booking.", "danger")
        return redirect(url_for("main.equipment_detail", equipment_id=equipment_id))

    rental_type = request.form.get("rental_type", "hourly")
    start_str = request.form.get("start_datetime", "").strip()
    try:
        duration_units = int(request.form.get("duration_units", 1))
    except ValueError:
        duration_units = 1
    needs_operator = request.form.get("needs_operator") == "1"
    notes = request.form.get("notes", "").strip()

    if duration_units < 1 or duration_units > 720 or not start_str:
        flash("Please provide a valid start date/time and rental duration.", "danger")
        return redirect(url_for("main.equipment_detail", equipment_id=equipment_id))

    try:
        normalized = start_str.replace("T", " ")
        start_dt = datetime.strptime(normalized[:16], "%Y-%m-%d %H:%M")
    except ValueError:
        flash("Invalid start date/time format.", "danger")
        return redirect(url_for("main.equipment_detail", equipment_id=equipment_id))

    end_dt = start_dt + (timedelta(days=duration_units) if rental_type == "daily" else timedelta(hours=duration_units))
    quote = compute_rental_quote(item, rental_type, duration_units, needs_operator)

    booking_code = f"AGR-{datetime.now().strftime('%Y')}-{uuid.uuid4().hex[:6].upper()}"
    execute_db(
        """INSERT INTO bookings
           (booking_code, farmer_id, equipment_id, rental_type, start_datetime, end_datetime,
            duration_units, needs_operator, equipment_amount, operator_fee, total_amount, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
        (
            booking_code,
            user["id"],
            item["id"],
            quote["rental_type"],
            start_dt.strftime("%Y-%m-%d %H:%M"),
            end_dt.strftime("%Y-%m-%d %H:%M"),
            quote["duration_units"],
            1 if (needs_operator and item["operator_available"]) else 0,
            quote["equipment_amount"],
            quote["operator_fee"],
            quote["total_amount"],
            notes,
        ),
    )

    create_notification(
        item["owner_id"],
        "New Booking Request",
        f"{user['full_name']} requested {item['name']} ({booking_code}) for ₹{quote['total_amount']:.2f}.",
        "/owner/dashboard",
    )
    flash(f"Booking request {booking_code} submitted! Awaiting owner approval.", "success")
    return redirect(url_for("farmer.dashboard"))
