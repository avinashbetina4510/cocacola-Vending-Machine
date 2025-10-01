#!/bin/bash

# Coca-Cola Vending Machine Web Application Startup Script

echo "🥤 Starting Coca-Cola Vending Machine Web Application..."

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.7 or higher."
    exit 1
fi

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Please install pip3."
    exit 1
fi

# Install dependencies
echo "📦 Installing dependencies..."
pip3 install -r requirements.txt

# Check if installation was successful
if [ $? -ne 0 ]; then
    echo "❌ Failed to install dependencies. Please check your Python environment."
    exit 1
fi

echo "✅ Dependencies installed successfully!"

# Start the Flask application
echo "🚀 Starting Flask application..."
echo "🌐 Web interface will be available at: http://localhost:5000"
echo "📱 API endpoints available at: http://localhost:5000/api/"
echo ""
echo "Press Ctrl+C to stop the application"
echo ""

python3 app.py
