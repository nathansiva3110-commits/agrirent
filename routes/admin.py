import csv
from datetime import datetime
import io
from flask import Blueprint, Response, flash, redirect, render_template, request, url_for
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, role_required

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@role_required("admin")
def dashboard():
    stats = {
        "farmers": query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'farmer'")["cnt"],
        "owners": query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'owner'")["cnt"],
        "operators": query_one("SELECT COUNT(*) AS cnt FROM users WHERE role = 'operator'")["cnt"],
        "equipment": query_one("SELECT COUNT(*) AS cnt FROM equipment")["cnt"],
        "completed_bookings": query_one("SELECT COUNT(*) AS cnt FROM bookings WHERE status = 'completed'")["cnt"],
        "pending_bookings": query_one("SELECT COUNT(*) AS cnt FROM bookings WHERE status IN ('pending', 'approved')")["cnt"],
        "total_revenue": query_one("SELECT COALESCE(SUM(amount), 0) AS total FROM payments WHERE payment_status = 'paid'")["total"],
        "open_complaints": query_one("SELECT COUNT(*) AS cnt FROM complaints WHERE status IN ('open', 'in_review')")["cnt"],
    }
    users = query_all("SELECT * FROM users ORDER BY id DESC")
    equipment_list = query_all(
        """SELECT e.*, c.name_en AS category_name, u.full_name AS owner_name
           FROM equipment e
           JOIN categories c ON c.id = e.category_id
           JOIN users u ON u.id = e.owner_id
           ORDER BY CASE WHEN e.verification_status = 'pending' THEN 0 ELSE 1 END, e.id DESC"""
    )
    bookings = query_all(
        """SELECT b.*, e.name AS equipment_name, f.full_name AS farmer_name, o.full_name AS owner_name,
                  p.id AS payment_id, p.transaction_ref, p.payment_status, p.payment_method, p.refund_amount
           FROM bookings b
           JOIN equipment e ON e.id = b.equipment_id
           JOIN users f ON f.id = b.farmer_id
           JOIN users o ON o.id = e.owner_id
           LEFT JOIN payments p ON p.booking_id = b.id
           ORDER BY b.created_at DESC, b.id DESC"""
    )
    complaints = query_all(
        """SELECT c.*, u.full_name AS user_name, u.role AS user_role, b.booking_code
           FROM complaints c
           JOIN users u ON u.id = c.user_id
           LEFT JOIN bookings b ON b.id = c.booking_id
           ORDER BY CASE WHEN c.status IN ('open', 'in_review') THEN 0 ELSE 1 END, c.created_at DESC"""
    )
    return render_template(
        "dashboard_admin.html",
        stats=stats,
        users=users,
        equipment_list=equipment_list,
        bookings=bookings,
        complaints=complaints,
    )


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@role_required("admin")
def toggle_user(user_id):
    admin = current_user()
    if user_id == admin["id"]:
        flash("You cannot deactivate your own admin account.", "warning")
        return redirect(url_for("admin.dashboard"))

    target = query_one("SELECT * FROM users WHERE id = ?", (user_id,))
    if target:
        new_val = 0 if target["is_active"] else 1
        execute_db("UPDATE users SET is_active = ? WHERE id = ?", (new_val, user_id))
        flash(f"User {target['full_name']} status updated.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/equipment/<int:equipment_id>/verify", methods=["POST"])
@role_required("admin")
def verify_equipment(equipment_id):
    decision = request.form.get("decision", "")
    item = query_one("SELECT * FROM equipment WHERE id = ?", (equipment_id,))
    if not item or decision not in ("approved", "rejected"):
        flash("Invalid verification action.", "danger")
        return redirect(url_for("admin.dashboard"))

    is_verified = 1 if decision == "approved" else 0
    execute_db(
        "UPDATE equipment SET is_verified = ?, verification_status = ? WHERE id = ?",
        (is_verified, decision, equipment_id),
    )
    create_notification(
        item["owner_id"],
        f"Equipment {decision.title()}",
        f"Your listing '{item['name']}' was {decision} by the administrator.",
        "/owner/dashboard",
    )
    flash(f"Equipment '{item['name']}' marked as {decision}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/payments/<int:payment_id>/refund", methods=["POST"])
