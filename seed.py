import os
from werkzeug.security import generate_password_hash
from db import execute_db, query_one


SVG_TEMPLATES = {
    "tractor.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e8f5e9"/><stop offset="100%" stop-color="#c8e6c9"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="310" width="640" height="90" fill="#8d6e63"/>
  <rect y="300" width="640" height="16" fill="#558b2f"/>
  <g transform="translate(130,115)">
    <rect x="70" y="65" width="180" height="75" rx="10" fill="#2e7d32"/>
    <rect x="210" y="15" width="105" height="95" rx="12" fill="#388e3c"/>
    <rect x="225" y="28" width="75" height="48" rx="6" fill="#e1f5fe"/>
    <rect x="95" y="35" width="18" height="35" rx="4" fill="#37474f"/>
    <rect x="90" y="28" width="28" height="10" rx="3" fill="#263238"/>
    <rect x="55" y="80" width="30" height="48" rx="5" fill="#fbc02d"/>
    <circle cx="265" cy="145" r="56" fill="#263238"/>
    <circle cx="265" cy="145" r="30" fill="#fbc02d"/>
    <circle cx="265" cy="145" r="10" fill="#37474f"/>
    <circle cx="105" cy="160" r="36" fill="#263238"/>
    <circle cx="105" cy="160" r="18" fill="#fbc02d"/>
    <circle cx="105" cy="160" r="6" fill="#37474f"/>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#1b5e20">Heavy Duty Farm Tractor</text>
</svg>""",
    "harvester.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#fff8e1"/><stop offset="100%" stop-color="#ffecb3"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="310" width="640" height="90" fill="#795548"/>
  <rect y="300" width="640" height="16" fill="#f9a825"/>
  <g transform="translate(100,115)">
    <polygon points="80,60 320,40 340,130 70,130" fill="#f57f17"/>
    <rect x="235" y="15" width="90" height="60" rx="8" fill="#37474f"/>
    <rect x="248" y="25" width="64" height="36" rx="4" fill="#b3e5fc"/>
    <rect x="20" y="110" width="90" height="32" rx="6" fill="#d84315"/>
    <circle cx="50" cy="126" r="22" fill="#ffd54f" stroke="#bf360c" stroke-width="4"/>
    <circle cx="155" cy="155" r="46" fill="#263238"/>
    <circle cx="155" cy="155" r="22" fill="#ffd54f"/>
    <circle cx="305" cy="162" r="34" fill="#263238"/>
    <circle cx="305" cy="162" r="16" fill="#ffd54f"/>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#e65100">Combine Paddy Harvester</text>
</svg>""",
    "rotavator.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#fbe9e7"/><stop offset="100%" stop-color="#ffccbc"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="305" width="640" height="95" fill="#6d4c41"/>
  <g transform="translate(130,130)">
    <rect x="40" y="55" width="300" height="65" rx="12" fill="#d84315"/>
    <polygon points="160,55 190,10 220,55" fill="#bf360c"/>
    <rect x="60" y="120" width="260" height="22" rx="6" fill="#37474f"/>
    <g fill="#cfd8dc">
      <rect x="75" y="135" width="12" height="32" rx="3"/><rect x="115" y="135" width="12" height="32" rx="3"/>
      <rect x="155" y="135" width="12" height="32" rx="3"/><rect x="195" y="135" width="12" height="32" rx="3"/>
      <rect x="235" y="135" width="12" height="32" rx="3"/><rect x="275" y="135" width="12" height="32" rx="3"/>
    </g>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#bf360c">Rotary Tiller / Rotavator</text>
</svg>""",
    "seed_drill.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e3f2fd"/><stop offset="100%" stop-color="#bbdefb"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="305" width="640" height="95" fill="#795548"/>
  <rect y="295" width="640" height="14" fill="#689f38"/>
  <g transform="translate(135,125)">
    <polygon points="50,35 320,35 295,95 75,95" fill="#1565c0"/>
    <rect x="45" y="95" width="280" height="18" rx="4" fill="#37474f"/>
    <g stroke="#263238" stroke-width="6">
      <line x1="80" y1="113" x2="70" y2="160"/><line x1="130" y1="113" x2="120" y2="160"/>
      <line x1="180" y1="113" x2="170" y2="160"/><line x1="230" y1="113" x2="220" y2="160"/>
      <line x1="280" y1="113" x2="270" y2="160"/>
    </g>
    <circle cx="45" cy="145" r="28" fill="#263238"/><circle cx="45" cy="145" r="12" fill="#90caf9"/>
    <circle cx="325" cy="145" r="28" fill="#263238"/><circle cx="325" cy="145" r="12" fill="#90caf9"/>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#0d47a1">Multi-Crop Seed Drill</text>
</svg>""",
    "cultivator.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#f1f8e9"/><stop offset="100%" stop-color="#dcedc8"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="305" width="640" height="95" fill="#6d4c41"/>
  <g transform="translate(130,130)">
    <rect x="40" y="55" width="300" height="20" rx="5" fill="#c62828"/>
    <polygon points="165,55 190,10 215,55" fill="#b71c1c"/>
    <g stroke="#263238" stroke-width="10" stroke-linecap="round" fill="none">
      <path d="M70,75 Q60,120 90,155"/><path d="M125,75 Q115,120 145,155"/>
      <path d="M180,75 Q170,120 200,155"/><path d="M235,75 Q225,120 255,155"/>
      <path d="M290,75 Q280,120 310,155"/>
    </g>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#33691e">9-Tyne Spring Cultivator</text>
</svg>""",
    "sprayer.svg": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 400">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#e0f7fa"/><stop offset="100%" stop-color="#b2ebf2"/></linearGradient></defs>
  <rect width="640" height="400" fill="url(#bg)"/>
  <rect y="305" width="640" height="95" fill="#558b2f"/>
  <g transform="translate(120,120)">
    <rect x="130" y="25" width="140" height="95" rx="22" fill="#00838f"/>
    <rect x="15" y="95" width="370" height="12" rx="4" fill="#37474f"/>
    <g fill="#4dd0e1" opacity="0.8">
      <polygon points="45,112 30,165 60,165"/><polygon points="115,112 100,165 130,165"/>
      <polygon points="285,112 270,165 300,165"/><polygon points="355,112 340,165 370,165"/>
    </g>
    <circle cx="155" cy="145" r="28" fill="#263238"/><circle cx="245" cy="145" r="28" fill="#263238"/>
  </g>
  <text x="320" y="55" text-anchor="middle" font-family="Segoe UI, Arial" font-size="24" font-weight="700" fill="#006064">Boom Power Sprayer</text>
</svg>""",
}


