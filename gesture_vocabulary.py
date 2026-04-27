"""
Gesture → Word / Sentence Translation System
==============================================
Maps hand gestures to words, supports multiple vocabulary pages,
gesture combos (two gestures in quick succession), and a sentence
builder that accumulates words before sending to LLaMA.
"""

import time


class GestureVocabulary:
    """Multi-page gesture → word translator with combo support."""

    # ── Vocabulary Pages (user cycles with 'pointing' gesture) ──
    PAGES = [
        {
            "name": "Greetings & Basics",
            "icon": "👋",
            "mapping": {
                "open_palm":   "Hello",
                "thumbs_up":   "Yes",
                "thumbs_down": "No",
                "peace":       "Please",
                "three":       "Thank you",
                "rock":        "Sorry",
                "pinch":       "Help me",
            },
        },
        {
            "name": "Questions",
            "icon": "❓",
            "mapping": {
                "open_palm":   "What is",
                "thumbs_up":   "How to",
                "thumbs_down": "Why",
                "peace":       "Can you",
                "three":       "Where is",
                "rock":        "Who is",
                "pinch":       "When",
            },
        },
        {
            "name": "Actions & Requests",
            "icon": "🎯",
            "mapping": {
                "open_palm":   "I want",
                "thumbs_up":   "I like",
                "thumbs_down": "I don't like",
                "peace":       "Tell me about",
                "three":       "Show me",
                "rock":        "Translate to Hindi",
                "pinch":       "Explain",
            },
        },
        {
            "name": "Feelings & Responses",
            "icon": "💬",
            "mapping": {
                "open_palm":   "I understand",
                "thumbs_up":   "I agree",
                "thumbs_down": "I disagree",
                "peace":       "Maybe",
                "three":       "That's great",
                "rock":        "Interesting",
                "pinch":       "Okay",
            },
        },
        {
            "name": "Topics",
            "icon": "📚",
            "mapping": {
                "open_palm":   "technology",
                "thumbs_up":   "science",
                "thumbs_down": "history",
                "peace":       "music",
                "three":       "sports",
                "rock":        "movies",
                "pinch":       "food",
            },
        },
        # ── Letter-spelling pages for custom words ──
        {
            "name": "Letters A-G",
            "icon": "🔤",
            "mapping": {
                "open_palm":   "A",
                "thumbs_up":   "B",
                "thumbs_down": "C",
                "peace":       "D",
                "three":       "E",
                "rock":        "F",
                "pinch":       "G",
            },
            "spell": True,
        },
        {
            "name": "Letters H-N",
            "icon": "🔤",
            "mapping": {
                "open_palm":   "H",
                "thumbs_up":   "I",
                "thumbs_down": "J",
                "peace":       "K",
                "three":       "L",
                "rock":        "M",
                "pinch":       "N",
            },
            "spell": True,
        },
        {
            "name": "Letters O-U",
            "icon": "🔤",
            "mapping": {
                "open_palm":   "O",
                "thumbs_up":   "P",
                "thumbs_down": "Q",
                "peace":       "R",
                "three":       "S",
                "rock":        "T",
                "pinch":       "U",
            },
            "spell": True,
        },
        {
            "name": "Letters V-Z + Space",
            "icon": "🔤",
            "mapping": {
                "open_palm":   "V",
                "thumbs_up":   "W",
                "thumbs_down": "X",
                "peace":       "Y",
                "three":       "Z",
                "rock":        " ",
                "pinch":       ".",
            },
            "spell": True,
        },
    ]

    GESTURE_ICONS = {
        "open_palm":   "🖐️",
        "thumbs_up":   "👍",
        "thumbs_down": "👎",
        "peace":       "✌️",
        "three":       "3️⃣",
        "rock":        "🤟",
        "pinch":       "🤏",
        "pinky":       "🤙",
        "pointing":    "👆",
        "ok_sign":     "👌",
        "fist":        "✊",
    }

    # ── Quick combos: two gestures within the combo window ──
    COMBOS = {
        ("open_palm", "thumbs_up"):   "Hello! How are you?",
        ("open_palm", "thumbs_down"): "Goodbye",
        ("thumbs_up", "thumbs_up"):   "Absolutely yes!",
        ("thumbs_down", "thumbs_down"): "Absolutely not!",
        ("peace", "peace"):           "Please explain in detail",
        ("rock", "open_palm"):        "Translate to Hindi please",
        ("pinch", "thumbs_up"):       "Give me a quick summary",
        ("three", "open_palm"):       "Thank you so much, goodbye!",
        ("open_palm", "peace"):       "Hello, can you help me?",
        ("thumbs_up", "rock"):        "Yes, that's amazing!",
    }

    COMBO_WINDOW = 1.0  # seconds — two gestures within this = combo

    def __init__(self):
        self.current_page = 0
        self.sentence_parts: list[str] = []  # word-level buffer
        self._spell_buf: list[str] = []       # letter-level spelling buffer
        self._prev_gesture: str | None = None
        self._prev_time: float = 0.0

    # ────────── page navigation ──────────

    @property
    def page_count(self):
        return len(self.PAGES)

    def next_page(self) -> str:
        """Cycle to next vocabulary page. Returns page name."""
        self.current_page = (self.current_page + 1) % self.page_count
        return self.current_page_name

    @property
    def current_page_name(self) -> str:
        return self.PAGES[self.current_page]["name"]

    @property
    def current_page_icon(self) -> str:
        return self.PAGES[self.current_page]["icon"]

    @property
    def is_spell_page(self) -> bool:
        return self.PAGES[self.current_page].get("spell", False)

    @property
    def current_mapping(self) -> dict[str, str]:
        return self.PAGES[self.current_page]["mapping"]

    # ────────── translation ──────────

    def translate(self, gesture: str) -> tuple[str | None, bool]:
        """
        Translate a gesture into a word / phrase / letter.

        Returns (word_or_phrase, is_combo).
        Returns (None, False) if the gesture has no mapping on this page.
        """
        now = time.time()

        # Skip combos on spell pages — letters need to repeat freely
        if not self.is_spell_page:
            if self._prev_gesture and (now - self._prev_time) < self.COMBO_WINDOW:
                key = (self._prev_gesture, gesture)
                if key in self.COMBOS:
                    self._prev_gesture = None
                    return self.COMBOS[key], True

        # Normal single-gesture lookup
        word = self.current_mapping.get(gesture)
        self._prev_gesture = gesture
        self._prev_time = now
        return word, False

    # ────────── sentence buffer ──────────

    def add_word(self, word: str):
        self.sentence_parts.append(word)

    def add_letter(self, letter: str):
        """Append a single letter to the spelling buffer."""
        self._spell_buf.append(letter)

    def finish_spelling(self) -> str | None:
        """Convert spelling buffer into a word and add to sentence. Returns the word or None."""
        if not self._spell_buf:
            return None
        word = "".join(self._spell_buf).strip()
        self._spell_buf.clear()
        if word:
            self.sentence_parts.append(word)
        return word

    @property
    def spelling_display(self) -> str:
        """Current letters being spelled."""
        return "".join(self._spell_buf)

    def get_sentence(self) -> str:
        """Join accumulated words into a natural sentence."""
        if not self.sentence_parts:
            return ""
        # Join intelligently
        sentence = " ".join(self.sentence_parts)
        # Capitalize first letter
        sentence = sentence[0].upper() + sentence[1:]
        # Ensure it ends with punctuation
        if sentence and sentence[-1] not in ".!?":
            sentence += "."
        return sentence

    def get_buffer_display(self) -> str:
        """Short display string for the gesture buffer bar."""
        parts = []
        if self.sentence_parts:
            parts.append(" ".join(self.sentence_parts))
        if self._spell_buf:
            parts.append(f"[{"".join(self._spell_buf)}]")
        return " → ".join(parts) if parts else ""

    def clear_sentence(self):
        self.sentence_parts.clear()
        self._spell_buf.clear()

    def undo_last(self) -> str | None:
        """Remove the last added item. Returns what was removed, or None."""
        if self._spell_buf:
            removed = self._spell_buf.pop()
            return removed
        if self.sentence_parts:
            removed = self.sentence_parts.pop()
            return removed
        return None

    @property
    def buffer_len(self) -> int:
        return len(self.sentence_parts)

    # ────────── guide text ──────────

    def get_guide_text(self) -> str:
        """Build the guide text for the current vocabulary page."""
        p = self.PAGES[self.current_page]
        is_spell = p.get("spell", False)
        lines: list[str] = []
        lines.append(f"═══  SIGN LANGUAGE → LLaMA CHAT  ═══\n")
        lines.append(
            f"📖 Page {self.current_page + 1}/{self.page_count}:"
            f"  {p['icon']} {p['name']}\n"
        )

        for gesture, word in p["mapping"].items():
            icon = self.GESTURE_ICONS.get(gesture, "•")
            g_label = gesture.replace("_", " ").title()
            if is_spell:
                display = repr(word) if word == " " else f"\"{word}\""
                lines.append(f"  {icon}  {g_label:16s} →  {display}")
            else:
                lines.append(f"  {icon}  {g_label:16s} →  \"{word}\"")

        lines.append("")
        lines.append(f"  👆  Pointing          →  📖 Next Page")
        lines.append(f"  🤙  Pinky             →  ⬅️  DELETE Last Word")
        if is_spell:
            lines.append(f"  👌  OK Sign           →  ✅ Finish Word → add to sentence")
            lines.append(f"  🗑️  Use Clear button   →  Clear All\n")
            lines.append(f"💡 Spell letters, 🤙 = backspace, 👌 = done.")
        else:
            lines.append(f"  👌  OK Sign           →  ➡️  SEND Sentence")
            lines.append(f"  🗑️  Use Clear button   →  Clear All\n")
            lines.append(f"🔗 Combo: Two fast gestures = special phrase!")
            lines.append(f"   e.g.  🖐️+👍 = \"Hello! How are you?\"")
        lines.append(f"\n⌨️  You can also type messages below!")
        return "\n".join(lines)
