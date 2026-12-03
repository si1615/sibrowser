# SiBrowser

A custom Chromium-based desktop web browser built with **Python**, **PyQt6**, and **QtWebEngine**, featuring per-domain 4-digit PIN approval, persistent browsing history and bookmarks, search integration via `isci.si`, dark/light mode, zoom controls, WebUSB support, and a Konami Code Easter egg.

## Features

- **Per-Domain PIN Gatekeeping:** Prompts for a 4-digit PIN (stored as a SHA-256 hash in `~/.sibrowser_config.json`) before navigating to unapproved domains, with configurable unlock durations and active session revocation in **Settings**.
- **Anti-Bypass Protection:** Normalizes domains (`www.` stripped), monitors URL changes to catch single-page app or client-side route transitions, uses a `pin_dialog_open` lock to prevent stacked prompts or bypasses on cancel, and resets blocked/canceled navigations to `about:blank`.
- **Startup & New Tabs on `about:blank`:** Opens new tabs and initial windows cleanly on `about:blank`, with search bar queries routed to `isci.si`.
- **History & Bookmarks:** Saves browsing history in `~/.sibrowser_history.json` (with a viewer and clear button) and bookmarks in `~/.sibrowser_bookmarks.json` (with a quick bookmarks bar).
- **UI & Browser Extras:** Includes zoom in/out buttons, a dark/light theme toggle, WebUSB permission handling (`--enable-features=WebUSB`), and a Konami Code listener (`Up, Up, Down, Down, Left, Right, Left, Right, B, A`) that opens `chrome://dino` in a new tab.

## Project Structure

```text
sibrowser/
├── sibrowser.py
├── .gitignore
└── README.md
```

## Running from Source

1. Create and activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate   # On Windows: venv\Scripts\activate
   ```
2. Install dependencies:
   ```bash
   python3 -m pip install --upgrade PyQt6 PyQt6-WebEngine
   ```
3. Launch SiBrowser:
   ```bash
   python3 sibrowser.py
   ```

## Building on Every OS

PyInstaller builds native bundles for the operating system you run it on, so compile on **macOS**, **Windows**, or **Linux** directly (or automate builds with GitHub Actions).

### macOS

1. Open Terminal in your project directory and create/activate a virtual environment:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   python3 -m pip install --upgrade PyQt6 PyQt6-WebEngine pyinstaller
   ```
3. Clean old build output and build `SiBrowser.app`:
   ```bash
   rm -rf build dist SiBrowser.spec
   python3 -m PyInstaller --windowed \
     --hidden-import=PyQt6.QtWebEngineWidgets \
     --hidden-import=PyQt6.QtWebEngineCore \
     --hidden-import=PyQt6.QtCore \
     --hidden-import=PyQt6.QtGui \
     --hidden-import=PyQt6.QtWidgets \
     --name="SiBrowser" sibrowser.py
   ```
4. Find the packaged app at `dist/SiBrowser.app`.

### Windows

1. Open Command Prompt or PowerShell in your project directory and create/activate a virtual environment:
   ```cmd
   python -m venv venv
   venv\Scripts\activate
   ```
2. Install dependencies:
   ```cmd
   python -m pip install --upgrade PyQt6 PyQt6-WebEngine pyinstaller
   ```
3. Clean old build output and build `SiBrowser.exe`:
   ```cmd
   rmdir /s /q build dist 2>nul
   del /q SiBrowser.spec 2>nul
   pyinstaller --windowed --hidden-import=PyQt6.QtWebEngineWidgets --hidden-import=PyQt6.QtWebEngineCore --hidden-import=PyQt6.QtCore --hidden-import=PyQt6.QtGui --hidden-import=PyQt6.QtWidgets --name="SiBrowser" sibrowser.py
   ```
4. Find the packaged app inside `dist\SiBrowser\SiBrowser.exe`.

### Linux

1. Ensure system Qt/X11/Wayland/OpenGL libraries are installed for your distribution, then create/activate a virtual environment in your project folder:
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```
2. Install Python dependencies:
   ```bash
   python3 -m pip install --upgrade PyQt6 PyQt6-WebEngine pyinstaller
   ```
3. Clean old build output and build the Linux bundle:
   ```bash
   rm -rf build dist SiBrowser.spec
   pyinstaller --windowed \
     --hidden-import=PyQt6.QtWebEngineWidgets \
     --hidden-import=PyQt6.QtWebEngineCore \
     --hidden-import=PyQt6.QtCore \
     --hidden-import=PyQt6.QtGui \
     --hidden-import=PyQt6.QtWidgets \
     --name="SiBrowser" sibrowser.py
   ```
4. Run the built executable from `dist/SiBrowser/SiBrowser`.

## Local Data Files

SiBrowser stores user data in your home directory (`~`):
- `~/.sibrowser_config.json` — SHA-256 PIN hash, unlock timeout (minutes), and dark mode setting.
- `~/.sibrowser_history.json` — Recorded page visits (up to 1,000 entries).
- `~/.sibrowser_bookmarks.json` — Saved bookmarks.
