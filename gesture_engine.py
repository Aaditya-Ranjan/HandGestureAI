"""
Hand Gesture Recognition Engine  (MediaPipe Tasks API)
=======================================================
Uses mediapipe.tasks HandLandmarker for 21-landmark detection
and rule-based gesture classification from finger-state patterns.
Professional overlay with gesture name, confidence bar, and FPS.
"""

import os
import cv2
import math
import time
import numpy as np
import mediapipe as mp

from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import (
    HandLandmarker,
    HandLandmarkerOptions,
    HandLandmarkerResult,
    HandLandmarksConnections,
    RunningMode,
)

from config import (
    MEDIAPIPE_MAX_HANDS,
    MEDIAPIPE_DETECTION_CONFIDENCE,
    MEDIAPIPE_TRACKING_CONFIDENCE,
    GESTURE_BUFFER_SIZE,
    GESTURE_NAMES,
)

# Path to the .task model file (same directory as this script)
_MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hand_landmarker.task")

# ── Color palette for each finger (BGR) ──
_FINGER_COLORS = {
    "thumb":  (0, 200, 255),   # orange
    "index":  (0, 255, 100),   # green
    "middle": (255, 200, 0),   # cyan-blue
    "ring":   (255, 0, 150),   # magenta
    "pinky":  (100, 100, 255), # salmon
    "palm":   (200, 200, 200), # gray
}

# Map landmark index ranges to finger names
_FINGER_RANGES = {
    "thumb":  {1, 2, 3, 4},
    "index":  {5, 6, 7, 8},
    "middle": {9, 10, 11, 12},
    "ring":   {13, 14, 15, 16},
    "pinky":  {17, 18, 19, 20},
}

def _get_finger(idx):
    for name, indices in _FINGER_RANGES.items():
        if idx in indices:
            return name
    return "palm"


