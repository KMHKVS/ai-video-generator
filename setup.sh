#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# setup.sh  –  One-time setup for AI Video Generator
# Run:  bash setup.sh
# ─────────────────────────────────────────────────────────────────────────────

set -e

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║        AI Video Generator – Setup           ║"
echo "╚══════════════════════════════════════════════╝"
echo ""

# ── 1. Check prerequisites ────────────────────────────────────────────────────
command -v python3 >/dev/null 2>&1 || { echo "ERROR: python3 not found"; exit 1; }
command -v pip3    >/dev/null 2>&1 || { echo "ERROR: pip3 not found"; exit 1; }
command -v node    >/dev/null 2>&1 || { echo "ERROR: node not found"; exit 1; }
command -v npm     >/dev/null 2>&1 || { echo "ERROR: npm not found"; exit 1; }
command -v ffmpeg  >/dev/null 2>&1 || { echo "WARNING: ffmpeg not found – install it for full functionality"; }

echo "✓ Prerequisites checked"

# ── 2. Configure API key ──────────────────────────────────────────────────────
if [ ! -f backend/.env ]; then
    if [ -z "$GROQ_API_KEY" ]; then
        echo ""
        read -rp "Enter your Groq API key (get one at console.groq.com): " GROQ_KEY
    else
        GROQ_KEY="$GROQ_API_KEY"
    fi
    echo "GROQ_API_KEY=$GROQ_KEY" > backend/.env
    echo "✓ Created backend/.env"
else
    echo "✓ backend/.env already exists"
fi

# ── 3. Python backend ─────────────────────────────────────────────────────────
echo ""
echo "→ Installing Python dependencies..."
cd backend
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q
pip install -r requirements.txt -q
echo "✓ Python dependencies installed"
cd ..

# ── 4. Node frontend ──────────────────────────────────────────────────────────
echo ""
echo "→ Installing Node dependencies..."
cd frontend
npm install --silent
echo "✓ Node dependencies installed"
cd ..

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║              Setup Complete! ✓              ║"
echo "╚══════════════════════════════════════════════╝"
echo ""
echo "  To start the application run:  bash start.sh"
echo ""
