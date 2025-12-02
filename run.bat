@echo off
if exist venv (
    call venv\Scripts\activate.bat
)
streamlit run streamlit_app.py
pause