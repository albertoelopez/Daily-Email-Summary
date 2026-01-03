#!/bin/bash
# Setup script for Personal AI Assistant

echo "=========================================="
echo "Personal AI Assistant - Setup"
echo "=========================================="
echo ""

# Check Python version
echo "Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "✅ Python $python_version"
echo ""

# Check Ollama
echo "Checking Ollama..."
if curl -s http://localhost:11434 > /dev/null 2>&1; then
    echo "✅ Ollama is running"
else
    echo "❌ Ollama is not running"
    echo "   Start with: ollama serve"
    echo "   Or install from: https://ollama.com/download"
    exit 1
fi
echo ""

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
echo "✅ Virtual environment created"
echo ""

# Activate and install dependencies
echo "Installing dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
echo "✅ Dependencies installed"
echo ""

# Install Playwright browsers
echo "Installing Playwright browsers..."
playwright install chromium
echo "✅ Playwright installed"
echo ""

# Create necessary directories
echo "Creating directories..."
mkdir -p logs data config
echo "✅ Directories created"
echo ""

# Copy env file if doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "✅ .env created - Please edit with your settings"
else
    echo "✅ .env already exists"
fi
echo ""

# Pull Ollama model
echo "Checking Ollama model..."
if ollama list | grep -q "llama3.1"; then
    echo "✅ llama3.1 already installed"
else
    echo "Pulling llama3.1 model (this may take a while)..."
    ollama pull llama3.1
    echo "✅ Model downloaded"
fi
echo ""

echo "=========================================="
echo "Setup Complete!"
echo "=========================================="
echo ""
echo "Next steps:"
echo "1. Get Gmail API credentials from:"
echo "   https://console.cloud.google.com/apis/credentials"
echo ""
echo "2. Save as config/credentials.json"
echo ""
echo "3. Edit .env with your settings:"
echo "   nano .env"
echo ""
echo "4. Run the assistant:"
echo "   source venv/bin/activate"
echo "   python main.py"
echo ""
