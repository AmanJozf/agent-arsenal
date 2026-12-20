"""Native Windows media & keyboard key controller using ctypes (zero external dependencies)."""

from __future__ import annotations

import ctypes
import sys
import time

VK_SPACE = 0x20
VK_RETURN = 0x0D
VK_MENU = 0x12
VK_CONTROL = 0x11
VK_SHIFT = 0x10
VK_ESCAPE = 0x1B
VK_LEFT = 0x25
VK_RIGHT = 0x27
VK_F = 0x46
VK_V = 0x56
VK_X = 0x58
VK_J = 0x4A
VK_L = 0x4C
VK_C = 0x43
VK_VOLUME_MUTE = 0xAD
VK_VOLUME_DOWN = 0xAE
VK_VOLUME_UP = 0xAF
VK_MEDIA_NEXT_TRACK = 0xB0
VK_MEDIA_PREV_TRACK = 0xB1
VK_MEDIA_PLAY_PAUSE = 0xB3

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002

_EXTENDED_KEYS = {
    VK_LEFT,
    VK_RIGHT,
    VK_VOLUME_MUTE,
    VK_VOLUME_DOWN,
    VK_VOLUME_UP,
    VK_MEDIA_NEXT_TRACK,
    VK_MEDIA_PREV_TRACK,
    VK_MEDIA_PLAY_PAUSE,
}


def _press_vk(vk: int, key_up: bool = False) -> None:
    if sys.platform != "win32":
        return
    flags = KEYEVENTF_EXTENDEDKEY if vk in _EXTENDED_KEYS else 0
    if key_up:
        flags |= KEYEVENTF_KEYUP
    ctypes.windll.user32.keybd_event(vk, 0, flags, 0)


def tap_key(vk: int) -> None:
    _press_vk(vk, key_up=False)
    time.sleep(0.02)
    _press_vk(vk, key_up=True)


def tap_combo(*vks: int) -> None:
    for vk in vks:
        _press_vk(vk, key_up=False)
        time.sleep(0.015)
    time.sleep(0.02)
    for vk in reversed(vks):
        _press_vk(vk, key_up=True)
        time.sleep(0.01)


def execute_action(action: str, player: str = "vlc") -> dict[str, str]:
    """Execute a whitelisted remote action tailored to the selected player."""
    p = (player or "vlc").strip().lower()
    if p not in {"vlc", "kmplayer", "chrome"}:
        p = "vlc"

    if action == "play_pause":
        tap_key(VK_SPACE)
        return {"action": action, "sent": "Space"}
    if action == "media_play_pause":
        tap_key(VK_MEDIA_PLAY_PAUSE)
        return {"action": action, "sent": "Media Play/Pause"}
    if action == "back_10":
        tap_key(VK_J if p == "chrome" else VK_LEFT)
        return {"action": action, "sent": "J (-10s)" if p == "chrome" else "Left Arrow"}
    if action == "fwd_10":
        tap_key(VK_L if p == "chrome" else VK_RIGHT)
        return {"action": action, "sent": "L (+10s)" if p == "chrome" else "Right Arrow"}
    if action == "back_60":
        if p == "vlc":
            tap_combo(VK_CONTROL, VK_LEFT)
            return {"action": action, "sent": "Ctrl+Left (-1m)"}
        if p == "kmplayer":
            tap_combo(VK_SHIFT, VK_LEFT)
            return {"action": action, "sent": "Shift+Left"}
        tap_key(VK_LEFT)
        return {"action": action, "sent": "Left Arrow"}
    if action == "fwd_60":
        if p == "vlc":
            tap_combo(VK_CONTROL, VK_RIGHT)
            return {"action": action, "sent": "Ctrl+Right (+1m)"}
        if p == "kmplayer":
            tap_combo(VK_SHIFT, VK_RIGHT)
            return {"action": action, "sent": "Shift+Right"}
        tap_key(VK_RIGHT)
        return {"action": action, "sent": "Right Arrow"}
    if action == "vol_up":
        tap_key(VK_VOLUME_UP)
        tap_key(VK_VOLUME_UP)
        return {"action": action, "sent": "System Vol +"}
    if action == "vol_down":
        tap_key(VK_VOLUME_DOWN)
        tap_key(VK_VOLUME_DOWN)
        return {"action": action, "sent": "System Vol -"}
    if action == "mute":
        tap_key(VK_VOLUME_MUTE)
        return {"action": action, "sent": "System Mute"}
    if action == "fullscreen":
        if p == "kmplayer":
            tap_combo(VK_MENU, VK_RETURN)
            return {"action": action, "sent": "Alt+Enter"}
        tap_key(VK_F)
        return {"action": action, "sent": "F"}
    if action == "subtitle":
        if p == "kmplayer":
            tap_combo(VK_MENU, VK_X)
            return {"action": action, "sent": "Alt+X (Subs)"}
        if p == "chrome":
            tap_key(VK_C)
            return {"action": action, "sent": "C (Captions)"}
        tap_key(VK_V)
        return {"action": action, "sent": "V (Sub Track)"}
    if action == "escape":
        tap_key(VK_ESCAPE)
        return {"action": action, "sent": "Esc"}

    raise ValueError(f"Unknown action: {action}")
