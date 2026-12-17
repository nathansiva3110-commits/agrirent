# AgriRent – Agricultural Equipment Rental Management System (MCA Project Report)

## 1. Abstract
AgriRent is a web-based Agricultural Equipment Rental Management System designed to bridge the gap between small/marginal farmers and agricultural machinery owners. Buying modern machinery such as combine harvesters, high-HP tractors, rotavators, and boom sprayers requires heavy capital investment. AgriRent enables farmers to browse verified equipment by category, district, and price, reserve machinery on an hourly or daily basis with optional certified operators, complete digital payments, and review completed services—available in both **English and Tamil**.

## 2. Introduction & Problem Statement
- **Existing System**: Farmers rely on informal local contacts, face inconsistent pricing, lack clarity on machine availability, and often experience delays during peak sowing or harvesting seasons.
- **Proposed System**: A centralized digital marketplace with role-based workflows for Farmers, Equipment Owners, Equipment Operators, and Administrators, featuring automated price calculation, booking approval pipelines, operator dispatch, payment records, and bilingual accessibility.

## 3. Objectives
1. Provide transparent hourly and daily machinery rental discovery and booking.
2. Enable equipment owners to list machines, set rates, manage availability, and assign operators.
3. Empower equipment operators to accept assignments and update field job status.
4. Give administrators full oversight over user accounts, listing verification, payment refunds, complaints, and reporting.
5. Support English and Tamil interfaces for rural usability.

## 4. System Requirements
- **Frontend**: HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Bootstrap Icons
- **Backend**: Python 3.x, Flask 3.x, Werkzeug
- **Database**: MySQL (`agrirent_db` via PyMySQL) with built-in SQLite support for local evaluation
- **Tools**: Visual Studio Code, Git & GitHub, pytest

## 5. System Architecture
```mermaid
flowchart LR
    U["Farmers / Owners / Operators / Admin (Browser - Bootstrap 5, EN/TA)"] --> F["Flask Web Server & Blueprints"]
    F --> R["RBAC & Session Auth"]
    F --> P["Rental Quote & Booking Engine"]
    F --> D["Dual DB Abstraction Layer"]
    D --> M[("MySQL (agrirent_db) / SQLite")]
```

## 6. Entity Relationship Diagram (10 Tables)
```mermaid
erDiagram
    USERS ||--o{ EQUIPMENT : owns
    CATEGORIES ||--o{ EQUIPMENT : classifies
    USERS ||--o| OPERATORS : registers_as
    USERS ||--o{ BOOKINGS : books
    EQUIPMENT ||--o{ BOOKINGS : reserved_in
    BOOKINGS ||--o| ASSIGNMENTS : dispatches
    OPERATORS ||--o{ ASSIGNMENTS : executes
    BOOKINGS ||--o{ PAYMENTS : settles
    BOOKINGS ||--o| REVIEWS : receives
    USERS ||--o{ COMPLAINTS : files
    USERS ||--o{ NOTIFICATIONS : receives
```

## 7. Data Flow Diagram (Level 1)
```mermaid
flowchart TD
    F["Farmer"] -->|"Search & Filter"| EQ["Equipment Catalog"]
    F -->|"Submit Hourly/Daily Request"| BK["Booking Management"]
    BK -->|"Notify Owner"| OW["Equipment Owner"]
    OW -->|"Approve / Reject & Assign Operator"| BK
    BK -->|"Simulated Payment"| PM["Payment Ledger"]
    BK -->|"Dispatch Task"| OP["Equipment Operator"]
    OP -->|"Update Work Status"| BK
    AD["Administrator"] -->|"Verify Equipment, Refunds, Complaints, Reports"| SYS["AgriRent Platform"]
```

## 8. Use Case Overview
```mermaid
flowchart LR
    Farmer --> UC1["Search & Book Equipment"]
    Farmer --> UC2["Pay & Review Completed Rental"]
    Owner --> UC3["Manage Equipment & Approve Bookings"]
    Owner --> UC4["Assign Operators"]
    Operator --> UC5["Accept & Complete Field Assignments"]
    Admin --> UC6["Verify Machinery, Manage Users & Reports"]
```

## 9. Database Design Summary (`agrirent_db`)
1. `users` — Credentials, role (`farmer`, `owner`, `operator`, `admin`), district, preferred language, active status.
2. `categories` — Bilingual (`name_en`, `name_ta`) machinery categories.
3. `equipment` — Owner listings, hourly/daily rates, specs, image path, verification status.
4. `operators` — License number, experience, specialty, availability.
5. `bookings` — Hourly/daily duration, auto-calculated equipment + operator fees, lifecycle status.
6. `assignments` — Links confirmed/approved bookings to operators and tracks job status.
7. `payments` — Simulated transactions (`UPI`, `Card`, `NetBanking`, `Cash`) and refund tracking.
8. `reviews` — Verified post-completion farmer ratings (1–5) and comments.
9. `complaints` — User support tickets with admin resolution notes.
10. `notifications` — Role-specific alerts for approvals, payments, assignments, and verification.

## 10. Module Descriptions
- **Authentication & i18n (`routes/auth.py`, `translations.py`)**: Password hashing, role-based redirects, language toggle (`en`/`ta`), notification read tracking.
- **Discovery & Booking (`routes/main.py`)**: Multi-criteria search, real-time hourly/daily quote calculator, booking submission.
- **Farmer Module (`routes/farmer.py`)**: Booking tracker, simulated checkout & printable receipt, cancellation, post-rental reviews, complaints.
- **Owner Module (`routes/owner.py`)**: Equipment CRUD with image upload, availability toggle, booking approval/rejection, operator dispatch.
- **Operator Module (`routes/operator.py`)**: Availability toggle, accept/decline assignments, progress updates (`in_progress`, `completed`).
- **Admin Module (`routes/admin.py`)**: KPI dashboard, listing verification, user toggle, payment refunds, complaint resolution, CSV & printable reports.

## 11. Conclusion & Future Enhancements
AgriRent successfully delivers a unified digital rental workflow for agricultural machinery. Future enhancements include live Razorpay/UPI gateway integration, GPS equipment tracking, automated SMS alerts, and seasonal demand forecasting.
