#!/usr/bin/env bash
# One-click start for Linux/macOS: creates a virtual environment, installs and runs JalSathi.
set -e
[ -d venv ] || python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
