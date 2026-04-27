"""
Audio Player Utility
====================
Plays short audio clips (music beep, welcome sound) using winsound.
"""

import threading
import os


def play_music_clip():
    """Play a pleasant music start beep in background."""
    def _play():
        try:
            import winsound
            # Play a pleasant ascending tune
            notes = [523, 659, 784, 1047]  # C5, E5, G5, C6
            for freq in notes:
                winsound.Beep(freq, 180)
            winsound.Beep(784, 300)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()


def play_welcome_sound():
    """Play a short, soft welcome jingle."""
    def _play():
        try:
            import winsound
            # Softer, shorter notes
            notes = [440, 554, 659]  # A4, C#5, E5
            for freq in notes:
                winsound.Beep(freq, 100)
        except Exception:
            pass
    threading.Thread(target=_play, daemon=True).start()
