# IRCTC Application Enhancement

An enhanced, high-performance IRCTC booking system that adds dynamic seat selection, seat preference filtering, MySQL-backed bookings, simultaneous booking protection, and seat upgrade functionality on top of a modern, clean light-themed web interface.

---

## 🎨 Premium Light-Theme Interface

The entire application has been redesigned using a clean, modern Light-Theme UI built with:
- **Typography**: Inter (Google Fonts) for clear readability.
- **Accent Colors**: Clean brand blues (`#0056B3`, `#004085`) and success greens (`#28A745`).
- **Layouts**: Dashboard cards, responsive grids, and structured components.
- **Visual hierarchy**: Highlighted badges, subtle shadows, and color-coded seat arrangements (available in grey, occupied in red, selected in green).

---

## 🔑 Demo Credentials & Mock Data

For quick testing and interactive project presentations, the following values are hardcoded and seeded into the system:

### 1. User Authentication
* **Default Email**: `demo@irctc.com`
* **Default Password**: `demo123`
* *Note: A convenient **Autofill** button has been added to the login card so you can log in instantly with a single click.*

### 2. Pre-seeded Demo Booking (PNR)
* **Demo PNR**: `1234567890`
* **Details**: Booked on train *12727 (Godavari Express)*, Sleeper Coach *S1*, Seats *1, 2*.
* *Use case*: Put this PNR into the **PNR Status** check to view ticket details, or use it on the **Upgrade Ticket** screen to upgrade seats from Sleeper to AC instantly.

---

## 💻 Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | HTML5, CSS3 (Vanilla), JavaScript (ES6+) |
| **Backend** | Python 3, Flask |
| **Database** | MySQL 8.x |
| **Libraries** | mysql-connector-python, requests |

---

## 🚀 How to Run the Project on Mac

Follow these simple steps to set up and start the application.

### Step 1 — Install Dependencies (Homebrew & MySQL)
Open your macOS Terminal and run:
```bash
# 1. Install Homebrew (skip if already installed)
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# 2. Add Homebrew to your path
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv)"

# 3. Install MySQL
brew install mysql

# 4. Start MySQL background service
brew services start mysql
```

### Step 2 — Seed the Database
Make sure MySQL is running, navigate to your project directory, and import the schema:
```bash
cd ~/Downloads/Irctc-App-Enhancement-main
/opt/homebrew/bin/mysql -u root < schema.sql
```

### Step 3 — Install Python Packages
```bash
pip3 install flask mysql-connector-python requests
```

### Step 4 — Run the App (One-Click Launcher)
Run the launcher script to start MySQL, start the Flask server, and automatically open your default browser:
```bash
bash run.sh
```
*Keep this Terminal window open while using the application!*

---

## 🎬 How to Deliver a Great Demo

Here is the recommended workflow to demonstrate all features:

1. **Start the Launcher**: Run `bash run.sh` in the Terminal. It opens `http://127.0.0.1:5000` in Safari/Chrome.
2. **Demonstrate Login**: Click *Log in / Sign Up*, click **Autofill** to insert `demo@irctc.com` / `demo123`, and hit Continue. The button in the header now displays your email.
3. **Check PNR Status**: Click *PNR Status* on the main page, type `1234567890`, and click Check Status. You will see passenger details loaded live from MySQL.
4. **Demonstrate Seat Upgrades**:
   - Go to *Search Trains* (From: Hyderabad, To: Visakhapatnam, Travel Date, Class: Sleeper) and click Search.
   - Click **Upgrade Ticket**, enter `1234567890`, and click Upgrade.
   - You'll be redirected to the AC Coach map. Choose available seats and click **Confirm Upgrade**. The system releases Sleeper seats 1 & 2, books the new AC seats, and updates the status to `Upgraded` under the same PNR.
5. **Demonstrate New Booking Flow**:
   - Click *Book New Ticket*, select **Duronto Express**, view the live vacancy counts, and select Sleeper.
   - Select seats in the interactive grid and click **Book Selected**. A modal showing your newly generated 10-digit PNR pops up.
6. **Demonstrate Live Tracking**: Click *Running Train Status* on the home page, enter a train number (e.g. `12727`), and check live tracking position and delays.

---

## 📁 Project Directory Structure

```
Irctc-App-Enhancement/
├── index.html                   # Main entry / Search page
├── app.py                       # Flask server & backend API routes
├── db.py                        # MySQL connection pooling & transaction helpers
├── schema.sql                   # Database setup & sample train inserts
├── requirements.txt             # Python packages
├── run.sh                       # One-click shell launcher
├── pnr.py                       # PNR helper modules
├── stations.json                # Train station mappings
└── templates/
    ├── login.html               # Tabbed Login / Sign-up form (with demo autofill)
    ├── booking_dashboard.html   # Booking & upgrade router
    ├── train_list.html          # Train list view
    ├── class_selection.html     # Real-time vacancy indicator (Sleeper/AC)
    ├── chart_vacancy.html       # Tier availability chart
    ├── sleeper_coach.html       # Sleeper coach seat selection grid
    ├── ac_coach.html            # AC coach seat selection grid
    ├── upgrade_ac_coach.html    # Upgrade seat assignment grid
    ├── pnr_status.html          # PNR status inquiry form
    └── train_status.html        # Live train positioning tracking
```
