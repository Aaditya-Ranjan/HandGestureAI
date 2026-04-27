"""
Hand Gesture AI System — Main Tkinter Application
===================================================
Two-mode UI:
  Mode 1  →  IoT Smart-Home control via hand gestures
  Mode 2  →  LLaMA AI chat via sign-language gesture input
"""

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import cv2
import time
import threading

from config import (
    CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT,
    GESTURE_COOLDOWN, GESTURE_CONFIDENCE_THRESHOLD, GESTURE_HOLD_FRAMES,
    GESTURE_NAMES, CHAT_GESTURE_WORDS, LLAMA_GESTURE_CONTEXT,
    CHAT_REALTIME,
    UI_BG, UI_BG2, UI_ACCENT, UI_HIGHLIGHT,
    UI_TEXT, UI_TEXT2, UI_GREEN, UI_RED, UI_ORANGE, UI_FONT,
)
from gesture_engine import GestureEngine
from iot_controller import IoTController
from llama_engine import LlamaEngine
from tts_engine import TTSEngine
from audio_player import play_music_clip, play_welcome_sound
from gesture_vocabulary import GestureVocabulary


class HandGestureApp:
    """Main application window."""

    def __init__(self):
        self.root = tk.Tk()
        self.mode = 1                # 1: IoT   2: Chat
        self.running = True

        # camera state
        self.cap = None
        self.cur_gesture = "none"
        self.cur_confidence = 0.0
        self.last_trigger_gesture = "none"
        self.last_trigger_time = 0.0
        self._hold_gesture = "none"
        self._hold_count = 0

        # chat buffer (mode 2)
        self.chat_buf: list[str] = []

        # stats
        self.gesture_count = 0
        self.fps_frames = 0
        self.fps_time = time.time()
        self.fps_val = 0
        self.session_start = time.time()

        self._setup_window()
        self._init_engines()
        self._build_ui()
        self._start_camera()
        # Welcome voice + sound on startup
        self.root.after(500, self._welcome)

    # ════════════════════════════════════════════════════════════
    #   WINDOW SETUP
    # ════════════════════════════════════════════════════════════

    def _setup_window(self):
        self.root.title("Hand Gesture AI System  —  Real-Time Computer Vision")
        self.root.geometry("1360x820")
        self.root.minsize(1100, 720)
        self.root.configure(bg=UI_BG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # ttk styling
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("Dark.TFrame", background=UI_BG)
        s.configure("Card.TFrame", background=UI_BG2)

    def _init_engines(self):
        self.gesture_engine = GestureEngine()
        self.iot = IoTController()
        self.llama = LlamaEngine()
        self.tts = TTSEngine()
        self.vocab = GestureVocabulary()

    # ════════════════════════════════════════════════════════════
    #   UI CONSTRUCTION
    # ════════════════════════════════════════════════════════════

    def _build_ui(self):
        self._build_header()
        self._build_footer()
        self._build_body()

    # ──────── header ────────

    def _build_header(self):
        hdr = tk.Frame(self.root, bg=UI_ACCENT, height=56)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(
            hdr, text="  HAND GESTURE AI  │  Real-Time Recognition System",
            font=(UI_FONT, 17, "bold"), fg=UI_TEXT, bg=UI_ACCENT,
        ).pack(side="left", padx=14)

        bf = tk.Frame(hdr, bg=UI_ACCENT)
        bf.pack(side="right", padx=18)

        self.btn_mode1 = tk.Button(
            bf, text="  🏠 IoT Control", font=(UI_FONT, 11, "bold"),
            bg=UI_HIGHLIGHT, fg="white", activebackground="#ff6680",
            relief="flat", padx=14, pady=3, cursor="hand2",
            command=lambda: self._switch_mode(1),
        )
        self.btn_mode1.pack(side="left", padx=4)

        self.btn_mode2 = tk.Button(
            bf, text="  🦙 LLaMA Chat", font=(UI_FONT, 11, "bold"),
            bg=UI_BG2, fg="white", activebackground="#ff6680",
            relief="flat", padx=14, pady=3, cursor="hand2",
            command=lambda: self._switch_mode(2),
        )
        self.btn_mode2.pack(side="left", padx=4)

    # ──────── body ────────

    def _build_body(self):
        body = tk.Frame(self.root, bg=UI_BG)
        body.pack(fill="both", expand=True, padx=10, pady=4)

        self._build_left_panel(body)
        self._build_right_panel(body)

    # ---- left: camera + gesture info + guide ----

    def _build_left_panel(self, parent):
        left = tk.Frame(parent, bg=UI_BG, width=480)
        left.pack(side="left", fill="both", padx=(0, 6))
        left.pack_propagate(False)

        # camera
        cam_border = tk.Frame(left, bg="#000", relief="ridge", bd=2)
        cam_border.pack(fill="x", padx=4, pady=4)
        self.cam_label = tk.Label(
            cam_border, bg="#000",
            text="Starting Camera...", fg=UI_TEXT2, font=(UI_FONT, 13),
        )
        self.cam_label.pack(padx=2, pady=2)

        # gesture readout
        gf = tk.Frame(left, bg=UI_BG2, relief="ridge", bd=1)
        gf.pack(fill="x", padx=4, pady=4)

        self.lbl_gesture = tk.Label(
            gf, text="Gesture: Waiting...",
            font=(UI_FONT, 13, "bold"), fg=UI_HIGHLIGHT, bg=UI_BG2, anchor="w",
        )
        self.lbl_gesture.pack(fill="x", padx=10, pady=(8, 2))

        self.lbl_conf = tk.Label(
            gf, text="Confidence: 0 %",
            font=(UI_FONT, 10), fg=UI_TEXT2, bg=UI_BG2, anchor="w",
        )
        self.lbl_conf.pack(fill="x", padx=10, pady=(0, 2))

        # Confidence bar canvas
        self.conf_canvas = tk.Canvas(gf, height=14, bg=UI_BG2, highlightthickness=0)
        self.conf_canvas.pack(fill="x", padx=10, pady=(0, 8))

        # gesture guide — scrollable Text widget so full content always visible
        guide = tk.LabelFrame(
            left, text="  Gesture Guide ",
            font=(UI_FONT, 10, "bold"), fg=UI_TEXT, bg=UI_BG2, relief="ridge", bd=1,
        )
        guide.pack(fill="both", expand=True, padx=4, pady=4)

        self.txt_guide = tk.Text(
            guide, font=(UI_FONT, 10), fg=UI_TEXT2, bg=UI_BG2,
            relief="flat", wrap="word", state="disabled",
            borderwidth=0, highlightthickness=0,
            padx=10, pady=6,
        )
        guide_scroll = ttk.Scrollbar(guide, command=self.txt_guide.yview)
        self.txt_guide.configure(yscrollcommand=guide_scroll.set)
        guide_scroll.pack(side="right", fill="y")
        self.txt_guide.pack(fill="both", expand=True)
        self._refresh_guide()

    # ---- right: mode panels (stacked) ----

    def _build_right_panel(self, parent):
        self.right = tk.Frame(parent, bg=UI_BG)
        self.right.pack(side="right", fill="both", expand=True, padx=(6, 0))

        self._build_iot_panel()
        self._build_chat_panel()
        self._switch_mode(1)

    # ════════════════════════════════════════════════════════════
    #   MODE 1 — IoT DASHBOARD
    # ════════════════════════════════════════════════════════════

    def _build_iot_panel(self):
        self.iot_frame = tk.Frame(self.right, bg=UI_BG)

        tk.Label(
            self.iot_frame, text="Smart Home IoT Dashboard",
            font=(UI_FONT, 14, "bold"), fg=UI_TEXT, bg=UI_BG,
        ).pack(fill="x", padx=8, pady=(4, 8))

        # device grid
        grid = tk.Frame(self.iot_frame, bg=UI_BG)
        grid.pack(fill="both", padx=4, pady=4)

        self.cards: dict[str, dict] = {}
        for i, dev in enumerate(self.iot.get_all_devices()):
            r, c = divmod(i, 3)
            card_info = self._make_device_card(grid, dev)
            card_info["frame"].grid(row=r, column=c, padx=6, pady=6, sticky="nsew")
            self.cards[dev.device_id] = card_info

        for c in range(3):
            grid.columnconfigure(c, weight=1)
        for r in range(2):
            grid.rowconfigure(r, weight=1)

        # selected device
        self.lbl_selected = tk.Label(
            self.iot_frame,
            text=f"  Selected: {self.iot.selected_device.icon} {self.iot.selected_device.name}",
            font=(UI_FONT, 10, "bold"), fg=UI_ORANGE, bg=UI_BG,
        )
        self.lbl_selected.pack(fill="x", padx=8, pady=4)

        # action log
        lf = tk.LabelFrame(
            self.iot_frame, text="  Action Log ",
            font=(UI_FONT, 10, "bold"), fg=UI_TEXT, bg=UI_BG2,
        )
        lf.pack(fill="both", expand=True, padx=4, pady=4)

        self.iot_log = tk.Text(
            lf, height=6, bg="#0d1117", fg=UI_TEXT2,
            font=(UI_FONT, 9), relief="flat", wrap="word", state="disabled",
        )
        self.iot_log.pack(fill="both", expand=True, padx=4, pady=4)

    def _make_device_card(self, parent, dev):
        f = tk.Frame(parent, bg=UI_BG2, relief="ridge", bd=1, padx=10, pady=8)
        icon = tk.Label(f, text=dev.icon, font=(UI_FONT, 26), bg=UI_BG2)
        icon.pack(pady=(4, 0))
        name = tk.Label(f, text=dev.name, font=(UI_FONT, 10, "bold"), fg=UI_TEXT, bg=UI_BG2)
        name.pack(pady=2)
        clr = UI_GREEN if dev.is_on else UI_RED
        status = tk.Label(f, text=f"● {dev.state}", font=(UI_FONT, 10), fg=clr, bg=UI_BG2)
        status.pack(pady=1)
        prop_lbl = None
        if dev.properties:
            ptxt = " | ".join(f"{k}: {v}" for k, v in dev.properties.items())
            prop_lbl = tk.Label(f, text=ptxt, font=(UI_FONT, 8), fg=UI_TEXT2, bg=UI_BG2)
            prop_lbl.pack(pady=(1, 4))
        return {"frame": f, "icon": icon, "name": name, "status": status, "prop": prop_lbl, "dev": dev}

    # ════════════════════════════════════════════════════════════
    #   MODE 2 — LLaMA CHAT
    # ════════════════════════════════════════════════════════════

    def _build_chat_panel(self):
        self.chat_frame = tk.Frame(self.right, bg=UI_BG)

        tk.Label(
            self.chat_frame, text="LLaMA AI Chat  (Gesture + Keyboard Input)",
            font=(UI_FONT, 14, "bold"), fg=UI_TEXT, bg=UI_BG,
        ).pack(fill="x", padx=8, pady=(4, 2))

        # status
        if self.llama.is_available:
            stxt = f"✅ LLaMA Connected — model: {self.llama.model}"
        else:
            stxt = "❌ LLaMA Offline — start Ollama for AI chat"
        sclr = UI_GREEN if self.llama.is_available else UI_RED
        self.lbl_llama_status = tk.Label(
            self.chat_frame, text=stxt, font=(UI_FONT, 9), fg=sclr, bg=UI_BG,
        )
        self.lbl_llama_status.pack(fill="x", padx=8)

        # ── BOTTOM SECTION (pack first so it never gets clipped) ──

        # keyboard input row — MUST be packed before messages so it stays visible
        inp = tk.Frame(self.chat_frame, bg=UI_BG2, relief="ridge", bd=1)
        inp.pack(fill="x", side="bottom", padx=4, pady=(4, 4))

        tk.Label(inp, text="⌨ Type here:", font=(UI_FONT, 10, "bold"),
                 fg=UI_TEXT, bg=UI_BG2).pack(side="left", padx=(8, 4), pady=8)

        self.chat_entry = tk.Entry(
            inp, font=(UI_FONT, 12), bg="#0d1117", fg=UI_TEXT,
            insertbackground=UI_TEXT, relief="flat", bd=0,
        )
        self.chat_entry.pack(side="left", fill="x", expand=True, padx=(4, 6), ipady=8)
        self.chat_entry.bind("<Return>", lambda _: self._send_typed())

        tk.Button(
            inp, text="  Send ▶  ", font=(UI_FONT, 11, "bold"),
            bg=UI_HIGHLIGHT, fg="white", activebackground="#ff6680",
            relief="flat", padx=12, pady=4, cursor="hand2", command=self._send_typed,
        ).pack(side="right", padx=6, pady=6)

        # gesture buffer bar
        buf = tk.Frame(self.chat_frame, bg=UI_BG2, relief="ridge", bd=1)
        buf.pack(fill="x", side="bottom", padx=4, pady=(0, 2))
        tk.Label(buf, text="Gesture Buffer:", font=(UI_FONT, 9, "bold"), fg=UI_TEXT, bg=UI_BG2).pack(
            side="left", padx=10, pady=5,
        )
        self.lbl_buf = tk.Label(
            buf, text="(make gestures to build message)",
            font=(UI_FONT, 10), fg=UI_ORANGE, bg=UI_BG2,
        )
        self.lbl_buf.pack(side="left", padx=4, pady=5, fill="x", expand=True)
        tk.Button(
            buf, text="Clear", font=(UI_FONT, 9), bg=UI_BG2, fg="white",
            relief="flat", cursor="hand2", command=self._clear_buf,
        ).pack(side="right", padx=6, pady=5)

        # vocabulary page indicator
        page_bar = tk.Frame(self.chat_frame, bg=UI_ACCENT, relief="ridge", bd=1)
        page_bar.pack(fill="x", side="bottom", padx=4, pady=(0, 2))
        self.lbl_page = tk.Label(
            page_bar,
            text=f"\ud83d\udcd6 {self.vocab.current_page_icon} {self.vocab.current_page_name}",
            font=(UI_FONT, 10, "bold"), fg=UI_ORANGE, bg=UI_ACCENT,
        )
        self.lbl_page.pack(side="left", padx=10, pady=4)
        tk.Label(
            page_bar, text="(\ud83d\udc46 Pointing = next page)",
            font=(UI_FONT, 8), fg=UI_TEXT2, bg=UI_ACCENT,
        ).pack(side="right", padx=10, pady=4)

        # ── MESSAGES AREA (expands to fill remaining space) ──

        msg_border = tk.Frame(self.chat_frame, bg="#0d1117", relief="ridge", bd=1)
        msg_border.pack(fill="both", expand=True, padx=4, pady=4)

        self.chat_text = tk.Text(
            msg_border, bg="#0d1117", fg=UI_TEXT,
            font=(UI_FONT, 10), relief="flat", wrap="word",
            state="disabled", padx=10, pady=10,
        )
        scroll = ttk.Scrollbar(msg_border, command=self.chat_text.yview)
        self.chat_text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.chat_text.pack(fill="both", expand=True)

        # text tags
        self.chat_text.tag_configure("user", foreground="#4fc3f7", font=(UI_FONT, 10, "bold"))
        self.chat_text.tag_configure("ai", foreground="#81c784", font=(UI_FONT, 10, "bold"))
        self.chat_text.tag_configure("sys", foreground=UI_TEXT2, font=(UI_FONT, 9, "italic"))

    # ════════════════════════════════════════════════════════════
    #   FOOTER
    # ════════════════════════════════════════════════════════════

    def _build_footer(self):
        ft = tk.Frame(self.root, bg=UI_ACCENT, height=48)
        ft.pack(fill="x", side="bottom")
        ft.pack_propagate(False)

        # Session timer
        self.lbl_session = tk.Label(
            ft, text="\u23f1 Session: 0:00",
            font=(UI_FONT, 9), fg=UI_ORANGE, bg=UI_ACCENT,
        )
        self.lbl_session.pack(side="left", padx=8, pady=8)

        self.lbl_stats = tk.Label(
            ft, text="FPS: 0  |  Gestures: 0",
            font=(UI_FONT, 9), fg=UI_TEXT2, bg=UI_ACCENT,
        )
        self.lbl_stats.pack(side="left", padx=18, pady=8)

        tk.Button(
            ft, text="Quit", font=(UI_FONT, 9, "bold"),
            bg=UI_RED, fg="white", relief="flat", padx=14, cursor="hand2",
            command=self._on_close,
        ).pack(side="right", padx=10, pady=8)

        tk.Button(
            ft, text="Clear", font=(UI_FONT, 9),
            bg=UI_BG2, fg="white", relief="flat", padx=10, cursor="hand2",
            command=self._clear_logs,
        ).pack(side="right", padx=4, pady=8)

    # ════════════════════════════════════════════════════════════
    #   MODE SWITCHING
    # ════════════════════════════════════════════════════════════

    def _switch_mode(self, m):
        self.mode = m
        if m == 1:
            self.chat_frame.pack_forget()
            self.iot_frame.pack(in_=self.right, fill="both", expand=True)
            self.btn_mode1.configure(bg=UI_HIGHLIGHT)
            self.btn_mode2.configure(bg=UI_BG2)
        else:
            self.iot_frame.pack_forget()
            self.chat_frame.pack(in_=self.right, fill="both", expand=True)
            self.btn_mode1.configure(bg=UI_BG2)
            self.btn_mode2.configure(bg=UI_HIGHLIGHT)
            # Give keyboard focus to chat entry
            self.chat_entry.focus_set()
        self._refresh_guide()

    def _refresh_guide(self):
        if self.mode == 1:
            txt = (
                "═══  IoT GESTURE CONTROLS  ═══\n\n"
                "👆 Pointing    →  Select Next Device\n"
                "👌 OK Sign     →  Toggle Selected Device\n"
                "3️⃣ Three       →  Toggle Selected Device\n\n"
                "👍 Thumbs Up   →  🔼 Increase Property\n"
                "                (Brightness / Speed / Temp / Vol)\n"
                "👎 Thumbs Down →  🔽 Decrease Property\n"
                "                (Brightness / Speed / Temp / Vol)\n\n"
                "✌️ Peace       →  🌀 Fan Toggle\n"
                "🤟 Rock        →  🎵 Music Toggle (+ audio)\n"
                "🤏 Pinch       →  ❄️ AC Toggle\n\n"
                "✊ Fist        →  🔴 ALL Devices OFF\n"
                "🖐️ Open Palm  →  🟢 ALL Devices ON"
            )
        else:
            txt = self.vocab.get_guide_text()
        self.txt_guide.configure(state="normal")
        self.txt_guide.delete("1.0", "end")
        self.txt_guide.insert("1.0", txt)
        self.txt_guide.configure(state="disabled")

    # ════════════════════════════════════════════════════════════
    #   CAMERA LOOP
    # ════════════════════════════════════════════════════════════

    def _start_camera(self):
        try:
            self.cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
            self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAMERA_WIDTH)
            self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAMERA_HEIGHT)
            if not self.cap.isOpened():
                self.cam_label.configure(
                    text="Camera not found!\nPlease connect a webcam.", fg=UI_RED,
                )
                return
        except Exception as exc:
            self.cam_label.configure(text=f"Camera error: {exc}", fg=UI_RED)
            return

        self._camera_tick()

    def _camera_tick(self):
        if not self.running or self.cap is None:
            return

        ok, frame = self.cap.read()
        if ok:
            frame = cv2.flip(frame, 1)  # mirror
            frame, gesture, conf, _ = self.gesture_engine.process_frame(frame)

            # update labels
            self.cur_gesture = gesture
            self.cur_confidence = conf
            gname = GESTURE_NAMES.get(gesture, gesture)
            self.lbl_gesture.configure(text=f"Gesture: {gname}")

            # Update confidence bar
            pct = int(conf * 100)
            self.lbl_conf.configure(text=f"Confidence: {pct} %")
            self.conf_canvas.delete("all")
            cw = self.conf_canvas.winfo_width()
            if cw > 1:
                fill_w = int(cw * min(conf, 1.0))
                # Color based on confidence level
                if conf >= 0.8:
                    color = UI_GREEN
                elif conf >= 0.6:
                    color = UI_ORANGE
                else:
                    color = UI_RED
                self.conf_canvas.create_rectangle(0, 0, cw, 14, fill="#333", outline="")
                if fill_w > 0:
                    self.conf_canvas.create_rectangle(0, 0, fill_w, 14, fill=color, outline="")

            # trigger action (with hold-frame + cooldown)
            if gesture != "none" and conf >= GESTURE_CONFIDENCE_THRESHOLD:
                # Count consecutive frames of the same gesture
                if gesture == self._hold_gesture:
                    self._hold_count += 1
                else:
                    self._hold_gesture = gesture
                    self._hold_count = 1

                # Only trigger if gesture held stable for N frames AND cooldown passed
                if self._hold_count >= GESTURE_HOLD_FRAMES:
                    now = time.time()
                    if gesture != self.last_trigger_gesture or now - self.last_trigger_time > GESTURE_COOLDOWN:
                        self._on_gesture(gesture)
                        self.last_trigger_gesture = gesture
                        self.last_trigger_time = now
                        self.gesture_count += 1
                        self._hold_count = 0  # reset after trigger
            else:
                self._hold_gesture = "none"
                self._hold_count = 0

            # display frame
            disp_w = 380
            h, w = frame.shape[:2]
            disp_h = int(h * disp_w / w)
            small = cv2.resize(frame, (disp_w, disp_h))
            img = Image.fromarray(cv2.cvtColor(small, cv2.COLOR_BGR2RGB))
            imgtk = ImageTk.PhotoImage(image=img)
            self.cam_label.configure(image=imgtk, text="")
            self.cam_label.image = imgtk  # prevent GC

            # Update session timer
            session_secs = int(time.time() - self.session_start)
            mins, secs = divmod(session_secs, 60)
            self.lbl_session.configure(text=f"\u23f1 Session: {mins}:{secs:02d}")

            # fps
            self.fps_frames += 1
            elapsed = time.time() - self.fps_time
            if elapsed >= 1.0:
                self.fps_val = self.fps_frames / elapsed
                self.fps_frames = 0
                self.fps_time = time.time()
                # Build mini stats from gesture engine
                top_gestures = sorted(
                    self.gesture_engine.gesture_stats.items(),
                    key=lambda x: x[1], reverse=True
                )[:3]
                stats_parts = [f"FPS: {self.fps_val:.0f}", f"Gestures: {self.gesture_count}"]
                if top_gestures:
                    top_str = "  |  Top: " + ", ".join(
                        f"{GESTURE_NAMES.get(g, g).split(' ')[0]} {c}" for g, c in top_gestures
                    )
                    stats_parts.append(top_str)
                self.lbl_stats.configure(text="  |  ".join(stats_parts[:2]) + (top_str if top_gestures else ""))

        self.root.after(30, self._camera_tick)

    # ════════════════════════════════════════════════════════════
    #   GESTURE DISPATCH
    # ════════════════════════════════════════════════════════════

    def _on_gesture(self, gesture):
        if self.mode == 1:
            self._iot_gesture(gesture)
        else:
            self._chat_gesture(gesture)

    # ──── IoT ────

    def _iot_gesture(self, gesture):
        result = self.iot.execute_gesture(gesture)
        if result:
            self._refresh_cards()
            sel = self.iot.selected_device
            self.lbl_selected.configure(text=f"  Selected: {sel.icon} {sel.name}")
            self._append_iot_log(result["desc"])
            # Play music jingle when music player turns ON
            if result.get("music_on"):
                play_music_clip()

    def _refresh_cards(self):
        sel_id = self.iot.device_order[self.iot.selected_index]
        for did, ci in self.cards.items():
            dev = self.iot.devices[did]
            # status color
            clr = UI_GREEN if dev.is_on else UI_RED
            ci["status"].configure(text=f"● {dev.state}", fg=clr)
            # card bg based on on/off
            bg = "#1a3a2a" if dev.is_on else UI_BG2
            ci["frame"].configure(bg=bg)
            for child in ci["frame"].winfo_children():
                try:
                    child.configure(bg=bg)
                except tk.TclError:
                    pass
            # selection border
            ci["frame"].configure(relief="solid" if did == sel_id else "ridge", bd=2 if did == sel_id else 1)
            # properties
            if ci["prop"] and dev.properties:
                ci["prop"].configure(text=" | ".join(f"{k}: {v}" for k, v in dev.properties.items()))

    def _append_iot_log(self, text):
        self.iot_log.configure(state="normal")
        self.iot_log.insert("end", f"[{time.strftime('%H:%M:%S')}]  {text}\n")
        self.iot_log.configure(state="disabled")
        self.iot_log.see("end")

    # ──── Chat ────

    def _chat_gesture(self, gesture):
        # Pinky → delete last word/letter (undo)
        if gesture == "pinky":
            removed = self.vocab.undo_last()
            if removed:
                display = self.vocab.get_buffer_display()
                self.lbl_buf.configure(text=display or "(make gestures to build message)")
                self._chat_append("sys", f"  ⬅️ Removed: \"{removed}\"")
            else:
                self._chat_append("sys", "  (buffer empty)")
            return

        # Pointing → next vocabulary page
        if gesture == "pointing":
            page_name = self.vocab.next_page()
            self._refresh_guide()
            self.lbl_page.configure(
                text=f"📖 {self.vocab.current_page_icon} {page_name}"
            )
            return

        # ── Spell page: letters accumulate into a word ──
        if self.vocab.is_spell_page:
            if gesture == "ok_sign":
                # Finish current word being spelled
                word = self.vocab.finish_spelling()
                if word:
                    self._chat_append("sys", f"  📝 Spelled word: \"{word}\"")
                    pass
                display = self.vocab.get_buffer_display()
                self.lbl_buf.configure(text=display or "(spell letters → 👌 to finish word)")
                return
            # Add letter
            letter, _ = self.vocab.translate(gesture)
            if letter:
                self.vocab.add_letter(letter)
                display = self.vocab.get_buffer_display()
                self.lbl_buf.configure(text=display)
            return

        # ── Phrase page ──
        if gesture == "ok_sign":
            # Finish any pending spelling first, then send
            self.vocab.finish_spelling()
            self._send_vocab_buffer()
            return

        # Translate gesture → word via vocabulary
        word, is_combo = self.vocab.translate(gesture)
        if not word:
            return

        if is_combo:
            self._chat_append("sys", f"  🔗 Combo detected!")
            self._send_to_llama(word, gesture)
            return

        if CHAT_REALTIME:
            # Real-time: each gesture sends immediately
            self._send_to_llama(word, gesture)
        else:
            # Buffer mode: accumulate words into a sentence
            self.vocab.add_word(word)
            display = self.vocab.get_buffer_display()
            self.lbl_buf.configure(text=display)
            self._chat_append("sys", f"  + \"{word}\"  (👌 to send)")

    def _send_vocab_buffer(self):
        sentence = self.vocab.get_sentence()
        if not sentence:
            return
        self.vocab.clear_sentence()
        self.lbl_buf.configure(text="(make gestures to build message)")
        self._send_to_llama(sentence, None)

    def _send_typed(self):
        text = self.chat_entry.get().strip()
        if text:
            self.chat_entry.delete(0, "end")
            self._send_to_llama(text)
        elif self.vocab.buffer_len > 0:
            self._send_vocab_buffer()

    def _send_to_llama(self, message, gesture_ctx=None):
        self._chat_append("user", f" You:  {message}")
        # Insert a "Thinking..." marker
        self.chat_text.configure(state="normal")
        self.chat_text.insert("end", "  ⏳ Thinking...\n", "sys")
        self.chat_text.configure(state="disabled")
        self.chat_text.see("end")

        # Use a shared result holder + polling for reliable thread→UI delivery
        self._llama_result = None
        self._thinking_start = time.time()

        def on_reply(reply):
            self._llama_result = reply

        self.llama.chat_async(message, gesture_ctx, on_reply)
        self._poll_llama_reply()

    def _poll_llama_reply(self):
        """Poll every 500ms until LLaMA reply arrives, update timer."""
        if self._llama_result is not None:
            # Reply arrived — show it
            self._show_reply(self._llama_result)
            self._llama_result = None
            return

        # Update thinking timer
        elapsed = int(time.time() - self._thinking_start)
        self.chat_text.configure(state="normal")
        pos = self.chat_text.search("⏳ Thinking", "1.0", stopindex="end", backwards=True)
        if pos:
            line_num = pos.split(".")[0]
            self.chat_text.delete(f"{line_num}.0", f"{int(line_num) + 1}.0")
            self.chat_text.insert(f"{line_num}.0", f"  ⏳ Thinking... ({elapsed}s)\n", "sys")
        self.chat_text.configure(state="disabled")
        self.chat_text.see("end")

        # Poll again in 500ms
        self.root.after(500, self._poll_llama_reply)

    def _chat_append(self, tag, text):
        self.chat_text.configure(state="normal")
        self.chat_text.insert("end", text + "\n", tag)
        self.chat_text.configure(state="disabled")
        self.chat_text.see("end")

    def _show_reply(self, reply):
        """Replace the last 'Thinking...' line with the AI reply."""
        self.chat_text.configure(state="normal")
        # Search for the timer line — it may say "Thinking... (15s)" etc.
        pos = self.chat_text.search("⏳ Thinking", "1.0", stopindex="end", backwards=True)
        if pos:
            line_num = pos.split(".")[0]
            self.chat_text.delete(f"{line_num}.0", f"{int(line_num) + 1}.0")
        self.chat_text.insert("end", f" 🤖 AI:  {reply}\n\n", "ai")
        self.chat_text.configure(state="disabled")
        self.chat_text.see("end")

    def _clear_buf(self):
        self.chat_buf.clear()
        self.vocab.clear_sentence()
        self.lbl_buf.configure(text="(make gestures to build message)")

    # ════════════════════════════════════════════════════════════
    #   FOOTER ACTIONS
    # ════════════════════════════════════════════════════════════

    def _toggle_tts(self):
        on = self.tts.toggle()
        self.btn_tts.configure(
            text=f"TTS: {'ON' if on else 'OFF'}",
            bg=UI_GREEN if on else "#555",
        )

    def _clear_logs(self):
        if self.mode == 1:
            self.iot_log.configure(state="normal")
            self.iot_log.delete("1.0", "end")
            self.iot_log.configure(state="disabled")
        else:
            self.chat_text.configure(state="normal")
            self.chat_text.delete("1.0", "end")
            self.chat_text.configure(state="disabled")
            self.llama.clear_history()
            self._clear_buf()
            self.chat_entry.delete(0, "end")
            self.chat_entry.focus_set()

    # ════════════════════════════════════════════════════════════
    #   CLEANUP
    # ════════════════════════════════════════════════════════════

    def _on_close(self):
        self.running = False
        if self.cap:
            self.cap.release()
        self.gesture_engine.release()
        self.tts.shutdown()
        self.root.destroy()

    # ════════════════════════════════════════════════════════════
    #   RUN
    # ════════════════════════════════════════════════════════════

    def run(self):
        # welcome message in chat
        model = self.llama.model if self.llama.is_available else "offline"
        self._chat_append(
            "sys",
            f"  Welcome! LLaMA model: {model}\n"
            "     Use hand gestures or type to chat with AI.\n"
            "     👆 Pointing = switch vocabulary page\n"
            "     Each gesture maps to a word → sent to LLaMA!",
        )
        self.root.mainloop()

    # \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
    #   WELCOME
    # \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550

    def _welcome(self):
        """App startup."""
        pass
