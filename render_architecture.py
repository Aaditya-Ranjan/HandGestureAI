"""Render the architecture diagram to a JPG image using mermaid.ink API."""
import base64, requests, sys, zlib

MERMAID = r"""
graph TB
    subgraph Entry["Entry Point"]
        MAIN["main.py\nmain()"]
    end

    subgraph Core["Core UI & Orchestration"]
        UI["ui_app.py\nHandGestureApp\nTkinter GUI - Camera Loop\nMode Switch - Gesture Dispatch"]
    end

    subgraph Config["Configuration"]
        CFG["config.py\nMediaPipe / Camera / Gesture\nOllama / IoT / UI Theme constants"]
    end

    subgraph Engines["Processing Engines"]
        GE["gesture_engine.py\nGestureEngine\nMediaPipe Hand Landmarker\nRule-based classifier\nTemporal smoothing"]
        GV["gesture_vocabulary.py\nGestureVocabulary\n9 vocabulary pages\nCombos - Spelling\nSentence builder"]
        LLM["llama_engine.py\nLlamaEngine\nOllama chat API\nThread-safe - Fallback responses"]
    end

    subgraph IO["Output & Control"]
        IOT["iot_controller.py\nIoTController\nIoTDevice\n6 virtual smart-home devices"]
        TTS["tts_engine.py\nTTSEngine\npyttsx3 background worker\nNon-blocking TTS queue"]
        AUD["audio_player.py\nplay_music_clip\nplay_welcome_sound\nwinsound beep jingles"]
    end

    subgraph External["External Resources"]
        CAM["Webcam\nOpenCV VideoCapture"]
        MODEL["hand_landmarker.task\nMediaPipe model file"]
        OLLAMA["Ollama Server\nlocalhost:11434\ntinyllama model"]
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
"""

def encode_mermaid(graph: str) -> str:
    """Encode mermaid graph for mermaid.ink using pako-style deflate + base64url."""
    compressed = zlib.compress(graph.strip().encode("utf-8"), level=9)
    # mermaid.ink uses base64url encoding of the compressed payload
    return base64.urlsafe_b64encode(compressed).decode("ascii")

def main():
    encoded = encode_mermaid(MERMAID)
    url = f"https://mermaid.ink/img/pako:{encoded}?type=jpg&bgColor=white&width=1600&height=1200"
    
    print(f"Fetching diagram from mermaid.ink ...")
    resp = requests.get(url, timeout=30)
    
    if resp.status_code != 200:
        print(f"mermaid.ink returned status {resp.status_code}, trying SVG-to-JPG fallback ...")
        # Try simpler base64 approach
        b64 = base64.urlsafe_b64encode(MERMAID.strip().encode("utf-8")).decode("ascii")
        url2 = f"https://mermaid.ink/img/{b64}?type=jpg&bgColor=white&width=1600"
        resp = requests.get(url2, timeout=30)
        if resp.status_code != 200:
            print(f"Error: Could not render diagram (status {resp.status_code})")
            sys.exit(1)
    
    out = "architecture.jpg"
    with open(out, "wb") as f:
        f.write(resp.content)
    print(f"Saved: {out} ({len(resp.content) // 1024} KB)")

if __name__ == "__main__":
    main()