def ensure_sample_images(upload_folder: str):
    os.makedirs(upload_folder, exist_ok=True)
    for filename, svg_content in SVG_TEMPLATES.items():
        path = os.path.join(upload_folder, filename)
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                f.write(svg_content)


def seed_database(upload_folder: str):
    ensure_sample_images(upload_folder)
    existing = query_one("SELECT COUNT(*) AS cnt FROM users")
    if existing and existing["cnt"] > 0:
        return

    # 1. Seed Categories (English + Tamil)
    categories = [
        ("Tractor", "டிராக்டர்", "bi-truck", "High-torque tractors for ploughing, hauling, and field prep.", "உழவு மற்றும் போக்குவரத்திற்கான சக்திவாய்ந்த டிராக்டர்கள்."),
        ("Harvester", "அறுவடை இயந்திரம்", "bi-scissors", "Combine harvesters for paddy, maize, and grain crops.", "நெல் மற்றும் தானிய அறுவடைக்கான இயந்திரங்கள்."),
        ("Rotavator", "ரோட்டவேட்டர்", "bi-gear-wide-connected", "Rotary tillers for rapid seedbed preparation.", "மண்ணை சமன் செய்து உழவு செய்ய உதவும் கருவி."),
        ("Seed Drill", "விதைப்பு இயந்திரம்", "bi-grid-3x3-gap", "Precision multi-crop seed & fertilizer drills.", "சீரான இடைவெளியில் விதை மற்றும் உரம் இடும் கருவி."),
        ("Cultivator", "கல்டிவேட்டர்", "bi-diagram-3", "Spring-loaded tilling cultivators for soil aeration.", "மண்ணை கிளறி களை எடுக்கும் கருவி."),
        ("Sprayer", "தெளிப்பான்", "bi-droplet-half", "Tractor-mounted boom sprayers for crop protection.", "பயிர் பாதுகாப்பு மருந்து தெளிக்கும் இயந்திரம்."),
    ]
    cat_ids = {}
    for name_en, name_ta, icon, desc_en, desc_ta in categories:
        cat_id = execute_db(
            "INSERT INTO categories (name_en, name_ta, icon, description_en, description_ta) VALUES (?, ?, ?, ?, ?)",
            (name_en, name_ta, icon, desc_en, desc_ta),
        )
        cat_ids[name_en] = cat_id

    # 2. Seed Users (4 roles)
    pwd = generate_password_hash("demo123")
    admin_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Arjun Admin", "admin@agrirent.in", "9876500001", pwd, "admin", "Chennai", "en"),
    )
    farmer_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Muthuvel Farmer", "farmer@agrirent.in", "9876500002", pwd, "farmer", "Thanjavur", "en"),
    )
    farmer2_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Selvi Kannan", "selvi@agrirent.in", "9876500003", pwd, "farmer", "Madurai", "ta"),
    )
    owner_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Karthik Agro Rentals", "owner@agrirent.in", "9876500004", pwd, "owner", "Thanjavur", "en"),
    )
    owner2_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Cauvery Farm Machinery", "cauvery@agrirent.in", "9876500005", pwd, "owner", "Coimbatore", "en"),
    )
    op_user_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Ramesh Operator", "operator@agrirent.in", "9876500006", pwd, "operator", "Thanjavur", "en"),
    )
    op2_user_id = execute_db(
        "INSERT INTO users (full_name, email, phone, password_hash, role, location, preferred_lang) VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("Senthil Kumar", "senthil@agrirent.in", "9876500007", pwd, "operator", "Coimbatore", "ta"),
    )

    # 3. Seed Operators
    op1_id = execute_db(
        "INSERT INTO operators (user_id, owner_id, license_number, experience_years, specialty, hourly_fee, is_available) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (op_user_id, owner_id, "TN-49-AGRI-8821", 7, "Tractor & Combine Harvester", 150.0, 1),
    )
    op2_id = execute_db(
        "INSERT INTO operators (user_id, owner_id, license_number, experience_years, specialty, hourly_fee, is_available) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (op2_user_id, owner2_id, "TN-37-AGRI-4510", 5, "Rotavator, Seed Drill & Sprayer", 130.0, 1),
    )

    # 4. Seed Equipment
    equip_rows = [
        (owner_id, cat_ids["Tractor"], "Mahindra Arjun Novo 605 DI", "Mahindra 605 DI-i (57 HP)", "4WD high-torque tractor suitable for heavy ploughing, rotavator operation, and trailer haulage.", "Thanjavur", 650.0, 4800.0, "uploads/equipment/tractor.svg", 1, 1, 1, "approved", "57 HP | 4WD | Dual Clutch | Power Steering"),
        (owner_id, cat_ids["Harvester"], "Kubota Combine Paddy Harvester", "Kubota DC-68G-HK", "High-efficiency track combine harvester ideal for wet and dry paddy fields with minimal grain loss.", "Thanjavur", 1800.0, 13500.0, "uploads/equipment/harvester.svg", 1, 1, 1, "approved", "68 HP | Rubber Crawler | 1.9m Cutter Bar"),
        (owner_id, cat_ids["Rotavator"], "Shaktiman Regular Light Rotavator", "Shaktiman 6 Feet (42 Blades)", "Heavy-duty 6-foot rotary tiller for fine soil pulverization and paddy puddling.", "Trichy", 350.0, 2400.0, "uploads/equipment/rotavator.svg", 1, 1, 1, "approved", "6 Feet | 42 L-Blades | 540 PTO RPM"),
        (owner2_id, cat_ids["Seed Drill"], "Fieldking Multi-Crop Seed Drill", "Fieldking 9-Row Zero Till", "Precision 9-row seed and fertilizer drill for maize, pulses, groundnut, and paddy.", "Coimbatore", 400.0, 2800.0, "uploads/equipment/seed_drill.svg", 1, 1, 1, "approved", "9 Rows | 180 cm Width | Fertilizer Hopper"),
        (owner2_id, cat_ids["Cultivator"], "Sonalika 9-Tyne Spring Cultivator", "Sonalika Heavy Rigid Frame", "Spring-loaded 9-tyne cultivator built for deep tillage and hard-soil aeration.", "Madurai", 280.0, 1900.0, "uploads/equipment/cultivator.svg", 0, 1, 1, "approved", "9 Tynes | Heavy Box Frame | Cat-II Hitch"),
        (owner2_id, cat_ids["Sprayer"], "Aspee Tractor Boom Sprayer 400L", "Aspee HTP 400L 12-Nozzle", "400-liter tractor-mounted boom sprayer for uniform pesticide and foliar nutrient spraying.", "Coimbatore", 320.0, 2100.0, "uploads/equipment/sprayer.svg", 1, 1, 0, "pending", "400L Tank | 12 Brass Nozzles | 25 ft Boom"),
    ]
    equip_ids = []
    for row in equip_rows:
        eid = execute_db(
            """INSERT INTO equipment
               (owner_id, category_id, name, brand_model, description, location, hourly_rate, daily_rate,
                image_path, operator_available, is_available, is_verified, verification_status, specs)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            row,
        )
        equip_ids.append(eid)

    # 5. Seed Bookings (Completed, Confirmed, Approved, Pending)
    b1 = execute_db(
        """INSERT INTO bookings
           (booking_code, farmer_id, equipment_id, rental_type, start_datetime, end_datetime,
            duration_units, needs_operator, equipment_amount, operator_fee, total_amount, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ("AGR-2026-1001", farmer_id, equip_ids[0], "hourly", "2026-12-10 08:00", "2026-12-10 13:00", 5, 1, 3250.0, 750.0, 4000.0, "completed", "Ploughing 4 acres of paddy land near Orathanadu."),
    )
    b2 = execute_db(
        """INSERT INTO bookings
           (booking_code, farmer_id, equipment_id, rental_type, start_datetime, end_datetime,
            duration_units, needs_operator, equipment_amount, operator_fee, total_amount, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ("AGR-2026-1002", farmer_id, equip_ids[1], "daily", "2026-12-19 07:00", "2026-12-20 07:00", 1, 1, 13500.0, 1200.0, 14700.0, "confirmed", "Paddy harvesting scheduled for 6 acres."),
    )
    b3 = execute_db(
        """INSERT INTO bookings
           (booking_code, farmer_id, equipment_id, rental_type, start_datetime, end_datetime,
            duration_units, needs_operator, equipment_amount, operator_fee, total_amount, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ("AGR-2026-1003", farmer2_id, equip_ids[3], "daily", "2026-12-21 08:00", "2026-12-22 08:00", 1, 0, 2800.0, 0.0, 2800.0, "approved", "Groundnut sowing preparation."),
    )
    b4 = execute_db(
        """INSERT INTO bookings
           (booking_code, farmer_id, equipment_id, rental_type, start_datetime, end_datetime,
            duration_units, needs_operator, equipment_amount, operator_fee, total_amount, status, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        ("AGR-2026-1004", farmer2_id, equip_ids[2], "hourly", "2026-12-23 09:00", "2026-12-23 13:00", 4, 1, 1400.0, 600.0, 2000.0, "pending", "Need rotavator with experienced operator."),
    )

    # 6. Seed Payments
    execute_db(
        "INSERT INTO payments (booking_id, farmer_id, transaction_ref, amount, payment_method, payment_status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (b1, farmer_id, "TXN-AGR-900101", 4000.0, "UPI", "paid", "2026-12-09 18:15"),
    )
    execute_db(
        "INSERT INTO payments (booking_id, farmer_id, transaction_ref, amount, payment_method, payment_status, paid_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (b2, farmer_id, "TXN-AGR-900102", 14700.0, "Card", "paid", "2026-12-16 11:30"),
    )

    # 7. Seed Assignments
    execute_db(
        "INSERT INTO assignments (booking_id, operator_id, assigned_by, status, work_notes) VALUES (?, ?, ?, ?, ?)",
        (b1, op1_id, owner_id, "completed", "Completed 4 acres deep tillage on schedule."),
    )
    execute_db(
        "INSERT INTO assignments (booking_id, operator_id, assigned_by, status, work_notes) VALUES (?, ?, ?, ?, ?)",
        (b2, op1_id, owner_id, "assigned", "Report at farmer's field by 06:45 AM."),
    )

    # 8. Seed Reviews
    execute_db(
        "INSERT INTO reviews (booking_id, equipment_id, farmer_id, rating, comment) VALUES (?, ?, ?, ?, ?)",
        (b1, equip_ids[0], farmer_id, 5, "Tractor arrived on time in excellent condition. Operator Ramesh finished the work cleanly."),
    )

    # 9. Seed Complaints
    execute_db(
        "INSERT INTO complaints (user_id, booking_id, subject, description, status, admin_response) VALUES (?, ?, ?, ?, ?, ?)",
        (farmer_id, b1, "Fuel top-up clarification", "Wanted confirmation whether diesel cost was included in hourly rate.", "resolved", "Confirmed with owner: diesel is included in standard hourly tractor rate."),
    )
    execute_db(
        "INSERT INTO complaints (user_id, booking_id, subject, description, status, admin_response) VALUES (?, ?, ?, ?, ?, ?)",
        (farmer2_id, b3, "Requesting operator option for Seed Drill", "Would like to add an operator to my approved Seed Drill booking.", "open", ""),
    )

    # 10. Seed Notifications
    execute_db(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (farmer_id, "Booking Confirmed", "Booking AGR-2026-1002 for Kubota Combine Paddy Harvester is confirmed.", "/farmer/dashboard"),
    )
    execute_db(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (owner_id, "New Booking Request", "You have an upcoming confirmed harvest booking AGR-2026-1002.", "/owner/dashboard"),
    )
    execute_db(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (op_user_id, "New Operator Assignment", "You are assigned to booking AGR-2026-1002 (Kubota Combine Paddy Harvester).", "/operator/dashboard"),
    )
    execute_db(
        "INSERT INTO notifications (user_id, title, message, link) VALUES (?, ?, ?, ?)",
        (admin_id, "Equipment Verification Pending", "Aspee Tractor Boom Sprayer 400L is awaiting admin verification.", "/admin/dashboard"),
    )
