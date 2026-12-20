---
name: couch-remote
description: Zero-dependency local Wi-Fi phone remote for controlling VLC, KMPlayer, and Chrome movies on Windows via a QR code. Use when setting up a phone-to-laptop media remote over LAN, or packaging a standalone CouchRemote.exe with PyInstaller for non-technical friends.
---

# CouchRemote — Wi-Fi Phone Remote for Windows

Zero-dependency Python standard-library web remote that turns any phone on the same Wi-Fi into a dark-mode OLED movie remote for **VLC**, **KMPlayer**, and **Chrome** on Windows.

## What It Includes
- `server.py` — Threaded LAN HTTP server on port `8787` with automatic Wi-Fi IPv4 detection, strict action whitelist, and path-traversal protection.
- `keys.py` — Native Windows `ctypes` (`user32.keybd_event`) keyboard & global media-key controller (no `pyautogui` or external packages).
- `web/` — OLED dark-mode mobile remote (`index.html`, `styles.css`, `app.js`) + QR pairing screen (`pair.html`).
- `Start_CouchRemote.bat` & `Allow_Firewall.bat` — One-click Windows launcher and Private Wi-Fi firewall rule helper.

## Controls by Player Mode
- **Play / Pause:** `Space` (+ dedicated Global Media Play/Pause fallback `VK_MEDIA_PLAY_PAUSE`)
- **Skip `-10s / +10s`:** `Left / Right` (VLC/KMPlayer), `J / L` (Chrome)
- **Jump `-1m / +1m`:** `Ctrl+Left/Right` (VLC), `Shift+Left/Right` (KMPlayer), `Left/Right` (Chrome)
- **Volume `− / Mute / +`:** Global Windows system media volume keys
- **Fullscreen:** `F` (VLC/Chrome), `Alt+Enter` (KMPlayer)
- **Subtitles:** `V` (VLC), `Alt+X` (KMPlayer), `C` (Chrome)

## Run
```powershell
python server.py
```

## Optional Standalone `.exe` (No Python Needed)
```powershell
uv venv --python 3.12 .build-venv
uv pip install --python .build-venv\Scripts\python.exe pyinstaller
.\.build-venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --name CouchRemote --add-data "web;web" server.py
```
`server.py` handles `sys._MEIPASS` automatically so `web/` assets bundle cleanly inside `--onefile`.
