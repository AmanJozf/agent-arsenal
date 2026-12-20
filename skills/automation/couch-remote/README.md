# CouchRemote

Tiny, **zero-dependency** Wi-Fi phone remote for watching movies from bed on Windows. Works with **VLC**, **KMPlayer**, and **Chrome** (Netflix, YouTube, Prime, etc.).

## How to Use
1. Double-click **`Start_CouchRemote.bat`** on the laptop (requires Python 3 — zero `pip install`).
2. A pairing screen opens with a **QR code** and local Wi-Fi URL.
3. Scan the QR code with your phone (**same Wi-Fi**, no app install needed).
4. Pick **VLC**, **KMPlayer**, or **Chrome** at the top of the phone remote and relax!

## Optional: Build a Standalone `CouchRemote.exe` (No Python Needed for Friends)
```powershell
uv venv --python 3.12 .build-venv
uv pip install --python .build-venv\Scripts\python.exe pyinstaller
.\.build-venv\Scripts\pyinstaller.exe --noconfirm --clean --onefile --name CouchRemote --add-data "web;web" server.py
```
Outputs a single ~8 MB `dist\CouchRemote.exe` that runs on any Windows laptop without Python installed.

## Controls
- **Play / Pause** (`Space`) + **Global Media Play/Pause** fallback button
- **-10s / +10s** rewind & forward + **-1 min / +1 min** jump
- **Volume − / Mute / Volume +** (global Windows system volume)
- **Fullscreen** (`F` for VLC/Chrome, `Alt+Enter` for KMPlayer)
- **Subtitles** (`V` for VLC, `Alt+X` for KMPlayer, `C` for Chrome)
- **Esc** (exit fullscreen/menus)

## Phone Can't Connect?
- Make sure both laptop and phone are on the **same Wi-Fi** (not mobile data / guest Wi-Fi).
- If Windows Firewall blocks it, right-click **`Allow_Firewall.bat`** → **Run as administrator** (once).
