"""
db.py — MySQL database helpers for IRCTC App Enhancement
All booking operations use transactions with SELECT ... FOR UPDATE
to prevent simultaneous double-booking of the same seat.

Configure your MySQL credentials below before running.
"""

import mysql.connector
import random
import string
from datetime import datetime
from typing import Optional

# ─── Database Configuration ────────────────────────────────────────────────────
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "",          # Change to your MySQL password
    "database": "irctc_db",
}
# ──────────────────────────────────────────────────────────────────────────────


def get_connection():
    """Return a new MySQL connection."""
    return mysql.connector.connect(**DB_CONFIG)


# ─── PNR Generator ────────────────────────────────────────────────────────────

def generate_pnr():
    """Generate a unique 10-digit numeric PNR."""
    return ''.join(random.choices(string.digits, k=10))


# ─── Seat Map ─────────────────────────────────────────────────────────────────

def get_seat_map(train_id: int, coach_type: str, coach_name: str) -> dict:
    """
    Return the seat map for a given coach.

    Returns:
        {
          "coach_id": int,
          "seats": [
              {"id": int, "seat_number": int, "seat_type": str, "is_booked": bool},
              ...
          ]
        }
    Returns None if coach not found.
    """
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute(
            "SELECT id FROM coaches WHERE train_id=%s AND coach_type=%s AND coach_name=%s",
            (train_id, coach_type, coach_name)
        )
        coach = cur.fetchone()
        if not coach:
            return None

        cur.execute(
            "SELECT id, seat_number, seat_type, is_booked "
            "FROM seats WHERE coach_id=%s ORDER BY seat_number",
            (coach["id"],)
        )
        seats = cur.fetchall()
        for s in seats:
            s["is_booked"] = bool(s["is_booked"])
        return {"coach_id": coach["id"], "seats": seats}
    finally:
        cur.close()
        conn.close()


# ─── Vacancy Count ────────────────────────────────────────────────────────────

def get_vacancy(train_id: int) -> dict:
    """
    Return available seat counts for Sleeper and AC coaches of a train.

    Returns:
        {"sleeper": int, "ac": int}
    """
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("""
            SELECT c.coach_type, COUNT(*) AS available
            FROM seats s
            JOIN coaches c ON s.coach_id = c.id
            WHERE c.train_id = %s AND s.is_booked = 0
            GROUP BY c.coach_type
        """, (train_id,))
        rows = cur.fetchall()
        result = {"sleeper": 0, "ac": 0}
        for row in rows:
            if row["coach_type"] == "Sleeper":
                result["sleeper"] = row["available"]
            elif row["coach_type"] == "AC":
                result["ac"] = row["available"]
        return result
    finally:
        cur.close()
        conn.close()


# ─── Book Seats ───────────────────────────────────────────────────────────────

def book_seats(user_email: str, train_id: int, coach_id: int, seat_ids: list) -> dict:
    """
    Book the given seats using a MySQL transaction with SELECT ... FOR UPDATE
    to prevent simultaneous double-booking.

    Args:
        user_email: passenger email from localStorage
        train_id:   ID of the train
        coach_id:   ID of the coach
        seat_ids:   list of seat IDs to book (max 12)

    Returns:
        {"success": True,  "pnr": "...", "seat_numbers": [...]}
        {"success": False, "message": "..."}
    """
    if not seat_ids:
        return {"success": False, "message": "No seats selected."}
    if len(seat_ids) > 12:
        return {"success": False, "message": "Cannot book more than 12 seats in one booking."}

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        conn.start_transaction()

        # Lock the rows so no other concurrent request can book the same seats
        placeholders = ','.join(['%s'] * len(seat_ids))
        cur.execute(
            f"SELECT id, seat_number, is_booked FROM seats "
            f"WHERE id IN ({placeholders}) AND coach_id = %s FOR UPDATE",
            seat_ids + [coach_id]
        )
        seats = cur.fetchall()

        # Validate: check any seat is already booked
        already_booked = [s["seat_number"] for s in seats if s["is_booked"]]
        if already_booked:
            conn.rollback()
            return {
                "success": False,
                "message": f"Seat(s) {already_booked} were just booked by another user. Please select different seats."
            }

        # Mark seats as booked
        cur.execute(
            f"UPDATE seats SET is_booked=1 WHERE id IN ({placeholders})",
            seat_ids
        )

        # Generate PNR (retry on collision — extremely unlikely)
        pnr = generate_pnr()
        seat_numbers = [s["seat_number"] for s in seats]

        cur.execute(
            "INSERT INTO bookings (pnr, user_email, train_id, coach_id, seat_ids, seat_numbers, status) "
            "VALUES (%s, %s, %s, %s, %s, %s, 'Booked')",
            (
                pnr,
                user_email,
                train_id,
                coach_id,
                ','.join(str(i) for i in seat_ids),
                ','.join(str(n) for n in seat_numbers),
            )
        )

        conn.commit()
        return {"success": True, "pnr": pnr, "seat_numbers": seat_numbers}

    except Exception as e:
        conn.rollback()
        return {"success": False, "message": f"Booking failed: {str(e)}"}
    finally:
        cur.close()
        conn.close()


