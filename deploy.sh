#!/bin/bash

# Spike AI Backend - Deployment Script
# This script installs dependencies and starts the server
# Hackathon Requirement: Must complete within 7 minutes

set -e

echo "=== Spike AI Backend Deployment ==="
echo "Starting deployment at $(date)"

# Get the directory where the script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "Working directory: $SCRIPT_DIR"

# Cleanup function
cleanup() {
    if [ -f .server.pid ]; then
        PID=$(cat .server.pid)
        if kill -0 "$PID" 2>/dev/null; then
            echo "Stopping server (PID: $PID)..."
            kill "$PID" 2>/dev/null || true
        fi
    fi
}

# Trap for cleanup on script errors (but not on successful exit)
trap 'echo "Deployment interrupted"; cleanup; exit 1' INT TERM

# Check if Python is available
if command -v python3 &> /dev/null; then
    PYTHON=python3
elif command -v python &> /dev/null; then
    PYTHON=python
else
    echo "Error: Python not found"
    exit 1
fi

echo "Using Python: $($PYTHON --version)"

# Create virtual environment if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    $PYTHON -m venv .venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip -q

# Install dependencies
echo "Installing dependencies..."
if command -v uv &> /dev/null; then
    echo "Using uv for faster installation..."
    uv pip install -r requirements.txt
else
    pip install -r requirements.txt -q
fi

# Set Google Application Credentials
export GOOGLE_APPLICATION_CREDENTIALS="$SCRIPT_DIR/credentials.json"

# Check if credentials file exists
if [ ! -f "$SCRIPT_DIR/credentials.json" ]; then
    echo "Warning: credentials.json not found at $SCRIPT_DIR/credentials.json"
    echo "GA4 queries will fail without valid credentials"
fi

# Load environment variables from .env if it exists
if [ -f "$SCRIPT_DIR/.env" ]; then
    echo "Loading environment variables from .env..."
    set -a
    source "$SCRIPT_DIR/.env"
    set +a
fi

# Kill any existing process on port 8080
echo "Checking for existing processes on port 8080..."
if command -v lsof &> /dev/null; then
    lsof -ti:8080 | xargs kill -9 2>/dev/null || true
elif command -v fuser &> /dev/null; then
    fuser -k 8080/tcp 2>/dev/null || true
fi

# Start the server in the background
echo "Starting server on port 8080..."
nohup $PYTHON -m uvicorn main:app --host 0.0.0.0 --port 8080 > server.log 2>&1 &

# Store the PID
echo $! > .server.pid
echo "Server PID: $(cat .server.pid)"

# Wait for server to start
echo "Waiting for server to start..."
sleep 3

# Check if server is running
for i in {1..30}; do
    if curl -s http://localhost:8080/health > /dev/null 2>&1; then
        echo "Server is running!"
        echo "Health check: $(curl -s http://localhost:8080/health)"
        echo ""
        echo "=== Deployment Complete ==="
        echo "Server is running at http://0.0.0.0:8080"
        echo "API endpoint: POST http://0.0.0.0:8080/query"
        echo "Logs: $SCRIPT_DIR/server.log"
        exit 0
    fi
    echo "Waiting for server to be ready... ($i/30)"
    sleep 2
done

echo "Error: Server failed to start within timeout"
echo "Check server.log for details:"
tail -50 server.log
exit 1
