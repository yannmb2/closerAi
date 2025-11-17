#!/bin/bash
# CloserAI Startup Script for macOS

echo "🚀 Starting CloserAI..."
echo ""

# Activate virtual environment
source venv/bin/activate

# Start the Flask application
echo "📡 Starting Flask server on http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo ""

python app.py
