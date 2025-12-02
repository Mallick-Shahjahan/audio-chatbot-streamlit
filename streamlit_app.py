"""
streamlit_app.py
Full Audio-to-Audio chatbot using Streamlit.
Run: streamlit run streamlit_app.py
Notes:
 - This app captures microphone audio on the machine where the app runs (server).
 - Requires PyAudio for microphone access (install via pipwin on Windows or system packages on Linux).
 - Uses SpeechRecognition (Google Web Speech) for STT and gTTS for TTS playback (no paid API keys required).
 - Optional noise reduction via soundfile + noisereduce.
"""

import streamlit as st
import threading, queue, time, io, os, sys, tempfile, re
from gtts import gTTS
import numpy as np

# Optional imports (wrapped so missing packages show friendly messages)
try:
    import speech_recognition as sr
except Exception as e:
    sr = None

try:
    import soundfile as sf
    import noisereduce as nr
except Exception:
    sf = None
    nr = None

# Configuration
USE_NOISE_REDUCTION = True
PHRASE_TIME_LIMIT = None  # seconds or None for auto silence
TTS_LANG = "en"

# Simple rule-based chatbot logic
def get_bot_reply(user_text: str) -> str:
    if not user_text:
        return "Sorry, I didn't catch that."
    text = user_text.lower().strip()
    if any(g in text for g in ("hello", "hi", "hey", "good morning", "good evening")):
        return "Hello! How can I help you today?"
    if "time" in text:
        return f"The time is {time.strftime('%I:%M %p')}."
    if "date" in text or "day" in text:
        return f"Today is {time.strftime('%A, %B %d, %Y')}."
    m = re.search(r"what is (\\d+)\\s*([\\+\\-\\*/])\\s*(\\d+)", text)
    if m:
        a, op, b = int(m.group(1)), m.group(2), int(m.group(3))
        try:
            result = {"+": a + b, "-": a - b, "*": a * b, "/": a / b}[op]
            return f"The answer is {result}."
        except Exception:
            return "I couldn't compute that."
    if any(x in text for x in ("exit", "quit", "goodbye", "bye")):
        return "Goodbye!"
    return "I heard: " + user_text + ". Say 'exit' to quit."

# Recognize from microphone (blocking) - runs in a thread when user clicks
def recognize_from_mic(q, reduce_noise=USE_NOISE_REDUCTION, phrase_time_limit=PHRASE_TIME_LIMIT):
    if sr is None:
        q.put(("error", "speech_recognition not installed"))
        return
    r = sr.Recognizer()
    try:
        with sr.Microphone() as source:
            r.adjust_for_ambient_noise(source, duration=1)
            audio = r.listen(source, phrase_time_limit=phrase_time_limit)
    except Exception as e:
        q.put(("error", f"Microphone error: {e}"))
        return

    wav_bytes = audio.get_wav_data()
    # optional noise reduction path
    if reduce_noise and sf and nr:
        try:
            data, samplerate = sf.read(io.BytesIO(wav_bytes), dtype="float32")
            reduced = nr.reduce_noise(y=data, sr=samplerate)
            int16 = (reduced * 32767).astype(np.int16)
            cleaned = sr.AudioData(int16.tobytes(), samplerate, 2)
            text = r.recognize_google(cleaned)
        except Exception:
            try:
                text = r.recognize_google(audio)
            except Exception as e:
                q.put(("error", f"Recognition failed: {e}"))
                return
    else:
        try:
            text = r.recognize_google(audio)
        except Exception as e:
            q.put(("error", f"Recognition failed: {e}"))
            return

    q.put(("result", text))

# TTS via gTTS, returns bytes buffer with mp3
def tts_bytes(text: str, lang=TTS_LANG):
    try:
        t = gTTS(text=text, lang=lang)
        buf = io.BytesIO()
        t.write_to_fp(buf)
        buf.seek(0)
        return buf.read()
    except Exception as e:
        return None

# Streamlit UI
st.set_page_config(page_title="Audio Chatbot (Streamlit)", layout="centered")

st.title("Audio → Text → Reply → Audio Chatbot (Streamlit)")
st.write("This app runs on your machine. Press **Listen** to record a short message using the system microphone.")

col1, col2 = st.columns([1,1])

with col1:
    listen_btn = st.button("🎤 Listen (microphone)")

with col2:
    typed = st.text_input("Or type message and press Send")
    send_btn = st.button("Send Text")

status = st.empty()
log = st.empty()

if 'history' not in st.session_state:
    st.session_state['history'] = []

# Threading queue
if 'q' not in st.session_state:
    st.session_state['q'] = queue.Queue()

if listen_btn:
    status.info("Listening... Please speak (will auto-stop on silence).")
    st.session_state['q'] = queue.Queue()
    thread = threading.Thread(target=recognize_from_mic, args=(st.session_state['q'],), daemon=True)
    thread.start()

# Process queue results (non-blocking)
if not st.session_state['q'].empty():
    typ, data = st.session_state['q'].get()
    if typ == "error":
        status.error(data)
    elif typ == "result":
        user_text = data
        st.session_state['history'].append(("You", user_text))
        status.success("Recognized: " + user_text)
        reply = get_bot_reply(user_text)
        st.session_state['history'].append(("Bot", reply))
        # generate TTS bytes and play
        audio_bytes = tts_bytes(reply)
        if audio_bytes:
            st.audio(audio_bytes, format="audio/mp3")
        else:
            st.warning("TTS failed; check gTTS installation or network.")

if send_btn and typed.strip():
    user_text = typed.strip()
    st.session_state['history'].append(("You", user_text))
    reply = get_bot_reply(user_text)
    st.session_state['history'].append(("Bot", reply))
    audio_bytes = tts_bytes(reply)
    if audio_bytes:
        st.audio(audio_bytes, format="audio/mp3")
    else:
        st.warning("TTS failed; check gTTS installation or network.")

# Show conversation
if st.session_state['history']:
    for who, text in st.session_state['history'][-20:]:
        if who == "You":
            st.markdown(f"**You:** {text}")
        else:
            st.markdown(f"**Bot:** {text}")