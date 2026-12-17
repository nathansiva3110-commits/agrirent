from datetime import datetime
import uuid
from flask import Blueprint, flash, redirect, render_template, request, url_for
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, role_required

farmer_bp = Blueprint("farmer", __name__, url_prefix="/farmer")


@farmer_bp.route("/dashboard")
@role_required("farmer")
def dashboard():
    user = current_user()
    bookings = query_all(
        """SELECT b.*, e.name AS equipment_name, e.location AS equipment_location, e.image_path,
                  u.full_name AS owner_name, u.phone AS owner_phone,
                  p.payment_status, p.transaction_ref, p.payment_method, p.paid_at,
                  a.status AS assignment_status, op_u.full_name AS operator_name, op_u.phone AS operator_phone,
                  r.id AS review_id, r.rating AS review_rating
           FROM bookings b
           JOIN equipment e ON e.id = b.equipment_id
           JOIN users u ON u.id = e.owner_id
           LEFT JOIN payments p ON p.booking_id = b.id
           LEFT JOIN assignments a ON a.booking_id = b.id
           LEFT JOIN operators op ON op.id = a.operator_id
           LEFT JOIN users op_u ON op_u.id = op.user_id
           LEFT JOIN reviews r ON r.booking_id = b.id
           WHERE b.farmer_id = ?
           ORDER BY b.created_at DESC, b.id DESC""",
        (user["id"],),
    )
    complaints = query_all(
        """SELECT c.*, b.booking_code
           FROM complaints c
           LEFT JOIN bookings b ON b.id = c.booking_id
           WHERE c.user_id = ?
           ORDER BY c.created_at DESC""",
        (user["id"],),
    )
    summary = {
        "total": len(bookings),
        "pending": sum(1 for b in bookings if b["status"] in ("pending", "approved")),
        "active": sum(1 for b in bookings if b["status"] in ("confirmed", "in_progress")),
        "completed": sum(1 for b in bookings if b["status"] == "completed"),
        "spent": sum(float(b["total_amount"]) for b in bookings if b["payment_status"] == "paid"),
    }
    return render_template("dashboard_farmer.html", bookings=bookings, complaints=complaints, summary=summary)


@farmer_bp.route("/pay/<int:booking_id>", methods=["GET", "POST"])
@role_required("farmer")
def pay_booking(booking_id):
    user = current_user()
    booking = query_one(
        """SELECT b.*, e.name AS equipment_name, e.owner_id, u.full_name AS owner_name,
                  p.id AS payment_id, p.payment_status, p.transaction_ref, p.payment_method, p.paid_at
           FROM bookings b
           JOIN equipment e ON e.id = b.equipment_id
           JOIN users u ON u.id = e.owner_id
           LEFT JOIN payments p ON p.booking_id = b.id
           WHERE b.id = ? AND b.farmer_id = ?""",
        (booking_id, user["id"]),
    )
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("farmer.dashboard"))

    if request.method == "POST":
        if booking["status"] != "approved":
            flash("Payment can only be made for approved bookings.", "warning")
            return redirect(url_for("farmer.dashboard"))
        if booking["payment_status"] == "paid":
            flash("This booking is already paid.", "info")
            return redirect(url_for("farmer.pay_booking", booking_id=booking_id))

        method = request.form.get("payment_method", "UPI")
        if method not in ("UPI", "Card", "NetBanking", "Cash"):
            method = "UPI"

        txn_ref = f"TXN-AGR-{uuid.uuid4().hex[:8].upper()}"
        paid_at = datetime.now().strftime("%Y-%m-%d %H:%M")

        execute_db(
            """INSERT INTO payments (booking_id, farmer_id, transaction_ref, amount, payment_method, payment_status, paid_at)
               VALUES (?, ?, ?, ?, ?, 'paid', ?)""",
            (booking["id"], user["id"], txn_ref, booking["total_amount"], method, paid_at),
        )
        execute_db("UPDATE bookings SET status = 'confirmed', updated_at = ? WHERE id = ?", (paid_at, booking["id"]))
        create_notification(
            booking["owner_id"],
            "Payment Received",
            f"Farmer {user['full_name']} paid ₹{float(booking['total_amount']):.2f} ({txn_ref}) for {booking['booking_code']}.",
            "/owner/dashboard",
        )
        flash(f"Simulated payment successful! Reference: {txn_ref}", "success")
        return redirect(url_for("farmer.pay_booking", booking_id=booking_id))

    return render_template("payment.html", booking=booking)


