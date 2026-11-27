#!/bin/bash
cd "$(dirname "$0")" || exit 1
echo "Starting dashboard... open http://localhost:8501 in your browser."
echo "Close this window or press Ctrl+C to stop."
/opt/anaconda3/bin/python3 -m streamlit run app.py --server.port 8501 --server.headless true
