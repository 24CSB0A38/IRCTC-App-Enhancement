from flask import Flask, render_template, request, jsonify, send_from_directory
import requests
import datetime
import json
import os
from pnr import getpnrdetails
from db import get_seat_map, get_vacancy, book_seats, upgrade_seat, get_booking_by_pnr

# Use project root as template folder so index.html is found
app = Flask(__name__, template_folder=os.path.dirname(os.path.abspath(__file__)))


# ─── Existing Train Live-Status Logic (unchanged) ──────────────────────────────

class Train:
    def __init__(self, train_no='12954', date=datetime.datetime.now().strftime("%d-%m-%Y")):
        self.train_no = train_no
        self.date = date

    def gettrainlivestatus(self):
        params = {
            'train_no': str(self.train_no),
            'lang': 'en',
            'date': str(self.date),
        }
        response = requests.get('https://whereismytrain.in/cache/live_status', params=params)
        return response.json()


def gettraindelayinfo(stations, train):
    for i in range(len(train.gettrainlivestatus()["days_schedule"])):
        if train.gettrainlivestatus()["days_schedule"][i]["station_code"] == train.gettrainlivestatus()["curStn"]:
            return f"{train.gettrainlivestatus()['days_schedule'][i-1]['delay_in_arrival']} minutes at station {stations[train.gettrainlivestatus()['days_schedule'][i-1]['station_code']]} {train.gettrainlivestatus()['days_schedule'][i-1]['station_code']}"
    return 'No delay info'


# ─── Existing Routes (unchanged) ───────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/pnr")
def pnr_page():
    return send_from_directory(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates'),
        'pnr_status.html'
    )


@app.route("/trainstatus")
def trainstatus_page():
    return send_from_directory(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates'),
        'train_status.html'
    )


# Serve all pages inside templates/ folder
@app.route("/templates/<path:filename>")
def templates(filename):
    return send_from_directory(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'templates'), filename)


@app.route("/getstatus", methods=["POST"])
def get_status():
    train_no = request.form.get("train_no")
    date = request.form.get("date")
    if not date:
        date = datetime.datetime.now().strftime("%d-%m-%Y")

    train = Train(train_no, date)
    with open('stations.json', 'r') as f:
        stations = json.load(f)

    action = request.form.get("action")

    if action == "1":
        status = train.gettrainlivestatus()
        return jsonify({
            "train_name": status["train_name"],
            "train_type": status["train_type"],
            "source_station": f'{stations[status["source_station"]]} {status["source_station"]}',
            "current_station": f'{stations[status["curStn"]]} {status["curStn"]}',
            "next_station": f'{status["pitstop_next_to_curstn"]["station_code"]} {stations[status["pitstop_next_to_curstn"]["station_code"]]}',
            "destination_station": f'{stations[status["destination_station"]]} {status["destination_station"]}'
        })

    elif action == "2":
        station_code = request.form.get("station_code")
        days_schedule = train.gettrainlivestatus()["days_schedule"]
        platform = next((item["platform"] for item in days_schedule if item["station_code"] == station_code), "N/A")
        return jsonify({"platform": platform})

    elif action == "3":
        delay_info = gettraindelayinfo(stations, train)
        return jsonify({"delay_info": delay_info})

    elif action == "4":
        pnr = request.form.get("pnr")
        pnr_details = getpnrdetails(pnr)
        return jsonify({"pnr_details": pnr_details})

    elif action == "5":
        return jsonify(train.gettrainlivestatus())


# ─── New Booking API Routes ────────────────────────────────────────────────────

