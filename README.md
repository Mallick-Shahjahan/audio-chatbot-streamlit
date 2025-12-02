# Audio Chatbot (Streamlit) - Full Version

A full audio-to-audio chatbot using Streamlit for local deployment.

## Quick start (local machine)

1. Install Python (3.10/3.11 recommended; 3.13 may require manual PyAudio steps).
2. Create and activate virtual environment:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
3. Install PyAudio (for microphone input) if you plan to use the Listen button:
```powershell
pip install pipwin
pipwin install pyaudio
# or download wheel from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
```
4. Run the app:
```powershell
streamlit run streamlit_app.py
```

## Notes
- The Listen button captures audio using the microphone on the machine where Streamlit runs.
- SpeechRecognition uses Google Web Speech (internet required).
- gTTS requires internet to generate audio mp3s.
- If PyAudio isn't available, you can still use typed input with the text box.