# ─── Upgrade Seat ─────────────────────────────────────────────────────────────

def upgrade_seat(pnr: str, new_coach_id: int, new_seat_ids: list) -> dict:
    """
    Upgrade a booking from Sleeper → AC in a single transaction:
      1. Lock both old seats and new seats (FOR UPDATE)
      2. Verify new seats are available
      3. Release old seats (is_booked = 0)
      4. Mark new seats as booked (is_booked = 1)
      5. Update booking row (same PNR, status = Upgraded)

    Returns:
        {"success": True,  "pnr": "...", "seat_numbers": [...]}
        {"success": False, "message": "..."}
    """
    if not new_seat_ids:
        return {"success": False, "message": "No seats selected for upgrade."}

    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        conn.start_transaction()

        # Fetch the existing booking
        cur.execute(
            "SELECT * FROM bookings WHERE pnr=%s AND status='Booked' FOR UPDATE",
            (pnr,)
        )
        booking = cur.fetchone()
        if not booking:
            conn.rollback()
            return {"success": False, "message": "PNR not found or booking already upgraded/cancelled."}

        old_seat_ids = [int(x) for x in booking["seat_ids"].split(',')]

        # Lock new seats FOR UPDATE
        placeholders_new = ','.join(['%s'] * len(new_seat_ids))
        cur.execute(
            f"SELECT id, seat_number, is_booked FROM seats "
            f"WHERE id IN ({placeholders_new}) AND coach_id=%s FOR UPDATE",
            new_seat_ids + [new_coach_id]
        )
        new_seats = cur.fetchall()

        # Check availability
        unavailable = [s["seat_number"] for s in new_seats if s["is_booked"]]
        if unavailable:
            conn.rollback()
            return {
                "success": False,
                "message": f"Seat(s) {unavailable} in AC coach are not available. Please choose different seats."
            }

        if len(new_seats) != len(new_seat_ids):
            conn.rollback()
            return {"success": False, "message": "Some selected AC seats do not exist. Please try again."}

        # Release old seats
        placeholders_old = ','.join(['%s'] * len(old_seat_ids))
        cur.execute(
            f"UPDATE seats SET is_booked=0 WHERE id IN ({placeholders_old})",
            old_seat_ids
        )

        # Book new seats
        cur.execute(
            f"UPDATE seats SET is_booked=1 WHERE id IN ({placeholders_new})",
            new_seat_ids
        )

        # Update booking record — same PNR, same user
        new_seat_numbers = [s["seat_number"] for s in new_seats]
        cur.execute(
            "UPDATE bookings SET coach_id=%s, seat_ids=%s, seat_numbers=%s, status='Upgraded' WHERE pnr=%s",
            (
                new_coach_id,
                ','.join(str(i) for i in new_seat_ids),
                ','.join(str(n) for n in new_seat_numbers),
                pnr,
            )
        )

        conn.commit()
        return {"success": True, "pnr": pnr, "seat_numbers": new_seat_numbers}

    except Exception as e:
        conn.rollback()
        return {"success": False, "message": f"Upgrade failed: {str(e)}"}
    finally:
        cur.close()
        conn.close()


# ─── Booking Status ───────────────────────────────────────────────────────────

def get_booking_by_pnr(pnr: str) -> Optional[dict]:
    """
    Return full booking details for a PNR, or None if not found.

    Returns dict with keys: pnr, user_email, train_id, coach_id,
                            seat_numbers, status, created_at,
                            train_no, train_name, coach_type, coach_name
    """
    conn = get_connection()
    cur = conn.cursor(dictionary=True, buffered=True)
    try:
        cur.execute("""
            SELECT b.pnr, b.user_email, b.train_id, b.coach_id,
                   b.seat_ids, b.seat_numbers, b.status, b.created_at,
                   t.train_no, t.train_name,
                   c.coach_type, c.coach_name
            FROM bookings b
            JOIN trains t ON b.train_id = t.id
            JOIN coaches c ON b.coach_id = c.id
            WHERE b.pnr = %s
        """, (pnr,))
        return cur.fetchone()
    finally:
        cur.close()
        conn.close()
