"""Streams the controller's buttons and sticks from its evdev node, for the Test page.

BUTTONS and AXES follow the Linux gamepad convention. The Test page also
lists every raw event, so a code this table misnames still shows up.
"""

import select
import time
from dataclasses import dataclass

from .device_ids import GOOGLE_VID, STADIA_PID

BUTTONS = {
    "BTN_SOUTH": "a",
    "BTN_EAST": "b",
    "BTN_WEST": "x",
    "BTN_NORTH": "y",
    "BTN_TL": "l1",
    "BTN_TR": "r1",
    "BTN_TL2": "l2",
    "BTN_TR2": "r2",
    "BTN_THUMBL": "l3",
    "BTN_THUMBR": "r3",
    "BTN_SELECT": "options",
    "BTN_START": "menu",
    "BTN_MODE": "stadia",
    "BTN_TRIGGER_HAPPY1": "assistant",
    "BTN_TRIGGER_HAPPY2": "capture",
}
AXES = {
    "ABS_X": "left_x",
    "ABS_Y": "left_y",
    "ABS_Z": "right_x",
    "ABS_RZ": "right_y",
    "ABS_RX": "right_x",
    "ABS_RY": "right_y",
    "ABS_BRAKE": "l2_axis",
    "ABS_GAS": "r2_axis",
    "ABS_HAT0X": "dpad_x",
    "ABS_HAT0Y": "dpad_y",
}


@dataclass(frozen=True)
class Event:
    code: str  # evdev name, like BTN_SOUTH
    value: float  # buttons 0/1, sticks -1..1, triggers 0..1
    raw: int


def _code_name(ecodes, kind: int, code: int) -> str:
    if kind == ecodes.EV_KEY:
        name = ecodes.BTN.get(code) or ecodes.KEY.get(code)
    else:
        name = ecodes.ABS.get(code)
    if name is None:
        return f"{kind}:{code}"
    if isinstance(name, (list, tuple)):  # one code can have several names, like BTN_A / BTN_SOUTH
        known = [n for n in name if n in BUTTONS or n in AXES]
        return known[0] if known else name[0]
    return name


def find_device():
    """The Stadia evdev node with sticks, or None."""
    import evdev

    for path in evdev.list_devices():
        try:
            dev = evdev.InputDevice(path)
        except OSError:
            continue
        caps = dev.capabilities()
        if dev.info.vendor == GOOGLE_VID and dev.info.product == STADIA_PID and evdev.ecodes.EV_ABS in caps:
            return dev
        dev.close()
    return None


class Reader:
    def __init__(self, dev):
        from evdev import ecodes

        self.dev = dev
        self.ecodes = ecodes
        self.ranges = {}
        for code, info in dict(dev.capabilities().get(ecodes.EV_ABS, [])).items():
            self.ranges[code] = (info.min, info.max)

    def _scale(self, code: int, value: int) -> float:
        low, high = self.ranges.get(code, (0, 1))
        if high == low:
            return 0.0
        if low < 0 or code in (self.ecodes.ABS_HAT0X, self.ecodes.ABS_HAT0Y):
            return max(-1.0, min(1.0, value / max(abs(low), abs(high))))
        span = (value - low) / (high - low)
        name = _code_name(self.ecodes, self.ecodes.EV_ABS, code)
        return span if AXES.get(name, "").endswith("_axis") else span * 2 - 1

    def read(self, timeout_s: float = 0.1) -> list[Event]:
        ready, _w, _x = select.select([self.dev.fd], [], [], timeout_s)
        if not ready:
            return []
        events = []
        for ev in self.dev.read():
            if ev.type == self.ecodes.EV_KEY:
                events.append(Event(_code_name(self.ecodes, ev.type, ev.code), float(ev.value != 0), ev.value))
            elif ev.type == self.ecodes.EV_ABS:
                events.append(Event(_code_name(self.ecodes, ev.type, ev.code), self._scale(ev.code, ev.value), ev.value))
        return events

    def can_rumble(self) -> bool:
        return self.ecodes.EV_FF in self.dev.capabilities()

    def rumble(self, ms: int = 400) -> None:
        from evdev import ff

        rumble = ff.Rumble(strong_magnitude=0xC000, weak_magnitude=0xC000)
        effect = ff.Effect(self.ecodes.FF_RUMBLE, -1, 0, ff.Trigger(0, 0), ff.Replay(ms, 0), ff.EffectType(ff_rumble_effect=rumble))
        effect_id = self.dev.upload_effect(effect)
        self.dev.write(self.ecodes.EV_FF, effect_id, 1)
        time.sleep(ms / 1000)
        self.dev.erase_effect(effect_id)

    def close(self) -> None:
        self.dev.close()
