"""
LLaMA Chat Engine via Ollama
=============================
Sends user messages to a local LLaMA model running on Ollama.
Falls back to canned responses when Ollama is unreachable.
"""

import threading
import time
import requests
import traceback

from config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT, LLAMA_GESTURE_CONTEXT


class LlamaEngine:
    """Thread-safe wrapper around the Ollama chat API."""

    SYSTEM_PROMPT = (
        "You are a helpful, knowledgeable AI assistant. "
        "Give clear, complete, and well-structured answers. Be friendly and informative."
    )

    def __init__(self):
        self.base_url = OLLAMA_BASE_URL
        self.model = OLLAMA_MODEL
        self.history: list[dict] = []
        self.is_available = False
        self._busy = False
        self._check_availability()

    # ──────────────── availability ────────────────

    def _check_availability(self):
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                models = resp.json().get("models", [])
                names = [m["name"] for m in models]
                print(f"[LLaMA] Ollama models found: {names}")
                # Try exact match first
                if any(self.model in n for n in names):
                    # Use the full name including tag
                    for n in names:
                        if self.model in n:
                            self.model = n
                            break
                    self.is_available = True
                    print(f"[LLaMA] Using model: {self.model}")
                # Prefer tinyllama for speed if available
                elif any("tinyllama" in n for n in names):
                    for n in names:
                        if "tinyllama" in n:
                            self.model = n
                            break
                    self.is_available = True
                    print(f"[LLaMA] Using fast model: {self.model}")
                elif names:
                    self.model = names[0]
                    self.is_available = True
                    print(f"[LLaMA] Fallback model: {self.model}")
                else:
                    print("[LLaMA] No models installed in Ollama")
        except Exception as exc:
            print(f"[LLaMA] Ollama not reachable: {exc}")

    # ──────────────── chat ────────────────

    def chat(self, user_message: str, gesture_ctx: str | None = None, callback=None) -> str:
        """
        Send message to LLaMA, get response.
        callback(reply_str) is called from this thread when done.
        """
        # Prevent overlapping requests
        if self._busy:
            msg = "(processing previous message...)"
            if callback:
                callback(msg)
            return msg

        if not self.is_available:
            fb = self._fallback(user_message, gesture_ctx)
            if callback:
                callback(fb)
            return fb

        self._busy = True
        try:
            full_msg = user_message
            # Skip gesture context hints — they confuse smaller models

            self.history.append({"role": "user", "content": full_msg})
            # Keep history very short for fast responses
            if len(self.history) > 6:
                self.history = self.history[-6:]

            messages = [{"role": "system", "content": self.SYSTEM_PROMPT}] + self.history

            print(f"[LLaMA] Sending to {self.model}: {full_msg[:80]}...")
            start = time.time()

            resp = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": 0.7,
                        "num_predict": 200,
                        "num_ctx": 2048,
                        "top_p": 0.9,
                    },
                },
                timeout=OLLAMA_TIMEOUT,
            )

            elapsed = time.time() - start
            print(f"[LLaMA] Response in {elapsed:.1f}s — status {resp.status_code}")

            if resp.status_code == 200:
                data = resp.json()
                text = data.get("message", {}).get("content", "").strip()
                if not text:
                    text = "(empty response from model)"
                self.history.append({"role": "assistant", "content": text})
                print(f"[LLaMA] Reply: {text[:100]}...")
                if callback:
                    callback(text)
                return text
            else:
                err = f"[Error {resp.status_code}] {resp.text[:100]}"
                print(f"[LLaMA] {err}")
                if callback:
                    callback(err)
                return err

        except requests.exceptions.Timeout:
            msg = "Response timed out — LLaMA is taking too long. Try again."
            print(f"[LLaMA] Timeout")
            if callback:
                callback(msg)
            return msg
        except Exception as exc:
            msg = f"Error: {exc}"
            print(f"[LLaMA] Exception: {traceback.format_exc()}")
            if callback:
                callback(msg)
            return msg
        finally:
            self._busy = False

    def chat_async(self, user_message, gesture_ctx=None, callback=None):
        """Fire-and-forget threaded chat."""
        t = threading.Thread(
            target=self.chat,
            args=(user_message, gesture_ctx, callback),
            daemon=True,
        )
        t.start()
        return t

    # ──────────────── history ────────────────

    def clear_history(self):
        self.history.clear()

    # ──────────────── fallback ────────────────

    @staticmethod
    def _fallback(message, gesture):
        RESPONSES = {
            "thumbs_up":   "I see you agree! 👍  (LLaMA offline — start Ollama for AI chat)",
            "thumbs_down": "Got it, you disagree. 👎  (LLaMA offline)",
            "peace":       "Peace! ✌️ I'll keep it simple.  (LLaMA offline)",
            "fist":        "Understood! ✊  (LLaMA offline)",
            "open_palm":   "Hello there! 👋  (LLaMA offline)",
            "pointing":    "Let me elaborate… 👆  (LLaMA offline)",
            "ok_sign":     "OK, confirmed! 👌  (LLaMA offline)",
            "rock":        "🤟 Rock on!  (LLaMA offline)",
            "pinch":       "Brief answer: Yes!  (LLaMA offline)",
            "three":       "Thank you! 🙏  (LLaMA offline)",
        }
        if gesture and gesture in RESPONSES:
            return RESPONSES[gesture]
        return f"Received: '{message}'  ⚠️ Ollama not running — start it with: ollama serve"
