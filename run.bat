@echo off
REM One-click start for Windows: creates a virtual environment, installs and runs JalSathi.
if not exist venv ( python -m venv venv )
call venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
