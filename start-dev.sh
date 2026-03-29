#!/bin/bash

# Start the development environment for the Character Conversation App

echo "🚀 Starting Character Conversation App"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  No .env file found. Creating one from .env.example..."
    if [ -f .env.example ]; then
        cp .env.example .env
        echo "✅ Created .env file. Please edit it with your API keys before running again."
        exit 1
    else
        echo "❌ No .env.example found either. Please create a .env file with:"
        echo "   ANTHROPIC_API_KEY=your_key_here"
        echo "   REPLICATE_API_TOKEN=your_token_here"
        echo "   ELEVENLABS_API_KEY=your_key_here"
        exit 1
    fi
fi

# Function to handle Ctrl+C
cleanup() {
    echo ""
    echo "🛑 Shutting down services..."
    kill $BACKEND_PID $FRONTEND_PID 2>/dev/null
    exit 0
}
trap cleanup INT

# Start backend
echo "📡 Starting backend server..."
cd backend
source ../.env 2>/dev/null || export $(cat ../.env | xargs)
.venv/bin/python main.py &
BACKEND_PID=$!
cd ..

# Give backend time to start
sleep 3

# Start frontend
echo "🎨 Starting frontend..."
cd frontend
npm start &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Services started!"
echo ""
echo "📡 Backend API: http://localhost:8000"
echo "🎨 Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both services"
echo ""

# Wait for processes
wait
