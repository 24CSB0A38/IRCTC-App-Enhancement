# IRCTC Application Enhancement

An enhanced IRCTC booking system that adds dynamic seat selection, seat preference filtering, MySQL-backed bookings, simultaneous booking protection, and seat upgrade functionality on top of the existing IRCTC web interface.

---

## Technologies Used

| Layer     | Technology                          |
|-----------|-------------------------------------|
| Frontend  | HTML, CSS, JavaScript (Vanilla)     |
| Backend   | Python 3, Flask                     |
| Database  | MySQL                               |
| Library   | mysql-connector-python, requests    |

---

## Features Implemented

### 1. Dynamic Seat Selection
- Users select a train → choose a class (Sleeper or AC) → select a coach (S1–S9 or A1–A5).
- The seat grid is loaded **live from MySQL** — no hardcoded seat data.
- Available seats are shown in grey, occupied seats in red, and selected seats in green.
- Users can select any available seat by clicking it; clicking again deselects it.

### 2. Seat Preference Selection
- A **Seat Preference** dropdown above the seat grid lets users filter seats by berth type:
  - **Sleeper**: Lower Berth (LB), Middle Berth (MB), Upper Berth (UB), Side Lower (SLB), Side Upper (SUB)
  - **AC**: Lower Berth (LB), Upper Berth (UB), Side Lower (SLB), Side Upper (SUB)
- Each seat displays its berth type label (LB / MB / UB / SLB / SUB).
- Seats that do not match the selected preference are dimmed and non-selectable.
- If no seats of the selected preference are available, an appropriate message is shown.

### 3. MySQL-Backed Booking System
Five database tables store all booking data:

| Table     | Purpose                                      |
|-----------|----------------------------------------------|
| users     | Passenger accounts                           |
| trains    | Train list with timings                      |
| coaches   | Coaches per train (Sleeper S1–S9, AC A1–A5) |
| seats     | Individual seats with type and booked status |
| bookings  | Booking records with PNR and seat numbers    |

- **`schema.sql`** creates all tables and seeds data for 8 trains.
- Seat availability is computed directly from the `seats` table — no caching.

### 4. Simultaneous Booking Protection (Double-Booking Prevention)
- The booking API (`/api/book`) uses a **MySQL transaction** with `SELECT ... FOR UPDATE` to lock the selected seat rows before committing.
- If two users attempt to book the same seat at the same time, the second request will find the seat already marked as booked after acquiring the lock and will receive a clear error message: *"Seat(s) X were just booked by another user. Please select different seats."*
- `ROLLBACK` is called on any error to ensure no partial or orphaned booking is left in the database.

### 5. Booking Confirmation with Generated PNR
- After a successful booking, a unique **10-digit numeric PNR** is generated and stored in the `bookings` table.
- A confirmation modal displays:
  - The generated PNR
  - Train name and number
  - Coach name
  - Booked seat numbers

### 6. Real-Time Vacancy Display
- The train details page (`IRCTC 5.html`) fetches **live vacancy counts** from MySQL via `/api/vacancy`.
- Sleeper and AC counts update automatically after each booking or upgrade — they are never cached in `localStorage`.

### 7. Seat Upgrade (Sleeper → AC)
- From the options page, users enter their existing PNR.
- The system validates the PNR against the database (checks that the booking exists, is in `Booked` status, and is a Sleeper booking).
- Users then select available AC seats.
- The upgrade is performed in a **single MySQL transaction**:
  1. Old Sleeper seat(s) are released (`is_booked = 0`).
  2. New AC seat(s) are marked as booked (`is_booked = 1`).
  3. The booking record is updated: same PNR, new coach, new seat numbers, status = `Upgraded`.
- If the selected AC seats are no longer available (grabbed by another user), the upgrade is rejected and the existing Sleeper booking is preserved.
- If no AC seats are available at all, a message is displayed without changing anything.

---

## Database Setup

### Prerequisites
- MySQL 8.x installed and running
- Python 3.8+

### Step 1 — Create database and tables
```bash
mysql -u root -p < schema.sql
```

### Step 2 — Configure credentials
Edit `db.py` and update `DB_CONFIG`:
```python
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "your_password",   # change this
    "database": "irctc_db",
}
```

### Step 3 — Install Python dependencies
```bash
pip install -r requirements.txt
```

### Step 4 — Run the Flask server
```bash
python app.py
```

The server starts at `http://127.0.0.1:5000/`.

### Step 5 — Open the app
Open `index.html` in your browser (or navigate to `http://127.0.0.1:5000/`), log in, and start booking.

---

## Project Structure

```
Irctc-App-Enhancement/
├── index.html                  # Main landing page
├── app.py                      # Flask server + booking API routes
├── db.py                       # MySQL helpers (transactions, queries)
├── schema.sql                  # Database schema + seed data
├── requirements.txt            # Python dependencies
├── pnr.py                      # Existing PNR status helper
├── main.py                     # Existing CLI train-status tool
├── stations.json               # Station codes reference
└── templates/
    ├── login.html              # Login / sign-up page
    ├── IRCTC 2.html            # Book or upgrade options (PNR entry + DB validation)
    ├── IRCTC 3.html            # Train list
    ├── IRCTC 4.html            # Tier selection (for upgrade flow)
    ├── IRCTC 5.html            # Train details + live vacancy from DB
    ├── Sleeper Coach.html      # Sleeper seat grid + preference filter + booking
    ├── AC Coach.html           # AC seat grid + preference filter + booking
    └── AC Coach copy.html      # AC seat grid for upgrade flow
```

---

## API Endpoints

| Method | Endpoint               | Description                                          |
|--------|------------------------|------------------------------------------------------|
| GET    | `/api/seats`           | Seat map for a coach (coach_type, coach_name, train_id) |
| GET    | `/api/vacancy`         | Live Sleeper + AC vacancy counts for a train         |
| POST   | `/api/book`            | Book seats (transaction + SELECT FOR UPDATE)         |
| POST   | `/api/upgrade`         | Upgrade Sleeper → AC (single transaction)            |
| GET    | `/api/booking_status`  | Booking details by PNR                               |
| POST   | `/getstatus`           | Live train running status (existing feature)         |

---

## Booking Capacity

- A single booking supports **up to 12 passengers**.
- Attempting to select more than 12 seats shows an error and prevents submission.

---

## Resume Alignment

| Resume Statement | Implementation |
|---|---|
| Enhanced IRCTC booking with dynamic seat selection | `Sleeper Coach.html`, `AC Coach.html` — real seat map from MySQL |
| Intuitive seat selection interface | Colour-coded grid with berth labels and compartment grouping |
| Choose seats based on personal preferences | Seat preference dropdown filter (LB/MB/UB/SLB/SUB) |
| Scaled for simultaneous seat selections | `SELECT ... FOR UPDATE` + `START TRANSACTION` / `COMMIT` / `ROLLBACK` in `db.py` |
| Dynamic seat upgrades, lower to upper class | Single-transaction upgrade in `/api/upgrade` — releases old, allocates new, same PNR |
| Technologies: HTML, CSS, JavaScript, MySQL | Full stack — Flask as thin server, MySQL as data layer |
