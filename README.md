# Hand Gesture AI System

> Real-time hand gesture recognition system with **two modes**: IoT Smart-Home Control & AI Chat powered by a local LLM (Phi-3 via Ollama).

Built with **MediaPipe** for hand tracking, **rule-based gesture classification**, and a **local LLM** — fully offline, no cloud dependency.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)
![OpenCV](https://img.shields.io/badge/OpenCV-4.8+-green?logo=opencv)
![MediaPipe](https://img.shields.io/badge/MediaPipe-0.10+-orange)
![Ollama](https://img.shields.io/badge/Ollama-Phi3-purple)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## Features

| # | Feature | Description |
|---|---------|-------------|
| 1 | **Real-time Hand Tracking** | MediaPipe 21-landmark detection at ~30 FPS |
| 2 | **11 Gestures Recognized** | Thumbs Up/Down, Fist, Open Palm, Peace, Pointing, OK, Rock, Pinch, Pinky, Three |
| 3 | **Mode 1 — IoT Control** | Control 6 simulated smart-home devices via gestures |
| 4 | **Mode 2 — AI Chat** | Build messages with gestures or keyboard → send to local LLM |
| 5 | **9-Page Vocabulary System** | Greetings, Questions, Actions, Feelings, Topics + 4 letter-spelling pages |
| 6 | **Gesture Combos** | Two quick gestures = special phrases (e.g., 🖐️+👍 = "Hello! How are you?") |
| 7 | **Letter Spelling** | Spell custom words letter-by-letter using gesture pages |
| 8 | **Hold-Frame Stabilization** | Gesture must be stable for 4+ consecutive frames before triggering |
| 9 | **7-Frame Temporal Smoothing** | Rolling buffer prevents gesture flickering |
| 10 | **Colored Hand Skeleton** | Each finger rendered in a unique color with fingertip highlights |
| 11 | **Camera HUD Overlay** | FPS counter, hand detection indicator, gesture name + confidence bar on video |
| 12 | **Keyboard + Gesture Input** | Type or gesture — both work in chat mode |
| 13 | **Session Timer** | Live session duration in footer |
| 14 | **Gesture Statistics** | Tracks most-used gestures in real-time |
| 15 | **Dark Modern UI** | Clean Tkinter interface with device cards & chat panel |
| 16 | **Offline AI** | Local Phi-3 model via Ollama — no internet required |
| 17 | **Confidence Bar** | Visual confidence display (color-coded green/orange/red) |
| 18 | **Action Log** | Timestamped log of all IoT actions |
| 19 | **Gesture Guide Panel** | Context-sensitive guide that changes per mode and vocabulary page |
| 20 | **Device Property Control** | Adjust brightness, temperature, speed, volume via gestures |

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Hand Detection | **MediaPipe Hands** (21 landmarks) + **OpenCV** |
| Gesture Classification | Rule-based finger-state patterns with dual-check detection |
| LLM | **Phi-3** via **Ollama** (local, private, offline) |
| UI | **Tkinter** + **Pillow** |
| TTS | **edge-tts** (Microsoft Neural Voices) + **pyttsx3** fallback |
| Language | **Python 3.10+** |

---

## Project Structure

```
HandGestureAI/
├── main.py                 # Entry point
├── ui_app.py               # Tkinter UI — two-mode interface
├── gesture_engine.py       # MediaPipe hand tracking + gesture classifier + HUD overlay
├── gesture_vocabulary.py   # 9-page vocabulary system, combos, spelling, sentence builder
├── iot_controller.py       # Simulated smart-home device controller
├── llama_engine.py         # Ollama/Phi-3 LLM integration with async chat
├── tts_engine.py           # Text-to-Speech engine (edge-tts + pyttsx3 fallback)
├── audio_player.py         # Sound effects utility
├── config.py               # All settings, mappings, thresholds, UI theme
├── hand_landmarker.task    # MediaPipe hand landmark model
├── requirements.txt        # Python dependencies
├── run.bat                 # One-click setup & run (Windows)
├── architecture.md         # System architecture diagram
└── README.md               # This file
```

---

## Quick Start

### Prerequisites

- **Python 3.10+**
- **Webcam** (built-in or USB)
- **Windows 10/11** (recommended for TTS and audio features)

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/HandGestureAI.git
cd HandGestureAI
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Run the App

```bash
python main.py
```

### 4. (Optional) Enable AI Chat

```bash
# Install Ollama from https://ollama.ai
# Pull the Phi-3 model:
ollama pull phi3
# The app auto-detects it on startup
```

### One-Click (Windows)

Double-click **`run.bat`** — it installs dependencies and launches the app automatically.

---

## Gesture Reference

### Mode 1 — IoT Smart Home Control

| Gesture | Action |
|---------|--------|
| 👍 Thumbs Up | Increase property (brightness/speed/temp/volume) |
| 👎 Thumbs Down | Decrease property |
| ✌️ Peace | Fan Toggle |
| ✊ Fist | All Devices OFF |
| 🖐️ Open Palm | All Devices ON |
| 👆 Pointing | Select Next Device |
| 👌 OK Sign | Toggle Selected Device |
| 🤟 Rock | Music Toggle |
| 🤏 Pinch | AC Toggle |
| 3️⃣ Three | Toggle Selected Device |

### Mode 2 — AI Chat (Vocabulary Pages)

Navigate between 9 vocabulary pages using 👆 Pointing gesture:

**Word Pages (5):** Greetings, Questions, Actions, Feelings, Topics
**Spelling Pages (4):** Letters A-G, H-N, O-U, V-Z + Space

| Gesture | Function |
|---------|----------|
| 🖐️ 👍 👎 ✌️ 3️⃣ 🤟 🤏 | Maps to a word/letter based on current page |
| 👆 Pointing | Next vocabulary page |
| 👌 OK Sign | Send sentence / Finish spelling word |
| ✊ Fist | Clear buffer |
| 🤙 Pinky | Delete last word/letter |

**Quick Combos:** Two gestures in rapid succession trigger special phrases:
- 🖐️ + 👍 → "Hello! How are you?"
- 👍 + 👍 → "Absolutely yes!"
- ✌️ + ✌️ → "Please explain in detail"
- And 7 more combos...

---

## System Architecture

```
Camera Feed  →  MediaPipe (21 Landmarks)  →  Gesture Classifier
                                                     │
                    ┌────────────────────────────────┤
                    ▼                                ▼
            Mode 1: IoT                     Mode 2: AI Chat
            ┌──────────────┐               ┌───────────────────┐
            │ 💡 Light      │               │ Gesture → Word     │
            │ 🌀 Fan        │               │ 9 Vocabulary Pages │
            │ ❄️ AC         │               │ Combos + Spelling  │
            │ 📺 TV         │               │ Buffer → Sentence  │
            │ 🎵 Music      │               │ Send → Phi-3 LLM   │
            │ 🚪 Door       │               │ Response → Display  │
            └──────────────┘               └───────────────────┘
```

---

## Configuration

All settings are in [`config.py`](config.py):

| Setting | Default | Description |
|---------|---------|-------------|
| `MEDIAPIPE_DETECTION_CONFIDENCE` | 0.65 | Hand detection threshold |
| `MEDIAPIPE_TRACKING_CONFIDENCE` | 0.55 | Hand tracking threshold |
| `GESTURE_COOLDOWN` | 1.2s | Minimum time between gesture triggers |
| `GESTURE_CONFIDENCE_THRESHOLD` | 0.55 | Minimum confidence to accept a gesture |
| `GESTURE_BUFFER_SIZE` | 7 | Temporal smoothing buffer (frames) |
| `GESTURE_HOLD_FRAMES` | 4 | Consecutive stable frames required |
| `OLLAMA_MODEL` | phi3 | LLM model name |
| `OLLAMA_TIMEOUT` | 120s | Max wait for LLM response |
| `CAMERA_INDEX` | 0 | Camera device index |

---

## How It Works

1. **Hand Detection:** MediaPipe detects 21 hand landmarks from webcam feed at ~30 FPS
2. **Finger State Analysis:** Each finger's extension is determined using dual-check detection (Y-position + distance-from-MCP)
3. **Gesture Classification:** Rule-based classifier maps finger states to one of 11 gestures
4. **Temporal Smoothing:** 7-frame rolling buffer + 4-frame hold requirement eliminates flickering
5. **Action Dispatch:** Recognized gesture triggers either IoT device control or vocabulary word selection
6. **AI Chat:** Accumulated words form a sentence, sent to local Phi-3 model via Ollama API
7. **Camera HUD:** Professional overlay renders FPS, gesture name, confidence bar, and hand status

---

## Requirements

- Python 3.10+
- Webcam (640×480 minimum)
- 4 GB+ RAM
- (Optional) [Ollama](https://ollama.ai) with Phi-3 for AI chat mode

---

## License

MIT — free to use for academic, personal, and commercial projects.
