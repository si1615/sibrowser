# SiBrowser

A custom Python desktop web browser built with **PyQt6** and **PyQt6-WebEngine**, featuring a rounded **Liquid Glass** Day/Night interface, timed 4-digit PIN website approvals, a PIN-locked content filter, **WebUSB / WebBluetooth / WebSerial / WebHID** support, **Chromium Manifest V3 extensions** and **UserScripts**, a **WebSocket console**, local/remote **Flash (`.swf`) playback via Ruffle**, and a **Konami Code** Dino Easter egg.

## Features

* **Day & Night Liquid Glass UI:** Styled rounded header bar, bookmarks bar, zoom controls (`🔍+` / `🔍-`), and full-page dark mode injection (`DARK_PAGE_JS` / `LIGHT_PAGE_JS`) across open and newly loaded pages.
* **4-Digit PIN Site Approval:** Prompts for a 4-digit SHA-256 hashed PIN when visiting unapproved external domains and grants temporary access for a configurable number of minutes.
* **PIN-Locked Anti-Porn / Content Filter:** Blocks adult domains and explicit keywords across navigation and network requests (`AntiPornInterceptor`), with domain list management and filter toggles gated behind the `🔒` PIN dialog.
* **WebUSB & Hardware Device APIs:** Enables `WebUSB`, `WebBluetooth`, `WebSerial`, and `WebHID` flags in Chromium and handles feature permissions cleanly in `SecureWebPage`.
* **Extensions & UserScripts (`🧩`):** Supports installing `.zip` or unpacked Manifest V3 Chromium extensions (on Qt WebEngine builds with `extensionManager`) as well as injecting custom `.js` scripts from `~/.sibrowser_userscripts`.
* **WebSocket Console (`🔌`):** Connect to `ws://` or `wss://` endpoints, send messages, and view live traffic logs.
* **Flash Player (`⚡`):** Hosts local or remote `.swf` files through a local HTTP wrapper (`RuffleHost`) using Ruffle.
* **Auto-Open Homepage & Search:** Launches directly into `https://html.duckduckgo.com/html/` with support for DuckDuckGo HTML, DuckDuckGo Lite, and Google search.
* **Konami Code Easter Egg:** Enter `Up, Up, Down, Down, Left, Right, Left, Right, B, A` to open `chrome://dino` in a new tab.

## Requirements

* Python 3.10+
* `PyQt6` and `PyQt6-WebEngine`
* Optional: `PyQt6-WebSockets` (enables interactive testing inside the WebSocket Console dialog)

Install dependencies:

```bash
pip install PyQt6 PyQt6-WebEngine PyQt6-WebSockets
