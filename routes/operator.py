from datetime import datetime
from flask import Blueprint, flash, redirect, render_template, request, url_for
from db import create_notification, execute_db, query_all, query_one
from routes import current_user, role_required

operator_bp = Blueprint("operator", __name__, url_prefix="/operator")


@operator_bp.route("/dashboard")
@role_required("operator")
def dashboard():
    user = current_user()
    operator = query_one("SELECT * FROM operators WHERE user_id = ?", (user["id"],))
    assignments = []
    if operator:
        assignments = query_all(
            """SELECT a.*, b.booking_code, b.start_datetime, b.end_datetime, b.duration_units, b.rental_type,
                      b.status AS booking_status, b.notes AS booking_notes,
                      e.name AS equipment_name, e.location AS equipment_location,
                      f.full_name AS farmer_name, f.phone AS farmer_phone,
                      o.full_name AS owner_name, o.phone AS owner_phone
               FROM assignments a
               JOIN bookings b ON b.id = a.booking_id
               JOIN equipment e ON e.id = b.equipment_id
               JOIN users f ON f.id = b.farmer_id
               JOIN users o ON o.id = e.owner_id
               WHERE a.operator_id = ?
               ORDER BY a.assigned_at DESC, a.id DESC""",
            (operator["id"],),
        )

    summary = {
        "total": len(assignments),
        "pending": sum(1 for a in assignments if a["status"] == "assigned"),
        "active": sum(1 for a in assignments if a["status"] in ("accepted", "in_progress")),
        "completed": sum(1 for a in assignments if a["status"] == "completed"),
    }
    return render_template("dashboard_operator.html", operator=operator, assignments=assignments, summary=summary)


@operator_bp.route("/availability", methods=["POST"])
@role_required("operator")
def toggle_availability():
    user = current_user()
    op = query_one("SELECT * FROM operators WHERE user_id = ?", (user["id"],))
    if op:
        new_val = 0 if op["is_available"] else 1
        execute_db("UPDATE operators SET is_available = ? WHERE id = ?", (new_val, op["id"]))
        flash("Your availability status has been updated.", "success")
    return redirect(url_for("operator.dashboard"))


@operator_bp.route("/assignments/<int:assignment_id>/update", methods=["POST"])
@role_required("operator")
def update_assignment(assignment_id):
    user = current_user()
    op = query_one("SELECT * FROM operators WHERE user_id = ?", (user["id"],))
    if not op:
        flash("Operator profile not found.", "danger")
        return redirect(url_for("operator.dashboard"))

    assignment = query_one(
        """SELECT a.*, b.booking_code, b.farmer_id, e.owner_id, e.name AS equipment_name
           FROM assignments a
           JOIN bookings b ON b.id = a.booking_id
           JOIN equipment e ON e.id = b.equipment_id
           WHERE a.id = ? AND a.operator_id = ?""",
        (assignment_id, op["id"]),
    )
    if not assignment:
        flash("Assignment not found.", "danger")
        return redirect(url_for("operator.dashboard"))

    new_status = request.form.get("status", "")
    work_notes = request.form.get("work_notes", "").strip()
    if new_status not in ("accepted", "declined", "in_progress", "completed"):
        flash("Invalid assignment status.", "danger")
        return redirect(url_for("operator.dashboard"))

    now = datetime.now().strftime("%Y-%m-%d %H:%M")
    notes_to_save = work_notes if work_notes else assignment["work_notes"]
    execute_db(
        "UPDATE assignments SET status = ?, work_notes = ?, updated_at = ? WHERE id = ?",
        (new_status, notes_to_save, now, assignment_id),
    )

    if new_status in ("in_progress", "completed"):
        execute_db("UPDATE bookings SET status = ?, updated_at = ? WHERE id = ?", (new_status, now, assignment["booking_id"]))

    create_notification(
        assignment["owner_id"],
        f"Operator {new_status.replace('_', ' ').title()}",
        f"{user['full_name']} updated assignment {assignment['booking_code']} to {new_status.replace('_', ' ')}.",
        "/owner/dashboard",
    )
    create_notification(
        assignment["farmer_id"],
        f"Work Update: {new_status.replace('_', ' ').title()}",
        f"Operator {user['full_name']} marked {assignment['booking_code']} ({assignment['equipment_name']}) as {new_status.replace('_', ' ')}.",
        "/farmer/dashboard",
    )
    flash(f"Assignment {assignment['booking_code']} updated to {new_status.replace('_', ' ')}.", "success")
    return redirect(url_for("operator.dashboard"))
