#!/bin/bash

# Coca-Cola Vending Machine Runner Script
echo "🥤 Starting Coca-Cola Vending Machine..."
echo "========================================"

# Check if Python 3 is available
if command -v python3 &> /dev/null; then
    python3 coca_cola_vending_machine.py
elif command -v python &> /dev/null; then
    python coca_cola_vending_machine.py
else
    echo "❌ Python is not installed or not in PATH"
    echo "Please install Python 3 to run the vending machine"
    exit 1
fi
