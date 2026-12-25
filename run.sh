#!/usr/bin/env bash
# Starts the API (port 8000) and the Streamlit app (port 8501). Ctrl+C stops both.
set -e
cd "$(dirname "$0")"
python -m uvicorn backend.app.main:app --port 8000 &
API=$!
trap 'kill $API' EXIT
cd frontend && python -m streamlit run app.py
