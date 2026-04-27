# HandGestureAI — System Architecture

```mermaid
graph TB
    subgraph Entry["Entry Point"]
        MAIN["main.py<br/><i>main()</i>"]
    end

    subgraph Core["Core UI & Orchestration"]
        UI["ui_app.py<br/><b>HandGestureApp</b><br/>Tkinter GUI · Camera Loop<br/>Mode Switch · Gesture Dispatch"]
    end

    subgraph Config["Configuration"]
        CFG["config.py<br/>MediaPipe / Camera / Gesture<br/>Ollama / IoT / UI Theme constants"]
    end

    subgraph Engines["Processing Engines"]
        GE["gesture_engine.py<br/><b>GestureEngine</b><br/>MediaPipe Hand Landmarker<br/>Rule-based classifier<br/>Temporal smoothing"]
        GV["gesture_vocabulary.py<br/><b>GestureVocabulary</b><br/>9 vocabulary pages<br/>Combos · Spelling<br/>Sentence builder"]
        LLM["llama_engine.py<br/><b>LlamaEngine</b><br/>Ollama chat API<br/>Thread-safe · Fallback responses"]
    end

    subgraph IO["Output & Control"]
        IOT["iot_controller.py<br/><b>IoTController</b><br/><b>IoTDevice</b><br/>6 virtual smart-home devices"]
        TTS["tts_engine.py<br/><b>TTSEngine</b><br/>edge-tts neural voice<br/>pyttsx3 fallback<br/>Non-blocking queue"]
        AUD["audio_player.py<br/><i>play_music_clip()</i><br/><i>play_welcome_sound()</i><br/>winsound beep jingles"]
    end

    subgraph External["External Resources"]
        CAM["🎥 Webcam<br/>OpenCV VideoCapture"]
        MODEL["hand_landmarker.task<br/>MediaPipe model file"]
        OLLAMA["Ollama Server<br/>localhost:11434<br/>Phi-3 model"]
    end

    MAIN -->|"creates & runs"| UI

    UI -->|"_camera_tick()"| GE
    UI -->|"Mode 1: execute_gesture()"| IOT
    UI -->|"Mode 2: translate()"| GV
    UI -->|"chat_async()"| LLM
    UI -->|"speak()"| TTS
    UI -->|"play sounds"| AUD

    GE -.->|"reads"| CFG
    IOT -.->|"reads"| CFG
    LLM -.->|"reads"| CFG
    UI -.->|"reads"| CFG

    GE -->|"loads"| MODEL
    GE -->|"captures frames"| CAM
    LLM -->|"HTTP POST /api/chat"| OLLAMA

    classDef entry fill:#4a6fa5,stroke:#2d4a7a,color:#fff
    classDef core fill:#e07a3a,stroke:#b85d28,color:#fff
    classDef config fill:#7b68ee,stroke:#5a4fcf,color:#fff
    classDef engine fill:#2ea87e,stroke:#1e7a5a,color:#fff
    classDef io fill:#d4a843,stroke:#b08930,color:#fff
    classDef external fill:#888,stroke:#666,color:#fff

    class MAIN entry
    class UI core
    class CFG config
    class GE,GV,LLM engine
    class IOT,TTS,AUD io
    class CAM,MODEL,OLLAMA external
```

## Data Flow

```
Camera → GestureEngine.process_frame() → gesture name + confidence
    ↓ (cooldown filter)
    ├─ Mode 1 (IoT) → IoTController.execute_gesture() → device state changes → UI card refresh + TTS + audio
    └─ Mode 2 (Chat) → GestureVocabulary.translate() → word buffer → LlamaEngine.chat_async() → TTS reply
```

## Module Summary

| Module | Role | Key Class/Functions |
|--------|------|-------------------|
| `main.py` | Entry point | `main()` |
| `config.py` | Central constants | MediaPipe, Camera, Gesture, Ollama, IoT, UI Theme |
| `ui_app.py` | GUI & orchestration | `HandGestureApp` — Tkinter, camera loop, gesture dispatch |
| `gesture_engine.py` | Hand detection & classification | `GestureEngine` — MediaPipe + rule-based classifier |
| `gesture_vocabulary.py` | Gesture-to-word mapping | `GestureVocabulary` — 9 pages, combos, spelling |
| `llama_engine.py` | LLM chat interface | `LlamaEngine` — Ollama API, thread-safe, fallback |
| `iot_controller.py` | Smart-home simulation | `IoTController`, `IoTDevice` — 6 virtual devices |
| `tts_engine.py` | Text-to-speech | `TTSEngine` — pyttsx3 background worker |
| `audio_player.py` | Sound effects | `play_music_clip()`, `play_welcome_sound()` |
