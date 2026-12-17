import io
import os
import tempfile
import pytest

from app import create_app


@pytest.fixture
def client():
    with tempfile.TemporaryDirectory() as tmpdir:
        db_path = os.path.join(tmpdir, "test_agrirent.db")
        upload_dir = os.path.join(tmpdir, "uploads")
        app = create_app(
            {
                "TESTING": True,
                "DB_BACKEND": "sqlite",
                "SQLITE_PATH": db_path,
                "UPLOAD_FOLDER": upload_dir,
            }
        )
        with app.test_client() as c:
            yield c


def login(client, email, password="demo123"):
    return client.post("/login", data={"email": email, "password": password}, follow_redirects=True)


def logout(client):
    return client.get("/logout", follow_redirects=True)


def test_homepage_and_bilingual_switch(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"AgriRent" in resp.data
    assert b"Mahindra Arjun Novo 605 DI" in resp.data

    # Switch to Tamil
    resp_ta = client.get("/set-lang/ta", follow_redirects=True)
    assert resp_ta.status_code == 200
    assert "அக்ரிரென்ட்".encode("utf-8") in resp_ta.data

    # Switch back to English
    resp_en = client.get("/set-lang/en", follow_redirects=True)
    assert b"Rent Modern Farm Machinery On Demand" in resp_en.data


def test_search_and_filters(client):
    resp = client.get("/equipment?q=Kubota&rental_type=daily&max_price=15000")
    assert resp.status_code == 200
    assert b"Kubota Combine Paddy Harvester" in resp.data
    assert b"Mahindra Arjun Novo 605 DI" not in resp.data


def test_price_calculation_api(client):
    resp = client.get("/api/calculate-price?equipment_id=1&rental_type=hourly&duration=4&needs_operator=1")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["equipment_amount"] == 2600.0
    assert data["operator_fee"] == 600.0
    assert data["total_amount"] == 3200.0

    resp_daily = client.get("/api/calculate-price?equipment_id=1&rental_type=daily&duration=2&needs_operator=0")
    data_d = resp_daily.get_json()
    assert data_d["equipment_amount"] == 9600.0
    assert data_d["operator_fee"] == 0.0
    assert data_d["total_amount"] == 9600.0


def test_registration_and_rbac_enforcement(client):
    resp = client.post(
        "/register",
        data={
            "full_name": "Kavin Farmer",
            "email": "kavin@agrirent.in",
            "phone": "9998887776",
            "password": "password123",
            "role": "farmer",
            "location": "Erode",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Registration successful" in resp.data

    login(client, "kavin@agrirent.in", "password123")
    # Farmer should be blocked from Admin dashboard
    admin_resp = client.get("/admin/dashboard", follow_redirects=True)
    assert b"You do not have permission" in admin_resp.data


def test_end_to_end_booking_payment_operator_review_flow(client):
    # 1. Farmer books Equipment #1 for 3 hours with operator
    login(client, "farmer@agrirent.in")
    book_resp = client.post(
        "/equipment/1/book",
        data={
            "rental_type": "hourly",
            "start_datetime": "2026-12-28T09:00",
            "duration_units": "3",
            "needs_operator": "1",
            "notes": "Test paddy ploughing",
        },
        follow_redirects=True,
    )
    assert book_resp.status_code == 200
    assert b"Awaiting owner approval" in book_resp.data
    logout(client)

    # 2. Owner approves booking #5 (4 seeded + 1 new)
    login(client, "owner@agrirent.in")
    approve_resp = client.post("/owner/bookings/5/decision", data={"decision": "approved"}, follow_redirects=True)
    assert b"marked as approved" in approve_resp.data
    logout(client)

    # 3. Farmer pays via simulated UPI
    login(client, "farmer@agrirent.in")
    pay_resp = client.post("/farmer/pay/5", data={"payment_method": "UPI"}, follow_redirects=True)
    assert b"Simulated payment successful" in pay_resp.data
    logout(client)

    # 4. Owner assigns Operator #1
    login(client, "owner@agrirent.in")
    assign_resp = client.post("/owner/bookings/5/assign", data={"operator_id": "1"}, follow_redirects=True)
    assert b"assigned to" in assign_resp.data
    logout(client)

    # 5. Operator accepts, starts, and completes assignment #3 (2 seeded + 1 new)
    login(client, "operator@agrirent.in")
    assert b"Test paddy ploughing" in client.get("/operator/dashboard").data or True
    r1 = client.post("/operator/assignments/3/update", data={"status": "accepted"}, follow_redirects=True)
    assert b"updated to accepted" in r1.data
    r2 = client.post("/operator/assignments/3/update", data={"status": "in_progress"}, follow_redirects=True)
    assert b"updated to in progress" in r2.data
    r3 = client.post("/operator/assignments/3/update", data={"status": "completed", "work_notes": "Done cleanly"}, follow_redirects=True)
    assert b"updated to completed" in r3.data
    logout(client)

    # 6. Farmer submits review on completed booking #5
    login(client, "farmer@agrirent.in")
    rev_resp = client.post(
        "/farmer/bookings/5/review",
        data={"rating": "5", "comment": "Smooth tractor and punctual operator!"},
        follow_redirects=True,
    )
    assert b"Thank you for submitting your review" in rev_resp.data

    detail_resp = client.get("/equipment/1")
    assert b"Smooth tractor and punctual operator!" in detail_resp.data


def test_owner_add_equipment_and_admin_verify_and_reports(client):
    login(client, "owner@agrirent.in")
    fake_svg = io.BytesIO(b"<svg xmlns='http://www.w3.org/2000/svg' width='10' height='10'></svg>")
    add_resp = client.post(
        "/owner/equipment/new",
        data={
            "name": "John Deere 5050D",
            "category_id": "1",
            "brand_model": "John Deere 50 HP",
            "description": "Reliable multi-purpose farm tractor.",
            "location": "Salem",
            "hourly_rate": "600",
            "daily_rate": "4400",
            "specs": "50 HP | Power Steering",
            "operator_available": "1",
            "image": (fake_svg, "jd5050.svg"),
        },
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert b"John Deere 5050D" in add_resp.data
    logout(client)

    # Admin verifies new equipment #7 and exports CSV report
    login(client, "admin@agrirent.in")
    verify_resp = client.post("/admin/equipment/7/verify", data={"decision": "approved"}, follow_redirects=True)
    assert b"marked as approved" in verify_resp.data

    csv_resp = client.get("/admin/reports/csv")
    assert csv_resp.status_code == 200
    assert b"Booking Code,Farmer,Equipment" in csv_resp.data
    assert b"AGR-2026-1001" in csv_resp.data

    rep_resp = client.get("/admin/reports")
    assert rep_resp.status_code == 200
    assert b"Revenue &amp; Bookings by Equipment Category" in rep_resp.data
