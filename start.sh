#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# start.sh  –  Start backend + frontend together
# ─────────────────────────────────────────────────────────────────────────────

set -e

# Load env
if [ -f backend/.env ]; then
    export $(grep -v '^#' backend/.env | xargs)
fi

cleanup() {
    echo ""
    echo "Shutting down..."
    kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null
    exit 0
}
trap cleanup SIGINT SIGTERM

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║        AI Video Generator – Starting        ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# Start backend
echo "→ Starting Flask backend on port 5000..."
cd backend
source venv/bin/activate 2>/dev/null || true
python app.py &
BACKEND_PID=$!
cd ..

sleep 2

# Start frontend
echo "→ Starting React frontend on port 3000..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "  ✓ Backend  →  http://localhost:5000"
echo "  ✓ Frontend →  http://localhost:3000"
echo ""
echo "  Press Ctrl+C to stop"
echo ""

wait
