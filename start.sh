#!/bin/bash

# Function to handle shutdown
cleanup() {
    echo "Shutting down services..."
    kill $FLASK_PID 2>/dev/null
    kill $STREAMLIT_PID 2>/dev/null
    exit 0
}

# Trap signals for graceful shutdown
trap cleanup SIGTERM SIGINT

# Start Flask API in the background
echo "Starting Flask API on port 5002..."
python app.py &
FLASK_PID=$!

# Wait a moment for Flask to start
sleep 2

# Start Streamlit app in the background
echo "Starting Streamlit app on port 8502..."
streamlit run streamlit_app.py --server.headless=true --server.port=8502 --server.address=0.0.0.0 &
STREAMLIT_PID=$!

# Keep script running and check if processes are still alive
while true; do
    if ! kill -0 $FLASK_PID 2>/dev/null; then
        echo "Flask process died, exiting..."
        kill $STREAMLIT_PID 2>/dev/null
        exit 1
    fi
    if ! kill -0 $STREAMLIT_PID 2>/dev/null; then
        echo "Streamlit process died, exiting..."
        kill $FLASK_PID 2>/dev/null
        exit 1
    fi
    sleep 5
done

