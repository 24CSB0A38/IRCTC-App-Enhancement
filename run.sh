#!/bin/bash
# ─────────────────────────────────────────────────────
#  IRCTC Project Launcher
#  Double-click this file to start everything!
# ─────────────────────────────────────────────────────

cd "$(dirname "$0")"

# Start MySQL if not running
echo "Starting MySQL..."
brew services start mysql 2>/dev/null

# Wait a moment
sleep 2

# Open browser FIRST (Flask will be ready by the time user looks at it)
echo "Opening browser..."
open http://127.0.0.1:5000

# Start Flask in this Terminal window
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║   🚂  IRCTC Flask Server is Starting...  ║"
echo "║   Open: http://127.0.0.1:5000            ║"
echo "║   Press Ctrl+C to stop the server        ║"
echo "╚══════════════════════════════════════════╝"
echo ""

python3 app.py