@farmer_bp.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
@role_required("farmer")
def cancel_booking(booking_id):
    user = current_user()
    booking = query_one(
        """SELECT b.*, e.owner_id FROM bookings b
           JOIN equipment e ON e.id = b.equipment_id
           WHERE b.id = ? AND b.farmer_id = ?""",
        (booking_id, user["id"]),
    )
    if not booking:
        flash("Booking not found.", "danger")
        return redirect(url_for("farmer.dashboard"))
    if booking["status"] not in ("pending", "approved"):
        flash("Only pending or unpaid approved bookings can be cancelled directly.", "warning")
        return redirect(url_for("farmer.dashboard"))

    execute_db("UPDATE bookings SET status = 'cancelled', updated_at = ? WHERE id = ?", (datetime.now().strftime("%Y-%m-%d %H:%M"), booking_id))
    create_notification(
        booking["owner_id"],
        "Booking Cancelled",
        f"Booking {booking['booking_code']} was cancelled by {user['full_name']}.",
        "/owner/dashboard",
    )
    flash(f"Booking {booking['booking_code']} cancelled.", "info")
    return redirect(url_for("farmer.dashboard"))


@farmer_bp.route("/bookings/<int:booking_id>/review", methods=["POST"])
@role_required("farmer")
def submit_review(booking_id):
    user = current_user()
    booking = query_one("SELECT * FROM bookings WHERE id = ? AND farmer_id = ?", (booking_id, user["id"]))
    if not booking or booking["status"] != "completed":
        flash("You can only review completed bookings.", "warning")
        return redirect(url_for("farmer.dashboard"))

    existing = query_one("SELECT id FROM reviews WHERE booking_id = ?", (booking_id,))
    if existing:
        flash("You have already reviewed this booking.", "info")
        return redirect(url_for("farmer.dashboard"))

    try:
        rating = max(1, min(5, int(request.form.get("rating", 5))))
    except ValueError:
        rating = 5
    comment = request.form.get("comment", "").strip() or "Good equipment and reliable service."

    execute_db(
        "INSERT INTO reviews (booking_id, equipment_id, farmer_id, rating, comment) VALUES (?, ?, ?, ?, ?)",
        (booking_id, booking["equipment_id"], user["id"], rating, comment),
    )
    flash("Thank you for submitting your review!", "success")
    return redirect(url_for("farmer.dashboard"))


@farmer_bp.route("/complaints", methods=["POST"])
@role_required("farmer")
def submit_complaint():
    user = current_user()
    subject = request.form.get("subject", "").strip()
    description = request.form.get("description", "").strip()
    booking_id = request.form.get("booking_id", type=int)

    if not subject or not description:
        flash("Subject and description are required to file a complaint.", "danger")
        return redirect(url_for("farmer.dashboard"))

    if booking_id:
        owned = query_one("SELECT id FROM bookings WHERE id = ? AND farmer_id = ?", (booking_id, user["id"]))
        if not owned:
            booking_id = None

    execute_db(
        "INSERT INTO complaints (user_id, booking_id, subject, description, status) VALUES (?, ?, ?, ?, 'open')",
        (user["id"], booking_id, subject, description),
    )
    admins = query_all("SELECT id FROM users WHERE role = 'admin'")
    for admin in admins:
        create_notification(admin["id"], "New Support Complaint", f"{user['full_name']}: {subject}", "/admin/dashboard")

    flash("Your complaint has been submitted to the administrator.", "success")
    return redirect(url_for("farmer.dashboard"))
