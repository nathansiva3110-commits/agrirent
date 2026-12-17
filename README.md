# AgriRent — Agricultural Equipment Rental Management System

AgriRent is a responsive, bilingual (**English & Tamil**) web application built with **Python Flask**, **Bootstrap 5**, and **MySQL / SQLite** that connects **Farmers**, **Equipment Owners**, **Equipment Operators**, and **Administrators**.

## Features
- **4 Role-Based Dashboards**: Farmer, Equipment Owner, Equipment Operator, and Administrator.
- **Equipment Search & Filtering**: Filter by keyword, category, district/location, hourly/daily rental type, max price, and real-time availability.
- **Hourly & Daily Rental Calculator**: Live server- and client-side calculation with optional certified operator fee.
- **End-to-End Booking Lifecycle**: Farmer request → Owner approve/reject → Simulated Payment (UPI/Card/NetBanking/Cash) → Operator assignment → Work progress & completion → Farmer review.
- **Admin Governance**: Verify equipment listings, manage users, process refunds, resolve complaints, and export CSV/printable reports.
- **Bilingual UI**: Switch seamlessly between **English (`EN`)** and **Tamil (`தமிழ்`)**.

## Quick Start (SQLite — Zero Setup)
```powershell
cd C:\Users\Best\.gemini\antigravity\scratch\agrirent
.\.venv\Scripts\python.exe app.py
```
Open `http://127.0.0.1:5000` in your browser.

## MySQL Setup (`agrirent_db`)
1. Import `schema_mysql.sql` into MySQL:
   ```sql
   SOURCE schema_mysql.sql;
   ```
2. Set environment variables before running `app.py`:
   ```powershell
   $env:DB_BACKEND="mysql"
   $env:MYSQL_HOST="127.0.0.1"
   $env:MYSQL_USER="root"
   $env:MYSQL_PASSWORD="your_password"
   $env:MYSQL_DATABASE="agrirent_db"
   .\.venv\Scripts\python.exe app.py
   ```

## Demo Accounts (Password: `demo123`)
| Role | Email |
|---|---|
| Farmer | `farmer@agrirent.in` |
| Equipment Owner | `owner@agrirent.in` |
| Equipment Operator | `operator@agrirent.in` |
| Administrator | `admin@agrirent.in` |

## Running Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
