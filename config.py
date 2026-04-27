"""
Hand Gesture AI System - Configuration
=======================================
All settings, gesture mappings, IoT device definitions, and UI constants.
"""

# ─────────────────────────────────────────────
# MediaPipe Configuration
# ─────────────────────────────────────────────
MEDIAPIPE_MAX_HANDS = 1
MEDIAPIPE_DETECTION_CONFIDENCE = 0.65
MEDIAPIPE_TRACKING_CONFIDENCE = 0.55

# ─────────────────────────────────────────────
# Camera Configuration
# ─────────────────────────────────────────────
CAMERA_INDEX = 0
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# ─────────────────────────────────────────────
# Gesture Configuration
# ─────────────────────────────────────────────
GESTURE_COOLDOWN = 1.2          # seconds between gesture triggers
GESTURE_CONFIDENCE_THRESHOLD = 0.55
GESTURE_BUFFER_SIZE = 7         # frames to average for stability
GESTURE_HOLD_FRAMES = 4         # gesture must be stable for this many consecutive frames

# ─────────────────────────────────────────────
# LLaMA / Ollama Configuration
# ─────────────────────────────────────────────
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "phi3"
OLLAMA_TIMEOUT = 120

# ─────────────────────────────────────────────
# Gesture Name Display Mapping
# ─────────────────────────────────────────────
GESTURE_NAMES = {
    "fist":         "✊ Fist",
    "open_palm":    "🖐️ Open Palm",
    "thumbs_up":    "👍 Thumbs Up",
    "thumbs_down":  "👎 Thumbs Down",
    "peace":        "✌️ Peace",
    "pointing":     "👆 Pointing",
    "ok_sign":      "👌 OK Sign",
    "rock":         "🤟 Rock",
    "pinch":        "🤏 Pinch",
    "pinky":        "🤙 Pinky",
    "three":        "3️⃣ Three",
    "none":         "—  No Gesture",
}

# ─────────────────────────────────────────────
# IoT Device Definitions
# ─────────────────────────────────────────────
IOT_DEVICES = {
    "light": {
        "name": "Smart Light",
        "icon": "💡",
        "states": ["OFF", "ON"],
        "properties": {"brightness": 100},
    },
    "fan": {
        "name": "Smart Fan",
        "icon": "🌀",
        "states": ["OFF", "ON"],
        "properties": {"speed": 3},
    },
    "ac": {
        "name": "Air Conditioner",
        "icon": "❄️",
        "states": ["OFF", "ON"],
        "properties": {"temperature": 24},
    },
    "tv": {
        "name": "Smart TV",
        "icon": "📺",
        "states": ["OFF", "ON"],
        "properties": {"volume": 50},
    },
    "music": {
        "name": "Music Player",
        "icon": "🎵",
        "states": ["OFF", "ON"],
        "properties": {"volume": 70},
    },
    "door": {
        "name": "Smart Door",
        "icon": "🚪",
        "states": ["LOCKED", "UNLOCKED"],
        "properties": {},
    },
}

# ─────────────────────────────────────────────
# Mode 1 — IoT Gesture → Action Mapping
# ─────────────────────────────────────────────
IOT_GESTURE_ACTIONS = {
    "thumbs_up":    {"device": "selected", "action": "PROP_UP",  "desc": "🔼 Property Increase"},
    "thumbs_down":  {"device": "selected", "action": "PROP_DOWN","desc": "🔽 Property Decrease"},
    "peace":        {"device": "fan",      "action": "TOGGLE",  "desc": "🌀 Fan Toggle"},
    "fist":         {"device": "all",      "action": "OFF",     "desc": "🔴 All Devices OFF"},
    "open_palm":    {"device": "all",      "action": "ON",      "desc": "🟢 All Devices ON"},
    "pointing":     {"device": "next",     "action": "SELECT",  "desc": "👆 Select Next Device"},
    "ok_sign":      {"device": "selected", "action": "TOGGLE",  "desc": "👌 Toggle Selected"},
    "rock":         {"device": "music",    "action": "TOGGLE",  "desc": "🎵 Music Toggle"},
    "pinch":        {"device": "ac",       "action": "TOGGLE",  "desc": "❄️ AC Toggle"},
    "three":        {"device": "selected", "action": "TOGGLE",  "desc": "3️⃣ Toggle Selected"},
}

# ─────────────────────────────────────────────
# Mode 2 — Gesture → Chat Words
# ─────────────────────────────────────────────
CHAT_GESTURE_WORDS = {
    "thumbs_up":    "Yes, I agree",
    "thumbs_down":  "No, I disagree",
    "peace":        "Please explain it simply",
    "open_palm":    "Hello",
    "pointing":     "Tell me more about that",
    "rock":         "Please translate to Hindi",
    "pinch":        "Give me a very brief answer",
    "three":        "Thank you",
    # ok_sign  → SEND the buffer (auto-send after each gesture in real-time mode)
    # fist     → CLEAR the buffer
}

# Real-time mode: each gesture auto-sends immediately to LLaMA
# Set False = gestures accumulate into a sentence, OK Sign sends
CHAT_REALTIME = False

# ─────────────────────────────────────────────
# LLaMA Gesture Context Hints
# ─────────────────────────────────────────────
LLAMA_GESTURE_CONTEXT = {
    "thumbs_up":    "The user agrees or says yes.",
    "thumbs_down":  "The user disagrees or says no.",
    "peace":        "The user wants a simple / easy explanation.",
    "fist":         "The user wants you to repeat or emphasize.",
    "open_palm":    "The user says hello or wants to stop.",
    "pointing":     "The user wants you to continue or elaborate.",
    "ok_sign":      "The user confirms.",
    "rock":         "The user wants translation to Hindi.",
    "pinch":        "The user wants a very brief / short answer.",
}

# ─────────────────────────────────────────────
# UI Theme (Dark)
# ─────────────────────────────────────────────
UI_BG           = "#1a1a2e"
UI_BG2          = "#16213e"
UI_ACCENT       = "#0f3460"
UI_HIGHLIGHT    = "#e94560"
UI_TEXT          = "#ffffff"
UI_TEXT2         = "#a0a0b0"
UI_GREEN         = "#00cc66"
UI_RED           = "#ff4455"
UI_ORANGE        = "#ffaa00"
UI_FONT          = "Segoe UI"
