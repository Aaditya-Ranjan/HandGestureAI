"""
IoT Device Controller — Simulated Smart-Home
=============================================
Virtual devices that respond to hand-gesture commands.
Includes optional MQTT hook for real hardware. 
"""

import os
import time
import threading
from config import IOT_DEVICES, IOT_GESTURE_ACTIONS


# ──────────────────────── Single Device ────────────────────────

class IoTDevice:
    def __init__(self, device_id, name, icon, states, properties):
        self.device_id = device_id
        self.name = name
        self.icon = icon
        self.states = states
        self.state_index = 0            # 0 = OFF / LOCKED
        self.properties = dict(properties)
        self.last_changed = time.time()
        self.history: list[dict] = []

    # ---- state helpers ----
    @property
    def state(self):
        return self.states[self.state_index]

    @property
    def is_on(self):
        return self.state_index > 0

    def turn_on(self):
        if self.state_index == 0:
            self.state_index = 1
            self._log("Turned ON")
            return True
        return False

    def turn_off(self):
        if self.state_index > 0:
            self.state_index = 0
            self._log("Turned OFF")
            return True
        return False

    def toggle(self):
        return self.turn_off() if self.is_on else self.turn_on()

    def set_property(self, key, value):
        if key in self.properties:
            self.properties[key] = value
            self._log(f"{key} → {value}")
            return True
        return False

    def adjust_property(self, key, delta):
        if key in self.properties:
            self.properties[key] = max(0, min(100, self.properties[key] + delta))
            self._log(f"{key} → {self.properties[key]}")
            return True
        return False

    def _log(self, action):
        self.last_changed = time.time()
        self.history.append({"time": time.strftime("%H:%M:%S"), "action": action})
        if len(self.history) > 50:
            self.history.pop(0)

    def __repr__(self):
        props = ", ".join(f"{k}={v}" for k, v in self.properties.items())
        return f"{self.icon} {self.name}: {self.state}" + (f" ({props})" if props else "")


# ──────────────────────── Controller ────────────────────────

class IoTController:
    """Manages all simulated IoT devices and maps gestures to actions."""

    def __init__(self):
        self.devices: dict[str, IoTDevice] = {}
        self.device_order: list[str] = []
        self.selected_index = 0
        self.action_log: list[dict] = []
        self._init_devices()

    def _init_devices(self):
        for did, cfg in IOT_DEVICES.items():
            self.devices[did] = IoTDevice(
                device_id=did,
                name=cfg["name"],
                icon=cfg["icon"],
                states=cfg["states"],
                properties=cfg["properties"],
            )
            self.device_order.append(did)

    # ---- selection ----
    @property
    def selected_device(self) -> IoTDevice:
        return self.devices[self.device_order[self.selected_index]]

    def select_next(self):
        self.selected_index = (self.selected_index + 1) % len(self.device_order)
        dev = self.selected_device
        self._log(f"Selected → {dev.icon} {dev.name}")
        return dev

    # ---- gesture execution ----
    def execute_gesture(self, gesture: str):
        """Execute an IoT action mapped to the given gesture name.
        Returns dict  {'desc': str, 'affected': [str], 'music_on': bool}  or  None.
        """
        if gesture not in IOT_GESTURE_ACTIONS:
            return None

        cfg = IOT_GESTURE_ACTIONS[gesture]
        target = cfg["device"]
        action = cfg["action"]
        desc = cfg["desc"]
        affected = []
        music_on = False

        if target == "all":
            for dev in self.devices.values():
                (dev.turn_on if action == "ON" else dev.turn_off)()
                affected.append(dev.name)
            if action == "ON" and "music" in self.devices:
                music_on = True

        elif target == "next":
            dev = self.select_next()
            affected.append(dev.name)

        elif target == "selected":
            dev = self.selected_device
            if action == "TOGGLE":
                changed = dev.toggle()
                if dev.device_id == "music" and dev.is_on:
                    music_on = True
            elif action == "PROP_UP":
                if dev.properties:
                    key = list(dev.properties.keys())[0]
                    dev.adjust_property(key, 10)
                    desc = f"🔼 {dev.icon} {dev.name} {key}: {dev.properties[key]}"
                else:
                    dev.turn_on()
                    desc = f"🟢 {dev.icon} {dev.name} ON"
                    if dev.device_id == "music" and dev.is_on:
                        music_on = True
            elif action == "PROP_DOWN":
                if dev.properties:
                    key = list(dev.properties.keys())[0]
                    dev.adjust_property(key, -10)
                    desc = f"🔽 {dev.icon} {dev.name} {key}: {dev.properties[key]}"
                else:
                    dev.turn_off()
                    desc = f"🔴 {dev.icon} {dev.name} OFF"
            affected.append(dev.name)

        elif target in self.devices:
            dev = self.devices[target]
            old_on = dev.is_on
            {"ON": dev.turn_on, "OFF": dev.turn_off, "TOGGLE": dev.toggle}[action]()
            if dev.device_id == "music" and dev.is_on and not old_on:
                music_on = True
            affected.append(dev.name)

        self._log(desc)
        return {"desc": desc, "affected": affected, "music_on": music_on}

    # ---- helpers ----
    def _log(self, text):
        entry = {"time": time.strftime("%H:%M:%S"), "text": text}
        self.action_log.append(entry)
        if len(self.action_log) > 100:
            self.action_log.pop(0)

    def get_all_devices(self) -> list[IoTDevice]:
        return [self.devices[d] for d in self.device_order]

    def status_summary(self) -> str:
        lines = []
        for did in self.device_order:
            d = self.devices[did]
            dot = "🟢" if d.is_on else "🔴"
            lines.append(f"{dot} {d.icon} {d.name}: {d.state}")
        return "\n".join(lines)