@role_required("admin")
def refund_payment(payment_id):
    payment = query_one(
        """SELECT p.*, b.booking_code FROM payments p
           JOIN bookings b ON b.id = p.booking_id WHERE p.id = ?""",
        (payment_id,),
    )
    if not payment or payment["payment_status"] != "paid":
        flash("Only paid transactions can be refunded.", "warning")
        return redirect(url_for("admin.dashboard"))

    reason = request.form.get("refund_reason", "").strip() or "Admin approved refund"
    execute_db(
        "UPDATE payments SET payment_status = 'refunded', refund_amount = ?, refund_reason = ? WHERE id = ?",
        (payment["amount"], reason, payment_id),
    )
    execute_db(
        "UPDATE bookings SET status = 'cancelled', updated_at = ? WHERE id = ?",
        (datetime.now().strftime("%Y-%m-%d %H:%M"), payment["booking_id"]),
    )
    create_notification(
        payment["farmer_id"],
        "Payment Refunded",
        f"₹{float(payment['amount']):.2f} refunded for {payment['booking_code']} ({payment['transaction_ref']}).",
        "/farmer/dashboard",
    )
    flash(f"Refund processed for {payment['transaction_ref']}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/complaints/<int:complaint_id>/resolve", methods=["POST"])
@role_required("admin")
def resolve_complaint(complaint_id):
    comp = query_one("SELECT * FROM complaints WHERE id = ?", (complaint_id,))
    status = request.form.get("status", "resolved")
    response_text = request.form.get("admin_response", "").strip()
    if not comp or status not in ("open", "in_review", "resolved", "closed"):
        flash("Invalid complaint update.", "danger")
        return redirect(url_for("admin.dashboard"))

    execute_db(
        "UPDATE complaints SET status = ?, admin_response = ?, updated_at = ? WHERE id = ?",
        (status, response_text, datetime.now().strftime("%Y-%m-%d %H:%M"), complaint_id),
    )
    create_notification(
        comp["user_id"],
        "Complaint Updated",
        f"Your complaint '{comp['subject']}' is now {status.replace('_', ' ')}.",
        "/",
    )
    flash("Complaint updated.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/reports")
@role_required("admin")
def reports():
    category_stats = query_all(
        """SELECT c.name_en, COUNT(DISTINCT e.id) AS equipment_count,
                  COUNT(b.id) AS booking_count,
                  COALESCE(SUM(CASE WHEN p.payment_status = 'paid' THEN p.amount ELSE 0 END), 0) AS revenue
           FROM categories c
           LEFT JOIN equipment e ON e.category_id = c.id
           LEFT JOIN bookings b ON b.equipment_id = e.id
           LEFT JOIN payments p ON p.booking_id = b.id
           GROUP BY c.id, c.name_en
           ORDER BY revenue DESC"""
    )
    recent_payments = query_all(
        """SELECT p.*, b.booking_code, f.full_name AS farmer_name, e.name AS equipment_name
           FROM payments p
           JOIN bookings b ON b.id = p.booking_id
           JOIN users f ON f.id = p.farmer_id
           JOIN equipment e ON e.id = b.equipment_id
           ORDER BY p.created_at DESC"""
    )
    return render_template("admin_report.html", category_stats=category_stats, recent_payments=recent_payments)


@admin_bp.route("/reports/csv")
@role_required("admin")
def export_csv():
    rows = query_all(
        """SELECT b.booking_code, f.full_name AS farmer, e.name AS equipment, o.full_name AS owner,
                  b.rental_type, b.duration_units, b.total_amount, b.status AS booking_status,
                  COALESCE(p.transaction_ref, '') AS transaction_ref,
                  COALESCE(p.payment_status, 'unpaid') AS payment_status,
                  b.start_datetime, b.end_datetime
           FROM bookings b
           JOIN users f ON f.id = b.farmer_id
           JOIN equipment e ON e.id = b.equipment_id
           JOIN users o ON o.id = e.owner_id
           LEFT JOIN payments p ON p.booking_id = b.id
           ORDER BY b.id DESC"""
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        "Booking Code", "Farmer", "Equipment", "Owner", "Rental Type", "Duration Units",
        "Total Amount (INR)", "Booking Status", "Transaction Ref", "Payment Status", "Start", "End",
    ])
    for r in rows:
        writer.writerow([
            r["booking_code"], r["farmer"], r["equipment"], r["owner"], r["rental_type"],
            r["duration_units"], r["total_amount"], r["booking_status"], r["transaction_ref"],
            r["payment_status"], r["start_datetime"], r["end_datetime"],
        ])
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=agrirent_bookings_report.csv"},
    )
