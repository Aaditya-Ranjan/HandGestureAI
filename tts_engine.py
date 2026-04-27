"""
Text-to-Speech Engine
======================
Neural TTS via edge-tts (Microsoft Azure neural voices) with Windows MCI playback.
Falls back to pyttsx3 if edge-tts is unavailable or offline.
"""

import threading
import queue
import tempfile
import os
import asyncio
import ctypes
import time as _time


# ─── Windows MCI helper (plays mp3 with zero extra deps) ───
def _mci_send(command: str) -> str:
    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.winmm.mciSendStringW(command, buf, 255, 0)
    return buf.value


class TTSEngine:
    """Non-blocking TTS with natural neural voice (edge-tts) + pyttsx3 fallback."""

    # ── Microsoft Neural Voice ──
    # Natural-sounding English voices (change as you like):
    #   en-US-JennyNeural   (female, warm)
    #   en-US-GuyNeural     (male, clear)
    #   en-US-AriaNeural    (female, expressive)
    #   en-GB-SoniaNeural   (British female)
    VOICE = "en-US-JennyNeural"

    def __init__(self):
        self.enabled = False
        self._queue: queue.Queue = queue.Queue()
        self._use_edge = False
        self._pyttsx3_engine = None
        self._ready = threading.Event()
        self._stop_flag = threading.Event()

        # Start worker
        self._worker = threading.Thread(target=self._run, daemon=True)
        self._worker.start()
        self._ready.wait(timeout=5)

    # ──────── worker ────────

    def _run(self):
        # Try edge-tts first (neural voice)
        try:
            import edge_tts  # noqa: F401
            self._use_edge = True
            print(f"[TTS] Neural voice ready: {self.VOICE}")
        except Exception:
            self._use_edge = False

        # Fallback: pyttsx3
        if not self._use_edge:
            try:
                import pyttsx3
                self._pyttsx3_engine = pyttsx3.init()
                self._pyttsx3_engine.setProperty("rate", 175)
                self._pyttsx3_engine.setProperty("volume", 0.9)
                for v in self._pyttsx3_engine.getProperty("voices"):
                    if "zira" in v.name.lower() or "english" in v.name.lower():
                        self._pyttsx3_engine.setProperty("voice", v.id)
                        break
                print("[TTS] Fallback pyttsx3 ready")
            except Exception as exc:
                print(f"[TTS] init error: {exc}")

        self._ready.set()

        while True:
            text = self._queue.get()
            if text is None:
                break
            if not self.enabled:
                continue
            self._stop_flag.clear()

            if self._use_edge:
                self._speak_edge(text)
            elif self._pyttsx3_engine:
                self._speak_pyttsx3(text)

    # ──────── edge-tts (neural voice) ────────

    def _speak_edge(self, text: str):
        """Generate speech with edge-tts, play with Windows MCI."""
        try:
            import edge_tts

            # Generate to a temp mp3 file
            tmp = os.path.join(tempfile.gettempdir(), "_handgesture_tts.mp3")

            async def _generate():
                communicate = edge_tts.Communicate(text, self.VOICE)
                await communicate.save(tmp)

            # Run the async generation
            loop = asyncio.new_event_loop()
            try:
                loop.run_until_complete(_generate())
            finally:
                loop.close()

            if self._stop_flag.is_set():
                return

            # Play with Windows MCI (no extra packages needed)
            _mci_send("close tts_voice")
            _mci_send(f'open "{tmp}" type mpegvideo alias tts_voice')
            _mci_send("play tts_voice")

            # Wait for playback to finish
            while True:
                if self._stop_flag.is_set():
                    _mci_send("stop tts_voice")
                    break
                status = _mci_send("status tts_voice mode")
                if status != "playing":
                    break
                _time.sleep(0.05)

            _mci_send("close tts_voice")

            # Cleanup
            try:
                os.remove(tmp)
            except OSError:
                pass

        except Exception as exc:
            print(f"[TTS] edge-tts error: {exc}, falling back to pyttsx3")
            # One-time fallback for this utterance
            if self._pyttsx3_engine is None:
                try:
                    import pyttsx3
                    self._pyttsx3_engine = pyttsx3.init()
                    self._pyttsx3_engine.setProperty("rate", 175)
                    self._pyttsx3_engine.setProperty("volume", 0.9)
                except Exception:
                    return
            self._speak_pyttsx3(text)

    # ──────── pyttsx3 fallback ────────

    def _speak_pyttsx3(self, text: str):
        try:
            self._pyttsx3_engine.say(text)
            self._pyttsx3_engine.runAndWait()
        except Exception:
            pass

    # ──────── public API ────────

    def speak(self, text: str):
        if self.enabled and text:
            self._queue.put(text)

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def stop(self):
        self._stop_flag.set()
        # Drain the queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
        # Stop MCI playback immediately
        try:
            _mci_send("stop tts_voice")
            _mci_send("close tts_voice")
        except Exception:
            pass
        # Stop pyttsx3 if active
        if self._pyttsx3_engine:
            try:
                self._pyttsx3_engine.stop()
            except Exception:
                pass

    def shutdown(self):
        self.stop()
        self._queue.put(None)
