#!/bin/bash
# Setup script for Unified AI Dashboard

echo "Setting up Unified AI Dashboard..."

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv .venv

# Activate virtual environment
source .venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create logs directory
mkdir -p logs

# Make sure static directory exists
mkdir -p static

echo ""
echo "Setup complete!"
echo ""
echo "To run the dashboard server:"
echo "  source .venv/bin/activate"
echo "  python server.py"
echo ""
echo "Or install as a service with:"
echo "  ./install_service.sh"
echo ""
echo "Dashboard will be available at: http://localhost:8200"
