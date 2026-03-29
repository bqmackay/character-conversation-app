#!/bin/bash

echo "📚 Starting Character Conversation App Backend"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ .env file not found!"
    echo "Please copy .env.example to .env and add your API keys"
    exit 1
fi

# Check if Anthropic API key is set
if grep -q "your_anthropic_api_key_here" .env; then
    echo "⚠️  WARNING: ANTHROPIC_API_KEY is not set in .env"
    echo "You need a valid Anthropic API key to use the extraction pipeline"
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running"
    echo "Please start Docker first"
    exit 1
fi

# Start database
echo "🐘 Starting PostgreSQL..."
docker-compose up -d

echo "⏳ Waiting for database to be ready..."
sleep 5

# Check if database is healthy
if ! docker-compose ps | grep -q "healthy"; then
    echo "⚠️  Database might not be fully ready yet, but continuing..."
fi

echo "🚀 Starting FastAPI backend (with hot reload)..."
cd backend

# Use the Python 3.12 venv (required for Kokoro TTS — kokoro requires Python <3.13)
if [ -f ".venv/bin/uvicorn" ]; then
    .venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --reload
else
    uvicorn main:app --host 0.0.0.0 --port 8000 --reload
fi
