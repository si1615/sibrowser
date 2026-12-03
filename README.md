# SiBrowser

A custom desktop web browser built in Python using **PyQt6** and **PyQt6-WebEngine** (Chromium), designed with site-approval gating, `isci.si` integration, browsing history, WebUSB support, and a hidden Konami-code Dino mini-game.

## Features

* **4-Digit PIN Website-Approval Timer:** Gates restricted or unapproved sites behind a 4-digit PIN and timed approval window.
* **`isci.si` Integration:** Built-in hooks and quick access tied to `isci.si`.
* **Browsing History:** Tracks visited URLs and timestamps across sessions.
* **WebUSB Support:** Enables browser-level USB device access through Qt WebEngine / Chromium permissions.
* **Konami-Code Dino Game Easter Egg:** Triggers a playable Dino mini-game when the Konami code is entered.

## Project Structure

```text
sibrowser/
├── .github/
│   └── workflows/
│       └── build-windows.yml
├── assets/
│   ├── icon.icns
│   ├── icon.ico
│   └── dino.png
├── src/
│   ├── main.py
│   ├── browser_window.py
│   ├── pin_gate.py
│   ├── isci_client.py
│   ├── history_store.py
│   └── dino_game.py
├── requirements.txt
└── README.md