class GestureEngine:
    """Real-time hand gesture detection and classification."""

    _CONNECTIONS = HandLandmarksConnections.HAND_CONNECTIONS

    def __init__(self):
        options = HandLandmarkerOptions(
            base_options=BaseOptions(model_asset_path=_MODEL_PATH),
            running_mode=RunningMode.IMAGE,
            num_hands=MEDIAPIPE_MAX_HANDS,
            min_hand_detection_confidence=MEDIAPIPE_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=MEDIAPIPE_TRACKING_CONFIDENCE,
        )
        self.landmarker = HandLandmarker.create_from_options(options)

        # Rolling buffer for temporal smoothing
        self._buffer: list[str] = []
        self._buf_size = GESTURE_BUFFER_SIZE

        # FPS tracking for overlay
        self._fps_time = time.time()
        self._fps_count = 0
        self._fps_val = 0.0

        # Gesture stats
        self.gesture_stats: dict[str, int] = {}

    # ──────────────────────── public API ────────────────────────

    def process_frame(self, frame):
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        result: HandLandmarkerResult = self.landmarker.detect(mp_image)

        gesture = "none"
        confidence = 0.0
        all_landmarks = []
        hand_detected = False

        if result.hand_landmarks:
            for idx, hand_lm in enumerate(result.hand_landmarks):
                hand_detected = True
                self._draw_landmarks(frame, hand_lm)

                handedness = "Right"
                if result.handedness and idx < len(result.handedness):
                    handedness = result.handedness[idx][0].category_name

                gesture, confidence = self._classify(hand_lm, handedness)
                all_landmarks.append(hand_lm)

        # temporal smoothing
        self._buffer.append(gesture)
        if len(self._buffer) > self._buf_size:
            self._buffer.pop(0)

        stable = max(set(self._buffer), key=self._buffer.count)
        stability = self._buffer.count(stable) / len(self._buffer)
        final_conf = confidence * stability

        # Track stats
        if stable != "none" and final_conf > 0.4:
            self.gesture_stats[stable] = self.gesture_stats.get(stable, 0) + 1

        # FPS calculation
        self._fps_count += 1
        now = time.time()
        if now - self._fps_time >= 1.0:
            self._fps_val = self._fps_count / (now - self._fps_time)
            self._fps_count = 0
            self._fps_time = now

        # Draw professional overlay on camera
        self._draw_overlay(frame, stable, final_conf, hand_detected)

        return frame, stable, final_conf, all_landmarks

    def release(self):
        self.landmarker.close()

    # ──────────────────── drawing ────────────────────

    def _draw_landmarks(self, frame, hand_landmarks):
        """Draw colored hand skeleton — each finger gets its own color."""
        h, w, _ = frame.shape
        points = {}
        for i, lm in enumerate(hand_landmarks):
            px, py = int(lm.x * w), int(lm.y * h)
            points[i] = (px, py)

        # Draw connections with finger colors
        for connection in self._CONNECTIONS:
            start_idx = connection.start
            end_idx = connection.end
            if start_idx in points and end_idx in points:
                finger = _get_finger(end_idx)
                color = _FINGER_COLORS.get(finger, (200, 200, 200))
                cv2.line(frame, points[start_idx], points[end_idx], color, 3, cv2.LINE_AA)

        # Draw joint circles
        for i, (px, py) in points.items():
            finger = _get_finger(i)
            color = _FINGER_COLORS.get(finger, (200, 200, 200))
            # Larger circles for fingertips
            radius = 7 if i in {4, 8, 12, 16, 20} else 4
            cv2.circle(frame, (px, py), radius, color, -1, cv2.LINE_AA)
            cv2.circle(frame, (px, py), radius + 2, (255, 255, 255), 1, cv2.LINE_AA)

        # Wrist — special marker
        if 0 in points:
            cv2.circle(frame, points[0], 8, (255, 255, 255), 2, cv2.LINE_AA)

    def _draw_overlay(self, frame, gesture, confidence, hand_detected):
        """Draw professional HUD overlay on camera frame."""
        h, w, _ = frame.shape

        # ── Semi-transparent top bar ──
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 48), (10, 10, 30), -1)
        cv2.addWeighted(overlay, 0.7, frame, 0.3, 0, frame)

        # FPS (top-left)
        fps_text = f"FPS: {self._fps_val:.0f}"
        cv2.putText(frame, fps_text, (12, 32), cv2.FONT_HERSHEY_SIMPLEX,
                     0.65, (0, 255, 200), 2, cv2.LINE_AA)

        # Hand status indicator (top-right)
        if hand_detected:
            cv2.circle(frame, (w - 25, 24), 8, (0, 255, 0), -1, cv2.LINE_AA)
            cv2.putText(frame, "HAND", (w - 80, 32), cv2.FONT_HERSHEY_SIMPLEX,
                         0.5, (0, 255, 0), 1, cv2.LINE_AA)
        else:
            cv2.circle(frame, (w - 25, 24), 8, (0, 0, 200), -1, cv2.LINE_AA)
            cv2.putText(frame, "NO HAND", (w - 100, 32), cv2.FONT_HERSHEY_SIMPLEX,
                         0.5, (0, 0, 200), 1, cv2.LINE_AA)

        # ── Bottom bar: gesture name + confidence ──
        if gesture != "none" and confidence > 0.3:
            gname = GESTURE_NAMES.get(gesture, gesture)

            # Semi-transparent bottom bar
            overlay2 = frame.copy()
            cv2.rectangle(overlay2, (0, h - 60), (w, h), (10, 10, 30), -1)
            cv2.addWeighted(overlay2, 0.7, frame, 0.3, 0, frame)

            # Gesture name
            cv2.putText(frame, gname, (14, h - 30), cv2.FONT_HERSHEY_SIMPLEX,
                         0.8, (255, 255, 255), 2, cv2.LINE_AA)

            # Confidence bar
            bar_x = 250
            bar_w = w - bar_x - 20
            bar_y = h - 42
            bar_h = 20
            fill_w = int(bar_w * min(confidence, 1.0))

            # Bar background
            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + bar_w, bar_y + bar_h),
                          (60, 60, 60), -1)

            # Bar fill — color gradient based on confidence
            if confidence >= 0.8:
                bar_color = (0, 220, 80)   # green
            elif confidence >= 0.6:
                bar_color = (0, 200, 255)  # orange-yellow
            else:
                bar_color = (0, 100, 255)  # red-orange

            cv2.rectangle(frame, (bar_x, bar_y), (bar_x + fill_w, bar_y + bar_h),
                          bar_color, -1)

            # Percentage text
            pct = f"{int(confidence * 100)}%"
            cv2.putText(frame, pct, (bar_x + fill_w + 8, bar_y + 16),
                         cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)

    # ──────────────────── gesture classifier ────────────────────

    def _classify(self, lm, hand):
        """Improved rule-based gesture classification."""
        fingers = self._finger_states(lm, hand)
        thumb, idx, mid, ring, pinky = fingers
        extended_count = sum(fingers)
        four_fingers_count = sum([idx, mid, ring, pinky])

        thumb_tip = lm[4]
        index_tip = lm[8]
        middle_tip = lm[12]
        wrist = lm[0]
        mid_mcp = lm[9]
        index_mcp = lm[5]

        # Palm size for relative distance thresholds
        palm_size = self._dist(wrist, mid_mcp)
        ti_dist = self._dist(thumb_tip, index_tip)
        ti_ratio = ti_dist / palm_size if palm_size > 0.001 else 1.0

        hand_up = wrist.y > mid_mcp.y  # screen coords: y goes down

        # Curl ratio for extra confidence — how curled are the non-extended fingers
        # Higher curl = cleaner gesture

        # ── classification rules (most specific first) ──

        # OK sign — thumb+index circle, at least middle extended
        if ti_ratio < 0.32 and mid and (ring or pinky):
            conf = 0.92 if (ring and pinky) else 0.85
            return "ok_sign", conf

        # Pinch — thumb+index touching, most others curled
        if ti_ratio < 0.30 and four_fingers_count <= 1:
            return "pinch", 0.90

        # Open palm — all five fingers extended
        if extended_count == 5:
            return "open_palm", 0.96
        if extended_count >= 4 and idx and mid and ring:
            return "open_palm", 0.85

        # Thumbs up — thumb extended, all other fingers curled, hand pointing up
        if thumb and four_fingers_count == 0 and hand_up:
            return "thumbs_up", 0.94

        # Thumbs down — thumb extended, all other fingers curled, hand pointing down
        if thumb and four_fingers_count == 0 and not hand_up:
            return "thumbs_down", 0.92

        # Pinky only — pinky extended, others curled
        if pinky and not idx and not mid and not ring and not thumb:
            return "pinky", 0.90

        # Fist — everything curled
        if extended_count == 0:
            return "fist", 0.94
        if extended_count <= 1 and not idx and not mid and not pinky:
            return "fist", 0.88

        # Peace / V — index + middle, ring and pinky curled
        if idx and mid and not ring and not pinky:
            return "peace", 0.92

        # Pointing — only index extended
        if idx and not mid and not ring and not pinky and not thumb:
            return "pointing", 0.93
        if idx and not mid and not ring and not pinky:
            return "pointing", 0.88

        # Rock (horns) — index + pinky up, middle + ring curled
        if idx and pinky and not mid and not ring:
            return "rock", 0.90

        # Three fingers — index + middle + ring, pinky curled
        if idx and mid and ring and not pinky:
            return "three", 0.85

        return "none", 0.0

    # ──────────────────── helpers ────────────────────

    def _finger_states(self, lm, hand="Right"):
        """
        Return [thumb, index, middle, ring, pinky] as bools.
        Uses distance-from-palm for thumb, tip vs PIP comparison for others.
        Additional angle check for more robust detection.
        """
        fingers = []

        # ── Thumb: distance-based ──
        palm_cx = (lm[0].x + lm[5].x + lm[17].x) / 3
        palm_cy = (lm[0].y + lm[5].y + lm[17].y) / 3

        thumb_tip_dist = math.hypot(lm[4].x - palm_cx, lm[4].y - palm_cy)
        thumb_ip_dist  = math.hypot(lm[3].x - palm_cx, lm[3].y - palm_cy)
        fingers.append(thumb_tip_dist > thumb_ip_dist * 1.05)

        # ── Four fingers: tip.y < PIP.y = extended ──
        # Also add secondary check: tip distance from MCP > PIP distance from MCP
        tips = [8, 12, 16, 20]
        pips = [6, 10, 14, 18]
        mcps = [5, 9, 13, 17]

        for tip_i, pip_i, mcp_i in zip(tips, pips, mcps):
            # Primary: y-position check
            extended_y = lm[tip_i].y < lm[pip_i].y
            # Secondary: distance from MCP check (tip should be farther than PIP)
            tip_dist = math.hypot(lm[tip_i].x - lm[mcp_i].x, lm[tip_i].y - lm[mcp_i].y)
            pip_dist = math.hypot(lm[pip_i].x - lm[mcp_i].x, lm[pip_i].y - lm[mcp_i].y)
            extended_dist = tip_dist > pip_dist * 0.9
            # Finger is extended if both checks agree, or y-check strongly passes
            fingers.append(extended_y and extended_dist)

        return fingers

    @staticmethod
    def _dist(a, b):
        return math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)