@app.route("/api/seats", methods=["GET"])
def api_seats():
    """
    GET /api/seats?train_id=1&coach_type=Sleeper&coach_name=S1

    Returns seat map with booked status and seat types.
    Used by Sleeper Coach.html and AC Coach.html to render the seat grid.
    """
    train_id   = request.args.get("train_id", type=int)
    coach_type = request.args.get("coach_type", "")
    coach_name = request.args.get("coach_name", "")

    if not train_id or not coach_type or not coach_name:
        return jsonify({"error": "Missing parameters: train_id, coach_type, coach_name"}), 400

    result = get_seat_map(train_id, coach_type, coach_name)
    if result is None:
        return jsonify({"error": "Coach not found"}), 404

    return jsonify(result)


@app.route("/api/vacancy", methods=["GET"])
def api_vacancy():
    """
    GET /api/vacancy?train_id=1

    Returns real-time available seat counts for Sleeper and AC coaches.
    Used by IRCTC 5.html to display vacancy instead of localStorage values.
    """
    train_id = request.args.get("train_id", type=int)
    if not train_id:
        return jsonify({"error": "Missing parameter: train_id"}), 400

    vacancy = get_vacancy(train_id)
    return jsonify(vacancy)


@app.route("/api/book", methods=["POST"])
def api_book():
    """
    POST /api/book
    Body (JSON): {
        "user_email": "test@example.com",
        "train_id": 1,
        "coach_id": 5,
        "seat_ids": [10, 11, 12]
    }

    Books the selected seats using a MySQL transaction with SELECT FOR UPDATE.
    Prevents double-booking: if another user books the same seat simultaneously,
    this request will detect the conflict after acquiring the lock and return an error.

    Returns:
        {"success": true,  "pnr": "1234567890", "seat_numbers": [10, 11, 12]}
        {"success": false, "message": "..."}
    """
    data       = request.get_json()
    user_email = data.get("user_email", "guest@irctc.com")
    train_id   = data.get("train_id")
    coach_id   = data.get("coach_id")
    seat_ids   = data.get("seat_ids", [])

    if not train_id or not coach_id or not seat_ids:
        return jsonify({"success": False, "message": "Missing required fields."}), 400

    result = book_seats(user_email, train_id, coach_id, seat_ids)
    status_code = 200 if result["success"] else 409
    return jsonify(result), status_code


@app.route("/api/upgrade", methods=["POST"])
def api_upgrade():
    """
    POST /api/upgrade
    Body (JSON): {
        "pnr": "1234567890",
        "new_coach_id": 10,
        "new_seat_ids": [5]
    }

    Upgrades a Sleeper booking to AC in a single transaction:
      - Releases old Sleeper seat(s)
      - Allocates new AC seat(s)
      - Updates booking status to 'Upgraded'
      - Preserves the same PNR

    Returns:
        {"success": true,  "pnr": "1234567890", "seat_numbers": [5]}
        {"success": false, "message": "..."}
    """
    data         = request.get_json()
    pnr          = data.get("pnr", "")
    new_coach_id = data.get("new_coach_id")
    new_seat_ids = data.get("new_seat_ids", [])

    if not pnr or not new_coach_id or not new_seat_ids:
        return jsonify({"success": False, "message": "Missing required fields."}), 400

    result = upgrade_seat(pnr, new_coach_id, new_seat_ids)
    status_code = 200 if result["success"] else 409
    return jsonify(result), status_code


@app.route("/api/booking_status", methods=["GET"])
def api_booking_status():
    """
    GET /api/booking_status?pnr=1234567890

    Returns full booking details for a given PNR.
    Used by IRCTC 2.html to validate PNR before navigating to upgrade page.

    Returns:
        Full booking dict with train name, coach name, seat numbers, status
        404 if PNR not found
    """
    pnr = request.args.get("pnr", "")
    if not pnr:
        return jsonify({"error": "Missing parameter: pnr"}), 400

    booking = get_booking_by_pnr(pnr)
    if not booking:
        return jsonify({"error": "PNR not found"}), 404

    # Convert datetime to string for JSON serialization
    if booking.get("created_at"):
        booking["created_at"] = str(booking["created_at"])

    return jsonify(booking)


if __name__ == "__main__":
    app.run(debug=True)
