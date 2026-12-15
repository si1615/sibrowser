import sys
import os
import json
import hashlib
import time
import shutil
import socket
import threading
import functools
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote_plus, urlparse

# Enable WebUSB, WebBluetooth, WebHID, and WebSerial in Chromium before initializing Qt
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
    "--enable-features=WebUSB,WebBluetooth,WebSerial,WebHID "
    "--enable-experimental-web-platform-features"
)

from PyQt6.QtCore import QUrl, Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QToolBar, QLineEdit,
    QMessageBox, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QListWidget,
    QListWidgetItem, QSpinBox, QDoubleSpinBox, QCheckBox,
    QComboBox, QFormLayout, QGroupBox, QWidget,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QSizePolicy, QFileDialog, QPlainTextEdit, QFrame
)
from PyQt6.QtGui import QAction, QKeyEvent
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import (
    QWebEnginePage, QWebEngineProfile, QWebEngineSettings,
    QWebEngineScript, QWebEngineUrlRequestInterceptor
)

try:
    from PyQt6.QtWebSockets import QWebSocket
    from PyQt6.QtNetwork import QAbstractSocket
    HAS_QT_WEBSOCKETS = True
except ImportError:
    QWebSocket = None
    QAbstractSocket = None
    HAS_QT_WEBSOCKETS = False

CONFIG_FILE = os.path.expanduser("~/.sibrowser_config.json")
HISTORY_FILE = os.path.expanduser("~/.sibrowser_history.json")
BOOKMARKS_FILE = os.path.expanduser("~/.sibrowser_bookmarks.json")
PROFILE_DIR = os.path.expanduser("~/.sibrowser_profile")
RUFFLE_DIR = os.path.expanduser("~/.sibrowser_ruffle")
USERSCRIPTS_DIR = os.path.expanduser("~/.sibrowser_userscripts")
AUTO_OPEN_URL = "https://html.duckduckgo.com/html/"

DEFAULT_BLOCKED_ADULT_DOMAINS = [
    "pornhub.com", "xvideos.com", "xnxx.com", "xhamster.com",
    "redtube.com", "youporn.com", "tube8.com", "spankbang.com",
    "brazzers.com", "chaturbate.com", "onlyfans.com", "livejasmin.com",
    "stripchat.com", "cam4.com", "myfreecams.com", "rule34.xxx",
    "nhentai.net", "hanime.tv", "e621.net", "hentaihaven.xxx"
]

DEFAULT_BLOCKED_KEYWORDS = [
    "porn", "xxx", "hentai", "nsfw", "xvideos", "pornhub",
    "xnxx", "xhamster", "redtube", "youporn", "chaturbate",
    "onlyfans", "camgirl", "rule34", "nhentai", "erotica"
]

SEARCH_ENGINES = {
    "DuckDuckGo HTML": "https://html.duckduckgo.com/html/?q={q}",
    "DuckDuckGo Lite": "https://lite.duckduckgo.com/lite/?q={q}",
    "Google": "https://www.google.com/search?q={q}",
}

DARK_PAGE_JS = """
(function() {
    const STYLE_ID = '__sibrowser_dark_mode_style__';
    if (document.getElementById(STYLE_ID)) return;
    const style = document.createElement('style');
    style.id = STYLE_ID;
    style.textContent = `
        :root { color-scheme: dark !important; }
        html {
            background-color: #121621 !important;
            filter: invert(0.9) hue-rotate(180deg) !important;
        }
        img, video, picture, canvas, iframe, svg, [style*="background-image"] {
            filter: invert(1) hue-rotate(180deg) !important;
        }
    `;
    (document.head || document.documentElement).appendChild(style);
})();
"""

LIGHT_PAGE_JS = """
(function() {
    const el = document.getElementById('__sibrowser_dark_mode_style__');
    if (el) el.remove();
})();
"""

LIQUID_GLASS_LIGHT = """
    QMainWindow {
        background-color: #dce6f7;
    }
    QWidget {
        background-color: #e6eefc;
        color: #141824;
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", sans-serif;
    }
    QFrame#glassHeader {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #ffffff, stop:1 #f1f6ff);
        border: 1px solid #b8cae8;
        border-radius: 16px;
    }
    QToolBar {
        background: transparent;
        border: none;
        padding: 2px 4px;
        spacing: 6px;
    }
    QToolButton {
        background-color: #eef4ff;
        border: 1px solid #c9d8f0;
        border-radius: 10px;
        padding: 5px 8px;
        color: #141824;
    }
    QToolButton:hover {
        background-color: #ffffff;
        border: 1px solid #0a84ff;
    }
    QToolButton:pressed {
        background-color: #d6e6ff;
    }
    QLineEdit {
        background-color: #eef3fc;
        color: #10141f;
        border: 1px solid #c2d2ec;
        border-radius: 14px;
        padding: 6px 14px;
        font-size: 14px;
        selection-background-color: #b3d4ff;
    }
    QLineEdit:focus {
        background-color: #ffffff;
        border: 2px solid #0a84ff;
    }
    QTabWidget::pane {
        border: 1px solid #b8cae8;
        border-radius: 14px;
        background-color: #ffffff;
    }
    QTabBar::tab {
        background: #d3e0f5;
        color: #384152;
        border: 1px solid #b8cae8;
        padding: 7px 14px;
        margin-right: 4px;
        border-top-left-radius: 11px;
        border-top-right-radius: 11px;
    }
    QTabBar::tab:selected {
        background: #ffffff;
        color: #0a84ff;
        font-weight: 600;
    }
    QPushButton {
        background-color: #ffffff;
        color: #141824;
        border: 1px solid #b8cae8;
        border-radius: 11px;
        padding: 6px 12px;
    }
    QPushButton:hover {
        background-color: #f0f6ff;
        border: 1px solid #0a84ff;
    }
    QListWidget, QTableWidget, QPlainTextEdit {
        background-color: #ffffff;
        color: #141824;
        border: 1px solid #b8cae8;
        border-radius: 12px;
    }
    QGroupBox {
        background-color: #f4f8ff;
        border: 1px solid #c2d2ec;
        border-radius: 14px;
        margin-top: 12px;
        padding-top: 12px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 6px;
        color: #141824;
        font-weight: 600;
    }
"""

LIQUID_GLASS_DARK = """
    QMainWindow {
        background-color: #0b0e17;
    }
    QWidget {
        background-color: #121726;
        color: #f4f7ff;
        font-family: -apple-system, BlinkMacSystemFont, "SF Pro Text", "Helvetica Neue", sans-serif;
    }
    QFrame#glassHeader {
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #232c42, stop:1 #181f30);
        border: 1px solid #384666;
        border-radius: 16px;
    }
    QToolBar {
        background: transparent;
        border: none;
        padding: 2px 4px;
        spacing: 6px;
    }
    QToolButton {
        background-color: #263047;
        border: 1px solid #3c4b6e;
        border-radius: 10px;
        padding: 5px 8px;
        color: #f4f7ff;
    }
    QToolButton:hover {
        background-color: #323f5c;
        border: 1px solid #5aa9ff;
    }
    QToolButton:pressed {
        background-color: #1c4e80;
    }
    QLineEdit {
        background-color: #141a29;
        color: #ffffff;
        border: 1px solid #3c4b6e;
        border-radius: 14px;
        padding: 6px 14px;
        font-size: 14px;
        selection-background-color: #2b6cb0;
    }
    QLineEdit:focus {
        background-color: #192133;
        border: 2px solid #5aa9ff;
    }
    QTabWidget::pane {
        border: 1px solid #313d59;
        border-radius: 14px;
        background-color: #141926;
    }
    QTabBar::tab {
        background: #181f30;
        color: #9aa7c2;
        border: 1px solid #2d3852;
        padding: 7px 14px;
        margin-right: 4px;
        border-top-left-radius: 11px;
        border-top-right-radius: 11px;
    }
    QTabBar::tab:selected {
        background: #252f47;
        color: #ffffff;
        font-weight: 600;
    }
    QPushButton {
        background-color: #252f47;
        color: #ffffff;
        border: 1px solid #3c4b6e;
        border-radius: 11px;
        padding: 6px 12px;
    }
    QPushButton:hover {
        background-color: #323f5c;
        border: 1px solid #5aa9ff;
    }
    QListWidget, QTableWidget, QPlainTextEdit {
        background-color: #181f30;
        color: #f4f7ff;
        border: 1px solid #313d59;
        border-radius: 12px;
    }
    QGroupBox {
        background-color: #181f30;
        border: 1px solid #313d59;
        border-radius: 14px;
        margin-top: 12px;
        padding-top: 12px;
    }
    QGroupBox::title {
        subcontrol-origin: margin;
        left: 12px;
        padding: 0 6px;
        color: #ffffff;
        font-weight: 600;
    }
"""


def hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


def get_clean_domain(url):
    host = url.host().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


def is_likely_url(text):
    cleaned = text.strip()
    if not cleaned or " " in cleaned:
        return False
    if cleaned.startswith(("http://", "https://", "ws://", "wss://", "chrome://", "about:")):
        return True
    if cleaned == "localhost" or "." in cleaned:
        return True
    return False


class AntiPornInterceptor(QWebEngineUrlRequestInterceptor):
    """Blocks adult domains and explicit query terms across all network requests."""

    def __init__(self, browser_window):
        super().__init__()
        self.browser_window = browser_window

    def interceptRequest(self, info):
        if not self.browser_window.anti_porn_enabled:
            return
        url = info.requestUrl()
        if self.browser_window.is_blocked_adult_target(url.toString(), get_clean_domain(url)):
            info.block(True)


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass


class RuffleHost:
    """Serves a Ruffle player wrapper over local HTTP so SWF files run in QtWebEngine."""

    def __init__(self):
        os.makedirs(RUFFLE_DIR, exist_ok=True)
        self.server = None
        self.port = None
        self._start_server()

    def _find_free_port(self):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(("127.0.0.1", 0))
            return s.getsockname()[1]

    def _start_server(self):
        self.port = self._find_free_port()
        handler = functools.partial(QuietHandler, directory=RUFFLE_DIR)
        self.server = ThreadingHTTPServer(("127.0.0.1", self.port), handler)
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()

    def clear_cache(self):
        if os.path.exists(RUFFLE_DIR):
            for entry in os.listdir(RUFFLE_DIR):
                full_path = os.path.join(RUFFLE_DIR, entry)
                try:
                    if os.path.isdir(full_path):
                        shutil.rmtree(full_path)
                    else:
                        os.remove(full_path)
                except Exception:
                    pass

    def player_url_for_file(self, swf_path):
        os.makedirs(RUFFLE_DIR, exist_ok=True)
        abs_swf = os.path.abspath(swf_path)
        target_name = f"movie_{hashlib.sha256(abs_swf.encode()).hexdigest()[:12]}.swf"
        target_swf = os.path.join(RUFFLE_DIR, target_name)

        if not os.path.exists(target_swf) or os.path.getsize(target_swf) != os.path.getsize(abs_swf):
            with open(abs_swf, "rb") as src, open(target_swf, "wb") as dst:
                dst.write(src.read())

        html_name = f"player_{hashlib.sha256(abs_swf.encode()).hexdigest()[:12]}.html"
        html_path = os.path.join(RUFFLE_DIR, html_name)
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>SiBrowser Flash (Ruffle)</title>
  <style>
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; background: #111; display: flex; align-items: center; justify-content: center; }}
    ruffle-player {{ width: 100vw; height: 100vh; }}
  </style>
</head>
<body>
  <div id="container"></div>
  <script src="https://unpkg.com/@ruffle-rs/ruffle"></script>
  <script>
    window.RufflePlayer = window.RufflePlayer || {{}};
    window.addEventListener("DOMContentLoaded", () => {{
      const ruffle = window.RufflePlayer.newest();
      const player = ruffle.createPlayer();
      document.getElementById("container").appendChild(player);
      player.ruffle().load({json.dumps(target_name)});
    }});
  </script>
</body>
</html>
"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return QUrl(f"http://127.0.0.1:{self.port}/{html_name}")

    def player_url_for_remote_swf(self, swf_url_str):
        os.makedirs(RUFFLE_DIR, exist_ok=True)
        html_name = f"remote_{hashlib.sha256(swf_url_str.encode()).hexdigest()[:12]}.html"
        html_path = os.path.join(RUFFLE_DIR, html_name)
        html_content = f"""<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>SiBrowser Flash (Ruffle)</title>
  <style>
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; background: #111; display: flex; align-items: center; justify-content: center; }}
    ruffle-player {{ width: 100vw; height: 100vh; }}
  </style>
</head>
<body>
  <div id="container"></div>
  <script src="https://unpkg.com/@ruffle-rs/ruffle"></script>
  <script>
    window.RufflePlayer = window.RufflePlayer || {{}};
    window.addEventListener("DOMContentLoaded", () => {{
      const ruffle = window.RufflePlayer.newest();
      const player = ruffle.createPlayer();
      document.getElementById("container").appendChild(player);
      player.ruffle().load({json.dumps(swf_url_str)});
    }});
  </script>
</body>
</html>
"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)

        return QUrl(f"http://127.0.0.1:{self.port}/{html_name}")


class WebSocketClientDialog(QDialog):
    """Lightweight WebSocket console for testing ws:// and wss:// endpoints."""

    def __init__(self, initial_url="", parent=None):
        super().__init__(parent)
        self.setWindowTitle("SiBrowser - WebSocket Console")
        self.resize(560, 420)
        self.ws = None

        layout = QVBoxLayout()
        conn_row = QHBoxLayout()
        self.url_input = QLineEdit(initial_url or "wss://echo.websocket.events")
        self.connect_btn = QPushButton("Connect")
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setEnabled(False)
        conn_row.addWidget(self.url_input)
        conn_row.addWidget(self.connect_btn)
        conn_row.addWidget(self.disconnect_btn)
        layout.addLayout(conn_row)

        self.log_box = QPlainTextEdit()
        self.log_box.setReadOnly(True)
        layout.addWidget(self.log_box)

        send_row = QHBoxLayout()
        self.msg_input = QLineEdit()
        self.msg_input.setPlaceholderText("Send WebSocket message...")
        self.send_btn = QPushButton("Send")
        self.send_btn.setEnabled(False)
        send_row.addWidget(self.msg_input)
        send_row.addWidget(self.send_btn)
        layout.addLayout(send_row)

        self.setLayout(layout)

        if not HAS_QT_WEBSOCKETS:
            self.log_box.setPlainText(
                "Note: PyQt6.QtWebSockets is not installed in this environment, "
                "but web pages inside SiBrowser still support browser WebSockets (ws:// / wss://)."
            )
            self.connect_btn.setEnabled(False)
            return

        self.connect_btn.clicked.connect(self.connect_ws)
        self.disconnect_btn.clicked.connect(self.disconnect_ws)
        self.send_btn.clicked.connect(self.send_ws)
        self.msg_input.returnPressed.connect(self.send_ws)

    def _log(self, text):
        self.log_box.appendPlainText(text)

    def connect_ws(self):
        target = self.url_input.text().strip()
        if not target:
            return
        if not target.startswith(("ws://", "wss://")):
            target = "wss://" + target
            self.url_input.setText(target)

        self.disconnect_ws()
        self.ws = QWebSocket()
        self.ws.connected.connect(self._on_connected)
        self.ws.disconnected.connect(self._on_disconnected)
        self.ws.textMessageReceived.connect(lambda msg: self._log(f"← {msg}"))
        self.ws.errorOccurred.connect(lambda err: self._log(f"[Error] {self.ws.errorString()}"))
        self._log(f"Connecting to {target}...")
        self.ws.open(QUrl(target))

    def _on_connected(self):
        self._log("Connected.")
        self.connect_btn.setEnabled(False)
        self.disconnect_btn.setEnabled(True)
        self.send_btn.setEnabled(True)

    def _on_disconnected(self):
        self._log("Disconnected.")
        self.connect_btn.setEnabled(True)
        self.disconnect_btn.setEnabled(False)
        self.send_btn.setEnabled(False)

    def disconnect_ws(self):
        if self.ws is not None:
            self.ws.close()
            self.ws = None

    def send_ws(self):
        if self.ws and self.ws.state() == QAbstractSocket.SocketState.ConnectedState:
            msg = self.msg_input.text()
            if msg:
                self.ws.sendTextMessage(msg)
                self._log(f"→ {msg}")
                self.msg_input.clear()

    def closeEvent(self, event):
        self.disconnect_ws()
        super().closeEvent(event)


class ExtensionsDialog(QDialog):
    """Manage Chromium Manifest V3 extensions and custom UserScript (.js) extensions."""

    def __init__(self, browser_window, parent=None):
        super().__init__(parent)
        self.browser_window = browser_window
        self.setWindowTitle("SiBrowser - Extensions")
        self.resize(600, 480)
        self.setModal(True)

        layout = QVBoxLayout()
        self.tabs = QTabWidget()

        crx_tab = QWidget()
        crx_layout = QVBoxLayout()
        self.ext_manager = getattr(self.browser_window.web_profile, "extensionManager", None)
        if callable(self.ext_manager):
            self.ext_manager = self.ext_manager()
        else:
            self.ext_manager = None

        if self.ext_manager is not None:
            crx_layout.addWidget(QLabel("Installed Chromium Extensions (Manifest V3 folder or .zip):"))
            self.crx_list = QListWidget()
            crx_layout.addWidget(self.crx_list)

            row1 = QHBoxLayout()
            install_zip_btn = QPushButton("Install .zip Extension...")
            install_zip_btn.clicked.connect(self.install_zip_extension)
            install_dir_btn = QPushButton("Load Unpacked Folder...")
            install_dir_btn.clicked.connect(self.load_unpacked_extension)
            row1.addWidget(install_zip_btn)
            row1.addWidget(install_dir_btn)
            crx_layout.addLayout(row1)

            row2 = QHBoxLayout()
            toggle_btn = QPushButton("Enable / Disable Selected")
            toggle_btn.clicked.connect(self.toggle_selected_extension)
            popup_btn = QPushButton("Open Extension Popup")
            popup_btn.clicked.connect(self.open_selected_extension_popup)
            remove_btn = QPushButton("Uninstall / Unload")
            remove_btn.clicked.connect(self.remove_selected_extension)
            row2.addWidget(toggle_btn)
            row2.addWidget(popup_btn)
            row2.addWidget(remove_btn)
            crx_layout.addLayout(row2)

            self.ext_manager.installFinished.connect(lambda ext: self.refresh_crx_list())
            self.ext_manager.loadFinished.connect(lambda ext: self.refresh_crx_list())
            self.ext_manager.unloadFinished.connect(lambda ext: self.refresh_crx_list())
            self.ext_manager.uninstallFinished.connect(lambda ext: self.refresh_crx_list())
            self.refresh_crx_list()
        else:
            crx_layout.addWidget(
                QLabel("Chromium Extension Manager requires Qt WebEngine 6.10+. Use UserScripts tab on older Qt builds.")
            )
            crx_layout.addStretch()

        crx_tab.setLayout(crx_layout)
        self.tabs.addTab(crx_tab, "Chromium Extensions")

        us_tab = QWidget()
        us_layout = QVBoxLayout()
        us_layout.addWidget(QLabel("Installed UserScript Extensions (.js injected at DocumentReady):"))
        self.us_list = QListWidget()
        self.refresh_userscript_list()
        us_layout.addWidget(self.us_list)

        us_row = QHBoxLayout()
        add_us_btn = QPushButton("Add .js UserScript...")
        add_us_btn.clicked.connect(self.add_userscript)
        rem_us_btn = QPushButton("Remove Selected")
        rem_us_btn.clicked.connect(self.remove_userscript)
        us_row.addWidget(add_us_btn)
        us_row.addWidget(rem_us_btn)
        us_layout.addLayout(us_row)

        us_tab.setLayout(us_layout)
        self.tabs.addTab(us_tab, "UserScripts (.js)")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def refresh_crx_list(self):
        if not self.ext_manager:
            return
        self.crx_list.clear()
        for ext in self.ext_manager.extensions():
            status = "Enabled" if ext.isEnabled() else "Disabled"
            err = f" — Error: {ext.error()}" if ext.error() else ""
            item = QListWidgetItem(f"{ext.name() or ext.id()} [{status}]{err}")
            item.setData(Qt.ItemDataRole.UserRole, ext)
            self.crx_list.addItem(item)

    def install_zip_extension(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Install Extension Zip", "", "Extension Zip (*.zip);;All Files (*)"
        )
        if path and self.ext_manager:
            self.ext_manager.installExtension(path)

    def load_unpacked_extension(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Unpacked Extension Folder")
        if folder and self.ext_manager:
            self.ext_manager.loadExtension(folder)

    def toggle_selected_extension(self):
        item = self.crx_list.currentItem()
        if not item or not self.ext_manager:
            return
        ext = item.data(Qt.ItemDataRole.UserRole)
        self.ext_manager.setExtensionEnabled(ext, not ext.isEnabled())
        self.refresh_crx_list()

    def open_selected_extension_popup(self):
        item = self.crx_list.currentItem()
        if not item:
            return
        ext = item.data(Qt.ItemDataRole.UserRole)
        popup_url = ext.actionPopupUrl()
        if popup_url and popup_url.isValid() and not popup_url.isEmpty():
            self.browser_window.add_new_tab(popup_url, ext.name() or "Extension")
            self.accept()
        else:
            QMessageBox.information(self, "Extension", "This extension does not expose a popup UI.")

    def remove_selected_extension(self):
        item = self.crx_list.currentItem()
        if not item or not self.ext_manager:
            return
        ext = item.data(Qt.ItemDataRole.UserRole)
        if ext.isInstalled():
            self.ext_manager.uninstallExtension(ext)
        else:
            self.ext_manager.unloadExtension(ext)

    def refresh_userscript_list(self):
        self.us_list.clear()
        os.makedirs(USERSCRIPTS_DIR, exist_ok=True)
        for fname in sorted(os.listdir(USERSCRIPTS_DIR)):
            if fname.endswith(".js"):
                self.us_list.addItem(fname)

    def add_userscript(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Add UserScript", "", "JavaScript Files (*.js);;All Files (*)"
        )
        if path:
            os.makedirs(USERSCRIPTS_DIR, exist_ok=True)
            dest = os.path.join(USERSCRIPTS_DIR, os.path.basename(path))
            shutil.copy2(path, dest)
            self.browser_window.reload_injected_scripts()
            self.refresh_userscript_list()

    def remove_userscript(self):
        item = self.us_list.currentItem()
        if not item:
            return
        target = os.path.join(USERSCRIPTS_DIR, item.text())
        if os.path.exists(target):
            os.remove(target)
        self.browser_window.reload_injected_scripts()
        self.refresh_userscript_list()


class PinSetupDialog(QDialog):
    """Dialog for setting or updating the 4-digit PIN."""

    def __init__(self, title="Setup PIN", prompt="Set a 4-digit PIN:", parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"SiBrowser - {title}")
        self.setModal(True)
        layout = QVBoxLayout()

        self.label = QLabel(prompt)
        layout.addWidget(self.label)

        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pin_input.setMaxLength(4)
        layout.addWidget(self.pin_input)

        self.btn = QPushButton("Save PIN")
        self.btn.clicked.connect(self.validate_and_accept)
        layout.addWidget(self.btn)

        self.setLayout(layout)
        self.pin = None

    def validate_and_accept(self):
        val = self.pin_input.text()
        if len(val) == 4 and val.isdigit():
            self.pin = val
            self.accept()
        else:
            QMessageBox.warning(self, "Invalid PIN", "Please enter exactly 4 digits.")


class PinEntryDialog(QDialog):
    """Dialog to enter PIN when accessing a locked website or security settings."""

    def __init__(self, message, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SiBrowser - PIN Required")
        self.setModal(True)
        layout = QVBoxLayout()

        layout.addWidget(QLabel(message))

        self.pin_input = QLineEdit()
        self.pin_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pin_input.setMaxLength(4)
        layout.addWidget(self.pin_input)

        self.btn = QPushButton("Submit")
        self.btn.clicked.connect(self.accept)
        layout.addWidget(self.btn)

        self.setLayout(layout)

    def get_pin(self):
        return self.pin_input.text()


class HistoryDialog(QDialog):
    """Dialog to view and manage browsing history."""

    def __init__(self, browser_window, parent=None):
        super().__init__(parent)
        self.browser_window = browser_window
        self.setWindowTitle("SiBrowser - Browsing History")
        self.resize(650, 450)
        self.setModal(True)

        layout = QVBoxLayout()
        self.table = QTableWidget()
        self.table.setColumnCount(3)
        self.table.setHorizontalHeaderLabels(["Time", "Title", "URL"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.populate_history()
        layout.addWidget(self.table)

        btn_layout = QHBoxLayout()
        clear_btn = QPushButton("Clear History")
        clear_btn.clicked.connect(self.clear_history)
        btn_layout.addWidget(clear_btn)
        layout.addLayout(btn_layout)

        self.setLayout(layout)

    def populate_history(self):
        self.table.setRowCount(len(self.browser_window.history))
        for row, entry in enumerate(reversed(self.browser_window.history)):
            time_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(entry.get("time", time.time())))
            self.table.setItem(row, 0, QTableWidgetItem(time_str))
            self.table.setItem(row, 1, QTableWidgetItem(entry.get("title", "")))
            self.table.setItem(row, 2, QTableWidgetItem(entry.get("url", "")))

    def clear_history(self):
        self.browser_window.history = []
        self.browser_window.save_history()
        self.populate_history()
        QMessageBox.information(self, "History Cleared", "Browsing history has been wiped.")


class SettingsDialog(QDialog):
    """Unprotected Settings Dialog: Bookmarks, Liquid Glass Appearance, Media, Search, Hardware & Extensions."""

    def __init__(self, browser_window, parent=None):
        super().__init__(parent)
        self.browser_window = browser_window
        self.setWindowTitle("SiBrowser - Settings")
        self.resize(600, 490)
        self.setModal(True)

        layout = QVBoxLayout()
        self.tabs = QTabWidget()

        # 1. Bookmarks Tab
        bookmarks_tab = QWidget()
        bookmarks_layout = QVBoxLayout()
        bookmarks_layout.addWidget(QLabel("Saved Bookmarks (remove anytime without PIN):"))

        self.bookmark_list = QListWidget()
        self.populate_bookmark_list()
        bookmarks_layout.addWidget(self.bookmark_list)

        bm_btn_layout = QHBoxLayout()
        add_bm_btn = QPushButton("Bookmark Current Page")
        add_bm_btn.clicked.connect(self.add_bookmark_from_dialog)
        remove_bm_btn = QPushButton("Remove Selected")
        remove_bm_btn.clicked.connect(self.remove_selected_bookmark)
        clear_bm_btn = QPushButton("Remove All")
        clear_bm_btn.clicked.connect(self.remove_all_bookmarks)
        bm_btn_layout.addWidget(add_bm_btn)
        bm_btn_layout.addWidget(remove_bm_btn)
        bm_btn_layout.addWidget(clear_bm_btn)
        bookmarks_layout.addLayout(bm_btn_layout)

        bookmarks_tab.setLayout(bookmarks_layout)
        self.tabs.addTab(bookmarks_tab, "Bookmarks")

        # 2. Appearance & Liquid Glass Tab
        ui_tab = QWidget()
        ui_layout = QVBoxLayout()

        theme_group = QGroupBox("Liquid Glass & Toolbar")
        theme_form = QFormLayout()

        self.dark_checkbox = QCheckBox("Enable Night Mode (Dark Liquid Glass + Dark Web Pages)")
        self.dark_checkbox.setChecked(self.browser_window.dark_mode)
        theme_form.addRow("Theme:", self.dark_checkbox)

        self.show_bookmarks_checkbox = QCheckBox("Show Bookmarks Bar")
        self.show_bookmarks_checkbox.setChecked(self.browser_window.show_bookmarks_bar)
        theme_form.addRow("Bookmarks Bar:", self.show_bookmarks_checkbox)

        self.zoom_spin = QDoubleSpinBox()
        self.zoom_spin.setRange(0.5, 3.0)
        self.zoom_spin.setSingleStep(0.1)
        self.zoom_spin.setValue(self.browser_window.default_zoom)
        theme_form.addRow("Default Page Zoom:", self.zoom_spin)

        self.omnibar_height_spin = QSpinBox()
        self.omnibar_height_spin.setRange(28, 52)
        self.omnibar_height_spin.setValue(self.browser_window.omnibar_height)
        self.omnibar_height_spin.setSuffix(" px")
        theme_form.addRow("Omnibar Height:", self.omnibar_height_spin)

        save_ui_btn = QPushButton("Apply Appearance Settings")
        save_ui_btn.clicked.connect(self.save_ui_settings)
        theme_form.addRow(save_ui_btn)

        theme_group.setLayout(theme_form)
        ui_layout.addWidget(theme_group)
        ui_layout.addStretch()
        ui_tab.setLayout(ui_layout)
        self.tabs.addTab(ui_tab, "Liquid Glass")

        # 3. Browsing, Media & Device APIs Tab
        media_tab = QWidget()
        media_layout = QVBoxLayout()
        media_group = QGroupBox("Page, Media & WebUSB/Bluetooth/Serial/HID")
        media_box = QVBoxLayout()

        self.autoload_images_cb = QCheckBox("Automatically load images")
        self.autoload_images_cb.setChecked(self.browser_window.autoload_images)
        media_box.addWidget(self.autoload_images_cb)

        self.autoplay_gesture_cb = QCheckBox("Require user click/gesture before autoplaying media")
        self.autoplay_gesture_cb.setChecked(self.browser_window.playback_requires_gesture)
        media_box.addWidget(self.autoplay_gesture_cb)

        self.js_popups_cb = QCheckBox("Allow JavaScript popups / new windows")
        self.js_popups_cb.setChecked(self.browser_window.js_can_open_windows)
        media_box.addWidget(self.js_popups_cb)

        self.canvas_read_cb = QCheckBox("Allow HTML5 Canvas pixel readback")
        self.canvas_read_cb.setChecked(self.browser_window.reading_from_canvas)
        media_box.addWidget(self.canvas_read_cb)

        self.dns_prefetch_cb = QCheckBox("Enable DNS prefetching")
        self.dns_prefetch_cb.setChecked(self.browser_window.dns_prefetch)
        media_box.addWidget(self.dns_prefetch_cb)

        self.hw_apis_cb = QCheckBox("Allow WebUSB, WebBluetooth, WebSerial & WebHID device access")
        self.hw_apis_cb.setChecked(self.browser_window.allow_hardware_apis)
        media_box.addWidget(self.hw_apis_cb)

        save_media_btn = QPushButton("Save Browsing & Device Settings")
        save_media_btn.clicked.connect(self.save_media_settings)
        media_box.addWidget(save_media_btn)

        media_group.setLayout(media_box)
        media_layout.addWidget(media_group)
        media_layout.addStretch()
        media_tab.setLayout(media_layout)
        self.tabs.addTab(media_tab, "Media & Devices")

        # 4. Search, Extensions, Flash & WebSockets Tab
        search_tab = QWidget()
        search_layout = QVBoxLayout()
        search_group = QGroupBox("Default Search Engine")
        search_form = QFormLayout()

        self.engine_combo = QComboBox()
        self.engine_combo.addItems(list(SEARCH_ENGINES.keys()))
        if self.browser_window.search_engine in SEARCH_ENGINES:
            self.engine_combo.setCurrentText(self.browser_window.search_engine)
        search_form.addRow("Search Engine:", self.engine_combo)

        save_engine_btn = QPushButton("Save Search Engine")
        save_engine_btn.clicked.connect(self.save_search_engine)
        search_form.addRow(save_engine_btn)

        search_group.setLayout(search_form)
        search_layout.addWidget(search_group)

        tools_group = QGroupBox("Extensions, WebSockets & Flash Player")
        tools_box = QVBoxLayout()
        open_ext_btn = QPushButton("Manage Extensions (Manifest V3 & UserScripts)...")
        open_ext_btn.clicked.connect(self.browser_window.open_extensions_dialog)
        open_ws_btn = QPushButton("Open WebSocket Client Console...")
        open_ws_btn.clicked.connect(self.browser_window.open_websocket_console)
        open_swf_btn = QPushButton("Open Local .swf File (Ruffle)...")
        open_swf_btn.clicked.connect(self.browser_window.open_local_swf_dialog)
        clear_ruffle_btn = QPushButton("Clear Ruffle Temporary Files")
        clear_ruffle_btn.clicked.connect(self.clear_ruffle_files)
        tools_box.addWidget(open_ext_btn)
        tools_box.addWidget(open_ws_btn)
        tools_box.addWidget(open_swf_btn)
        tools_box.addWidget(clear_ruffle_btn)
        tools_group.setLayout(tools_box)
        search_layout.addWidget(tools_group)

        search_layout.addStretch()
        search_tab.setLayout(search_layout)
        self.tabs.addTab(search_tab, "Tools & Search")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def populate_bookmark_list(self):
        self.bookmark_list.clear()
        for idx, bm in enumerate(self.browser_window.bookmarks):
            item = QListWidgetItem(f"{bm.get('title', 'Bookmark')} — {bm.get('url', '')}")
            item.setData(Qt.ItemDataRole.UserRole, idx)
            self.bookmark_list.addItem(item)

    def add_bookmark_from_dialog(self):
        self.browser_window.add_current_bookmark(show_popup=False)
        self.populate_bookmark_list()

    def remove_selected_bookmark(self):
        selected = self.bookmark_list.currentItem()
        if not selected:
            return
        idx = selected.data(Qt.ItemDataRole.UserRole)
        if isinstance(idx, int) and 0 <= idx < len(self.browser_window.bookmarks):
            self.browser_window.bookmarks.pop(idx)
            self.browser_window.save_bookmarks()
            self.browser_window.rebuild_bookmark_bar()
            self.populate_bookmark_list()

    def remove_all_bookmarks(self):
        self.browser_window.bookmarks.clear()
        self.browser_window.save_bookmarks()
        self.browser_window.rebuild_bookmark_bar()
        self.populate_bookmark_list()

    def save_ui_settings(self):
        self.browser_window.dark_mode = self.dark_checkbox.isChecked()
        self.browser_window.show_bookmarks_bar = self.show_bookmarks_checkbox.isChecked()
        self.browser_window.default_zoom = self.zoom_spin.value()
        self.browser_window.omnibar_height = self.omnibar_height_spin.value()
        self.browser_window.apply_ui_settings()
        self.browser_window.apply_engine_settings()
        self.browser_window.save_config()
        QMessageBox.information(self, "Saved", "Appearance settings updated.")

    def save_media_settings(self):
        self.browser_window.autoload_images = self.autoload_images_cb.isChecked()
        self.browser_window.playback_requires_gesture = self.autoplay_gesture_cb.isChecked()
        self.browser_window.js_can_open_windows = self.js_popups_cb.isChecked()
        self.browser_window.reading_from_canvas = self.canvas_read_cb.isChecked()
        self.browser_window.dns_prefetch = self.dns_prefetch_cb.isChecked()
        self.browser_window.allow_hardware_apis = self.hw_apis_cb.isChecked()
        self.browser_window.apply_engine_settings()
        self.browser_window.save_config()
        QMessageBox.information(self, "Saved", "Media and device settings updated.")

    def save_search_engine(self):
        self.browser_window.search_engine = self.engine_combo.currentText()
        self.browser_window.save_config()
        QMessageBox.information(self, "Saved", f"Search engine set to {self.browser_window.search_engine}.")

    def clear_ruffle_files(self):
        self.browser_window.ruffle_host.clear_cache()
        QMessageBox.information(self, "Cleared", "Ruffle temporary SWF files cleared.")


class SecurityDialog(QDialog):
    """PIN-Protected Lock Settings: PIN, Anti-Porn Filter, Active Sessions, and Privacy/Data."""

    def __init__(self, browser_window, parent=None):
        super().__init__(parent)
        self.browser_window = browser_window
        self.setWindowTitle("SiBrowser - Lock & Security Settings")
        self.resize(600, 500)
        self.setModal(True)

        layout = QVBoxLayout()
        self.tabs = QTabWidget()

        pin_tab = QWidget()
        pin_layout = QVBoxLayout()

        pin_group = QGroupBox("PIN & Lock Rules")
        pin_form = QFormLayout()

        change_pin_btn = QPushButton("Change 4-Digit PIN")
        change_pin_btn.clicked.connect(self.change_pin_action)
        pin_form.addRow("Passcode:", change_pin_btn)

        self.timeout_spinner = QSpinBox()
        self.timeout_spinner.setRange(1, 120)
        self.timeout_spinner.setValue(self.browser_window.timeout_minutes)
        self.timeout_spinner.setSuffix(" minutes")
        pin_form.addRow("Unlock duration:", self.timeout_spinner)

        self.pin_required_cb = QCheckBox("Require 4-digit PIN for external domains")
        self.pin_required_cb.setChecked(self.browser_window.pin_required)
        pin_form.addRow("Domain Lock:", self.pin_required_cb)

        save_lock_btn = QPushButton("Save Lock Policy")
        save_lock_btn.clicked.connect(self.save_lock_policy)
        pin_form.addRow(save_lock_btn)

        pin_group.setLayout(pin_form)
        pin_layout.addWidget(pin_group)
        pin_layout.addStretch()
        pin_tab.setLayout(pin_layout)
        self.tabs.addTab(pin_tab, "PIN & Lock")

        filter_tab = QWidget()
        filter_layout = QVBoxLayout()

        self.anti_porn_cb = QCheckBox("Enable Anti-Porn / Adult Content Blocker (PIN-Locked)")
        self.anti_porn_cb.setChecked(self.browser_window.anti_porn_enabled)
        filter_layout.addWidget(self.anti_porn_cb)

        filter_layout.addWidget(QLabel("Blocked Adult Domains:"))
        self.blocked_domains_list = QListWidget()
        self.populate_blocked_domains()
        filter_layout.addWidget(self.blocked_domains_list)

        add_block_row = QHBoxLayout()
        self.new_block_domain_input = QLineEdit()
        self.new_block_domain_input.setPlaceholderText("Add domain to block (e.g. badsite.com)")
        add_block_btn = QPushButton("Add Domain")
        add_block_btn.clicked.connect(self.add_blocked_domain)
        rem_block_btn = QPushButton("Remove Selected")
        rem_block_btn.clicked.connect(self.remove_blocked_domain)
        add_block_row.addWidget(self.new_block_domain_input)
        add_block_row.addWidget(add_block_btn)
        add_block_row.addWidget(rem_block_btn)
        filter_layout.addLayout(add_block_row)

        save_filter_btn = QPushButton("Save Anti-Porn Filter Settings")
        save_filter_btn.clicked.connect(self.save_filter_settings)
        filter_layout.addWidget(save_filter_btn)

        filter_tab.setLayout(filter_layout)
        self.tabs.addTab(filter_tab, "Anti-Porn Filter")

        sessions_tab = QWidget()
        sessions_layout = QVBoxLayout()
        sessions_layout.addWidget(QLabel("Currently Unlocked Websites:"))
        self.domain_list = QListWidget()
        self.populate_domain_list()
        sessions_layout.addWidget(self.domain_list)

        allow_row = QHBoxLayout()
        self.allow_domain_input = QLineEdit()
        self.allow_domain_input.setPlaceholderText("Domain to unlock now (e.g. example.com)")
        unlock_now_btn = QPushButton("Unlock Domain")
        unlock_now_btn.clicked.connect(self.unlock_domain_manual)
        allow_row.addWidget(self.allow_domain_input)
        allow_row.addWidget(unlock_now_btn)
        sessions_layout.addLayout(allow_row)

        btn_layout = QHBoxLayout()
        revoke_btn = QPushButton("Revoke Selected")
        revoke_btn.clicked.connect(self.revoke_selected_domain)
        revoke_all_btn = QPushButton("Revoke All Domains")
        revoke_all_btn.clicked.connect(self.revoke_all_domains)
        btn_layout.addWidget(revoke_btn)
        btn_layout.addWidget(revoke_all_btn)
        sessions_layout.addLayout(btn_layout)

        sessions_tab.setLayout(sessions_layout)
        self.tabs.addTab(sessions_tab, "Active Sessions")

        privacy_tab = QWidget()
        privacy_layout = QVBoxLayout()
        privacy_group = QGroupBox("Script & Content Security")
        privacy_box = QVBoxLayout()

        self.js_enabled_cb = QCheckBox("Enable JavaScript execution")
        self.js_enabled_cb.setChecked(self.browser_window.js_enabled)
        privacy_box.addWidget(self.js_enabled_cb)

        self.js_clipboard_cb = QCheckBox("Allow JavaScript clipboard write access")
        self.js_clipboard_cb.setChecked(self.browser_window.js_can_access_clipboard)
        privacy_box.addWidget(self.js_clipboard_cb)

        self.insecure_content_cb = QCheckBox("Allow mixed/insecure content on HTTPS pages")
        self.insecure_content_cb.setChecked(self.browser_window.allow_insecure_content)
        privacy_box.addWidget(self.insecure_content_cb)

        self.local_remote_cb = QCheckBox("Allow local content to access remote URLs")
        self.local_remote_cb.setChecked(self.browser_window.local_can_access_remote)
        privacy_box.addWidget(self.local_remote_cb)

        save_priv_btn = QPushButton("Save Security Flags")
        save_priv_btn.clicked.connect(self.save_security_flags)
        privacy_box.addWidget(save_priv_btn)

        privacy_group.setLayout(privacy_box)
        privacy_layout.addWidget(privacy_group)

        wipe_group = QGroupBox("Data Cleanup")
        wipe_row = QHBoxLayout()
        wipe_history_btn = QPushButton("Wipe Browsing History")
        wipe_history_btn.clicked.connect(self.wipe_history)
        wipe_cache_btn = QPushButton("Clear Profile HTTP Cache")
        wipe_cache_btn.clicked.connect(self.wipe_http_cache)
        wipe_row.addWidget(wipe_history_btn)
        wipe_row.addWidget(wipe_cache_btn)
        wipe_group.setLayout(wipe_row)
        privacy_layout.addWidget(wipe_group)

        privacy_layout.addStretch()
        privacy_tab.setLayout(privacy_layout)
        self.tabs.addTab(privacy_tab, "Privacy & Data")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def populate_blocked_domains(self):
        self.blocked_domains_list.clear()
        for d in sorted(self.browser_window.blocked_adult_domains):
            self.blocked_domains_list.addItem(d)

    def add_blocked_domain(self):
        raw = self.new_block_domain_input.text().strip().lower()
        if raw.startswith(("http://", "https://")):
            raw = urlparse(raw).hostname or ""
        if raw.startswith("www."):
            raw = raw[4:]
        if raw and raw not in self.browser_window.blocked_adult_domains:
            self.browser_window.blocked_adult_domains.append(raw)
            self.new_block_domain_input.clear()
            self.populate_blocked_domains()

    def remove_blocked_domain(self):
        item = self.blocked_domains_list.currentItem()
        if item and item.text() in self.browser_window.blocked_adult_domains:
            self.browser_window.blocked_adult_domains.remove(item.text())
            self.populate_blocked_domains()

    def save_filter_settings(self):
        self.browser_window.anti_porn_enabled = self.anti_porn_cb.isChecked()
        self.browser_window.save_config()
        QMessageBox.information(self, "Saved", "Anti-Porn filter settings updated.")

    def populate_domain_list(self):
        self.domain_list.clear()
        current_time = time.time()
        for domain, expiration in list(self.browser_window.approved_domains.items()):
            if current_time >= expiration:
                del self.browser_window.approved_domains[domain]
            else:
                remaining_sec = int(expiration - current_time)
                item = QListWidgetItem(f"{domain} — Expires in {remaining_sec // 60}m {remaining_sec % 60}s")
                item.setData(Qt.ItemDataRole.UserRole, domain)
                self.domain_list.addItem(item)

    def unlock_domain_manual(self):
        raw = self.allow_domain_input.text().strip().lower()
        if raw.startswith(("http://", "https://")):
            raw = urlparse(raw).hostname or ""
        if raw.startswith("www."):
            raw = raw[4:]
        if raw:
            self.browser_window.approve_domain(raw)
            self.allow_domain_input.clear()
            self.populate_domain_list()

    def revoke_selected_domain(self):
        selected = self.domain_list.currentItem()
        if selected:
            domain = selected.data(Qt.ItemDataRole.UserRole)
            self.browser_window.approved_domains.pop(domain, None)
            self.populate_domain_list()

    def revoke_all_domains(self):
        self.browser_window.approved_domains.clear()
        self.populate_domain_list()

    def change_pin_action(self):
        new_pin_dialog = PinSetupDialog("Change PIN", "Enter your NEW 4-digit PIN:", self)
        if new_pin_dialog.exec() == QDialog.DialogCode.Accepted and new_pin_dialog.pin:
            self.browser_window.stored_pin_hash = hash_pin(new_pin_dialog.pin)
            self.browser_window.save_config()
            QMessageBox.information(self, "Success", "PIN updated successfully!")

    def save_lock_policy(self):
        self.browser_window.timeout_minutes = self.timeout_spinner.value()
        self.browser_window.pin_required = self.pin_required_cb.isChecked()
        self.browser_window.save_config()
        QMessageBox.information(self, "Success", "Lock policy updated.")

    def save_security_flags(self):
        self.browser_window.js_enabled = self.js_enabled_cb.isChecked()
        self.browser_window.js_can_access_clipboard = self.js_clipboard_cb.isChecked()
        self.browser_window.allow_insecure_content = self.insecure_content_cb.isChecked()
        self.browser_window.local_can_access_remote = self.local_remote_cb.isChecked()
        self.browser_window.apply_engine_settings()
        self.browser_window.save_config()
        QMessageBox.information(self, "Success", "Security flags applied.")

    def wipe_history(self):
        self.browser_window.history = []
        self.browser_window.save_history()
        QMessageBox.information(self, "Cleared", "Browsing history wiped.")

    def wipe_http_cache(self):
        self.browser_window.web_profile.clearHttpCache()
        QMessageBox.information(self, "Cleared", "Profile HTTP cache cleared.")


class SecureWebPage(QWebEnginePage):
    """Custom web page handling anti-porn filtering, PIN authorization, SWF Ruffle routing, and WebUSB/device APIs."""

    def __init__(self, profile, browser_view, browser_window):
        super().__init__(profile)
        self.browser_view = browser_view
        self.browser_window = browser_window
        self.featurePermissionRequested.connect(self.handle_feature_permission)

    def handle_feature_permission(self, security_origin, feature):
        hw_names = ("WebUsb", "WebBluetooth", "WebSerial", "WebHid", "ClipboardReadWrite")
        policy_grant = getattr(
            QWebEnginePage.PermissionPolicy, "PermissionGrantedByUser", None
        )
        if policy_grant is None:
            return
        for name in hw_names:
            feat_enum = getattr(QWebEnginePage.Feature, name, None)
            if feat_enum is not None and feature == feat_enum:
                if self.browser_window.allow_hardware_apis or name == "ClipboardReadWrite":
                    self.setFeaturePermission(security_origin, feature, policy_grant)
                return

    def acceptNavigationRequest(self, url, nav_type, isMainFrame):
        if isMainFrame:
            domain = get_clean_domain(url)
            if self.browser_window.is_blocked_adult_target(url.toString(), domain):
                QTimer.singleShot(0, lambda: self.browser_window.show_blocked_notice(self.browser_view, domain or url.toString()))
                return False

            path_lower = (url.path() or "").lower()
            if path_lower.endswith(".swf") and url.host() != "127.0.0.1":
                if domain and not self.browser_window.is_domain_approved(domain):
                    QTimer.singleShot(
                        0, lambda: self.browser_window.prompt_and_open_swf(self.browser_view, url, domain)
                    )
                    return False
                QTimer.singleShot(0, lambda: self.browser_window.open_remote_swf(self.browser_view, url.toString()))
                return False

            if not domain or url.scheme() in ["about", "qthelp", "qrc", "file", "chrome"]:
                return True
            if self.browser_window.is_domain_approved(domain):
                return True
            QTimer.singleShot(0, lambda: self.browser_window.prompt_and_navigate(self.browser_view, url, domain))
            return False
        return super().acceptNavigationRequest(url, nav_type, isMainFrame)


class SiBrowser(QMainWindow):
    def __init__(self, config_data):
        super().__init__()
        self.stored_pin_hash = config_data.get("pin_hash")
        self.timeout_minutes = config_data.get("timeout_minutes", 15)
        self.pin_required = config_data.get("pin_required", True)
        self.dark_mode = config_data.get("dark_mode", False)
        self.show_bookmarks_bar = config_data.get("show_bookmarks_bar", True)
        self.default_zoom = config_data.get("default_zoom", 1.0)
        self.omnibar_height = config_data.get("omnibar_height", 34)
        self.search_engine = config_data.get("search_engine", "DuckDuckGo HTML")

        # Anti-porn filter config
        self.anti_porn_enabled = config_data.get("anti_porn_enabled", True)
        self.blocked_adult_domains = list(
            config_data.get("blocked_adult_domains", DEFAULT_BLOCKED_ADULT_DOMAINS)
        )
        self.blocked_keywords = list(
            config_data.get("blocked_keywords", DEFAULT_BLOCKED_KEYWORDS)
        )

        # Media, hardware & security flags
        self.autoload_images = config_data.get("autoload_images", True)
        self.playback_requires_gesture = config_data.get("playback_requires_gesture", False)
        self.js_can_open_windows = config_data.get("js_can_open_windows", True)
        self.reading_from_canvas = config_data.get("reading_from_canvas", True)
        self.dns_prefetch = config_data.get("dns_prefetch", False)
        self.allow_hardware_apis = config_data.get("allow_hardware_apis", True)
        self.js_enabled = config_data.get("js_enabled", True)
        self.js_can_access_clipboard = config_data.get("js_can_access_clipboard", False)
        self.allow_insecure_content = config_data.get("allow_insecure_content", False)
        self.local_can_access_remote = config_data.get("local_can_access_remote", False)

        self.approved_domains = {}
        self.history = self.load_history()
        self.bookmarks = self.load_bookmarks()
        self.pin_dialog_open = False
        self.ruffle_host = RuffleHost()

        # Set up persistent profile + network request interceptor
        os.makedirs(PROFILE_DIR, exist_ok=True)
        self.web_profile = QWebEngineProfile("SiBrowserProfile", self)
        self.web_profile.setPersistentStoragePath(PROFILE_DIR)
        self.web_profile.setCachePath(os.path.join(PROFILE_DIR, "cache"))
        self.web_profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        self.interceptor = AntiPornInterceptor(self)
        self.web_profile.setUrlRequestInterceptor(self.interceptor)
        self.reload_injected_scripts()

        # Konami code tracking
        self.konami_progress = 0
        self.konami_code = [
            Qt.Key.Key_Up, Qt.Key.Key_Up,
            Qt.Key.Key_Down, Qt.Key.Key_Down,
            Qt.Key.Key_Left, Qt.Key.Key_Right,
            Qt.Key.Key_Left, Qt.Key.Key_Right,
            Qt.Key.Key_B, Qt.Key.Key_A,
        ]

        self.setWindowTitle("SiBrowser")
        self.resize(1200, 850)

        # Central container with rounded Liquid Glass header + tabs
        central = QWidget()
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(8, 8, 8, 8)
        root_layout.setSpacing(6)

        self.glass_header = QFrame()
        self.glass_header.setObjectName("glassHeader")
        header_layout = QVBoxLayout(self.glass_header)
        header_layout.setContentsMargins(8, 6, 8, 6)
        header_layout.setSpacing(4)

        # Navigation Toolbar (icon-only buttons)
        navbar = QToolBar("Navigation")
        navbar.setMovable(False)
        navbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        header_layout.addWidget(navbar)

        back_btn = QAction("←", self)
        back_btn.setToolTip("Back")
        back_btn.triggered.connect(lambda: self.current_browser().back() if self.current_browser() else None)
        navbar.addAction(back_btn)

        forward_btn = QAction("→", self)
        forward_btn.setToolTip("Forward")
        forward_btn.triggered.connect(lambda: self.current_browser().forward() if self.current_browser() else None)
        navbar.addAction(forward_btn)

        reload_btn = QAction("🔄", self)
        reload_btn.setToolTip("Reload")
        reload_btn.triggered.connect(lambda: self.current_browser().reload() if self.current_browser() else None)
        navbar.addAction(reload_btn)

        self.omnibar = QLineEdit()
        self.omnibar.setPlaceholderText("Search or enter URL (http, https, ws, wss)...")
        self.omnibar.setMinimumHeight(self.omnibar_height)
        self.omnibar.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.omnibar.returnPressed.connect(self.navigate_omnibar)
        navbar.addWidget(self.omnibar)

        ext_btn = QAction("🧩", self)
        ext_btn.setToolTip("Extensions")
        ext_btn.triggered.connect(self.open_extensions_dialog)
        navbar.addAction(ext_btn)

        ws_btn = QAction("🔌", self)
        ws_btn.setToolTip("WebSocket Console")
        ws_btn.triggered.connect(self.open_websocket_console)
        navbar.addAction(ws_btn)

        flash_btn = QAction("⚡", self)
        flash_btn.setToolTip("Open Local Flash (.swf) File")
        flash_btn.triggered.connect(self.open_local_swf_dialog)
        navbar.addAction(flash_btn)

        zoom_in_btn = QAction("🔍+", self)
        zoom_in_btn.setToolTip("Zoom In")
        zoom_in_btn.triggered.connect(self.zoom_in)
        navbar.addAction(zoom_in_btn)

        zoom_out_btn = QAction("🔍-", self)
        zoom_out_btn.setToolTip("Zoom Out")
        zoom_out_btn.triggered.connect(self.zoom_out)
        navbar.addAction(zoom_out_btn)

        self.theme_btn = QAction("🌙" if not self.dark_mode else "☀️", self)
        self.theme_btn.setToolTip("Toggle Day / Night Liquid Glass")
        self.theme_btn.triggered.connect(lambda: self.toggle_theme(self.theme_btn))
        navbar.addAction(self.theme_btn)

        new_tab_btn = QAction("➕", self)
        new_tab_btn.setToolTip("New Tab")
        new_tab_btn.triggered.connect(lambda: self.add_new_tab())
        navbar.addAction(new_tab_btn)

        history_btn = QAction("📜", self)
        history_btn.setToolTip("History")
        history_btn.triggered.connect(self.open_history)
        navbar.addAction(history_btn)

        settings_btn = QAction("⚙️", self)
        settings_btn.setToolTip("Settings")
        settings_btn.triggered.connect(self.open_settings)
        navbar.addAction(settings_btn)

        lock_btn = QAction("🔒", self)
        lock_btn.setToolTip("Lock, Anti-Porn & Security Settings (PIN Required)")
        lock_btn.triggered.connect(self.open_security_settings)
        navbar.addAction(lock_btn)

        # Bookmarks Toolbar inside the rounded glass header
        self.bookmarkbar = QToolBar("Bookmarks")
        self.bookmarkbar.setMovable(False)
        self.bookmarkbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly)
        header_layout.addWidget(self.bookmarkbar)
        self.rebuild_bookmark_bar()

        root_layout.addWidget(self.glass_header)

        # Tabs
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)
        root_layout.addWidget(self.tabs, 1)

        self.setCentralWidget(central)

        self.apply_ui_settings()
        self.apply_engine_settings()
        self.add_new_tab()

        # Auto-open DuckDuckGo HTML right after the browser finishes loading
        QTimer.singleShot(150, self.auto_open_homepage)

    def is_blocked_adult_target(self, raw_text, domain=""):
        if not self.anti_porn_enabled:
            return False
        d = (domain or "").lower().strip()
        if d.startswith("www."):
            d = d[4:]
        for blocked in self.blocked_adult_domains:
            b = blocked.lower().strip()
            if d == b or d.endswith("." + b):
                return True
        lowered = (raw_text or "").lower()
        for kw in self.blocked_keywords:
            if kw and kw.lower() in lowered:
                return True
        return False

    def show_blocked_notice(self, browser_view, target_label):
        QMessageBox.warning(
            self,
            "Blocked by Anti-Porn Filter",
            f"Access to '{target_label}' was blocked by SiBrowser's content filter.",
        )
        if browser_view:
            browser_view.setUrl(QUrl("about:blank"))

    def reload_injected_scripts(self):
        os.makedirs(USERSCRIPTS_DIR, exist_ok=True)
        scripts = self.web_profile.scripts()
        scripts.clear()

        if self.dark_mode:
            dark_script = QWebEngineScript()
            dark_script.setName("SiBrowserDarkMode")
            dark_script.setSourceCode(DARK_PAGE_JS)
            dark_script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentCreation)
            dark_script.setWorldId(QWebEngineScript.ScriptWorldId.ApplicationWorld)
            dark_script.setRunsOnSubFrames(True)
            scripts.insert(dark_script)

        for fname in sorted(os.listdir(USERSCRIPTS_DIR)):
            if not fname.endswith(".js"):
                continue
            full_path = os.path.join(USERSCRIPTS_DIR, fname)
            try:
                with open(full_path, "r", encoding="utf-8") as f:
                    code = f.read()
                script = QWebEngineScript()
                script.setName(f"UserScript_{fname}")
                script.setSourceCode(code)
                script.setInjectionPoint(QWebEngineScript.InjectionPoint.DocumentReady)
                script.setWorldId(QWebEngineScript.ScriptWorldId.MainWorld)
                script.setRunsOnSubFrames(False)
                scripts.insert(script)
            except Exception:
                pass

    def apply_page_theme_to_open_tabs(self):
        self.reload_injected_scripts()
        js_code = DARK_PAGE_JS if self.dark_mode else LIGHT_PAGE_JS
        bg_color = Qt.GlobalColor.black if self.dark_mode else Qt.GlobalColor.white
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, QWebEngineView):
                widget.page().setBackgroundColor(bg_color)
                widget.page().runJavaScript(js_code)

    def open_extensions_dialog(self):
        dlg = ExtensionsDialog(self, self)
        dlg.exec()

    def auto_open_homepage(self):
        target = QUrl(AUTO_OPEN_URL)
        browser = self.current_browser()
        if not browser:
            return
        domain = get_clean_domain(target)
        if domain and not self.is_domain_approved(domain):
            self.prompt_and_navigate(browser, target, domain)
        else:
            browser.setUrl(target)

    def open_websocket_console(self):
        current_text = self.omnibar.text().strip()
        initial_ws = current_text if current_text.startswith(("ws://", "wss://")) else ""
        dlg = WebSocketClientDialog(initial_ws, self)
        dlg.exec()

    def apply_ui_settings(self):
        self.setStyleSheet(LIQUID_GLASS_DARK if self.dark_mode else LIQUID_GLASS_LIGHT)
        self.theme_btn.setText("☀️" if self.dark_mode else "🌙")
        self.bookmarkbar.setVisible(self.show_bookmarks_bar)
        self.omnibar.setMinimumHeight(self.omnibar_height)
        for i in range(self.tabs.count()):
            widget = self.tabs.widget(i)
            if isinstance(widget, QWebEngineView):
                widget.setZoomFactor(self.default_zoom)
        self.apply_page_theme_to_open_tabs()

    def apply_engine_settings(self):
        settings = self.web_profile.settings()
        settings.setAttribute(QWebEngineSettings.WebAttribute.AutoLoadImages, self.autoload_images)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.PlaybackRequiresUserGesture, self.playback_requires_gesture
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanOpenWindows, self.js_can_open_windows
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.ReadingFromCanvasEnabled, self.reading_from_canvas
        )
        settings.setAttribute(QWebEngineSettings.WebAttribute.DnsPrefetchEnabled, self.dns_prefetch)
        settings.setAttribute(QWebEngineSettings.WebAttribute.JavascriptEnabled, self.js_enabled)
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.JavascriptCanAccessClipboard, self.js_can_access_clipboard
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.AllowRunningInsecureContent, self.allow_insecure_content
        )
        settings.setAttribute(
            QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, self.local_can_access_remote
        )
        force_dark = getattr(QWebEngineSettings.WebAttribute, "ForceDarkMode", None)
        if force_dark is not None:
            settings.setAttribute(force_dark, self.dark_mode)

    def build_search_url(self, query):
        template = SEARCH_ENGINES.get(self.search_engine, SEARCH_ENGINES["DuckDuckGo HTML"])
        return QUrl(template.format(q=quote_plus(query)))

    def open_local_swf_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Flash File", "", "Flash SWF Files (*.swf);;All Files (*)"
        )
        if file_path:
            player_url = self.ruffle_host.player_url_for_file(file_path)
            browser = self.current_browser()
            if browser:
                browser.setUrl(player_url)
            else:
                self.add_new_tab(player_url, "Flash Player")

    def open_remote_swf(self, browser_view, swf_url_str):
        player_url = self.ruffle_host.player_url_for_remote_swf(swf_url_str)
        browser_view.setUrl(player_url)

    def prompt_and_open_swf(self, browser_view, url, domain):
        if not self.pin_required:
            self.open_remote_swf(browser_view, url.toString())
            return
        if self.pin_dialog_open:
            return
        self.pin_dialog_open = True
        try:
            dialog = PinEntryDialog(
                f"Flash content requires approval for {self.timeout_minutes} mins:\n<b>{domain}</b>", self
            )
            if dialog.exec() == QDialog.DialogCode.Accepted:
                entered_pin = dialog.get_pin()
                if hash_pin(entered_pin) == self.stored_pin_hash:
                    self.approve_domain(domain)
                    self.open_remote_swf(browser_view, url.toString())
                else:
                    QMessageBox.critical(self, "Access Denied", "Incorrect PIN.")
                    browser_view.setUrl(QUrl("about:blank"))
            else:
                browser_view.setUrl(QUrl("about:blank"))
        finally:
            self.pin_dialog_open = False

    def load_history(self):
        if os.path.exists(HISTORY_FILE):
            try:
                with open(HISTORY_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return []

    def save_history(self):
        try:
            with open(HISTORY_FILE, "w") as f:
                json.dump(self.history, f)
        except Exception:
            pass

    def load_bookmarks(self):
        if os.path.exists(BOOKMARKS_FILE):
            try:
                with open(BOOKMARKS_FILE, "r") as f:
                    return json.load(f)
            except Exception:
                pass
        return [
            {"title": "DuckDuckGo", "url": "https://html.duckduckgo.com/html/"},
            {"title": "GitHub", "url": "https://www.github.com"},
        ]

    def save_bookmarks(self):
        try:
            with open(BOOKMARKS_FILE, "w") as f:
                json.dump(self.bookmarks, f)
        except Exception:
            pass

    def rebuild_bookmark_bar(self):
        self.bookmarkbar.clear()
        add_bm_action = QAction("⭐", self)
        add_bm_action.setToolTip("Add Bookmark")
        add_bm_action.triggered.connect(self.add_current_bookmark)
        self.bookmarkbar.addAction(add_bm_action)
        self.bookmarkbar.addSeparator()

        for bm in self.bookmarks:
            action = QAction(bm["title"], self)
            action.setToolTip(bm["url"])
            action.triggered.connect(lambda checked, u=bm["url"]: self.open_bookmark(u))
            self.bookmarkbar.addAction(action)

    def add_current_bookmark(self, show_popup=True):
        browser = self.current_browser()
        if browser:
            url = browser.url().toString()
            title = browser.title() or url
            if url and not url.startswith("about:"):
                self.bookmarks.append({"title": title[:15], "url": url})
                self.save_bookmarks()
                self.rebuild_bookmark_bar()
                if show_popup:
                    QMessageBox.information(self, "Bookmarked", f"Added {title} to bookmarks!")

    def open_bookmark(self, url_str):
        target_url = QUrl(url_str)
        domain = get_clean_domain(target_url)
        if self.is_blocked_adult_target(url_str, domain):
            self.show_blocked_notice(self.current_browser(), domain or url_str)
            return
        if domain and not self.is_domain_approved(domain):
            self.prompt_and_navigate(self.current_browser(), target_url, domain)
        else:
            self.current_browser().setUrl(target_url)

    def zoom_in(self):
        browser = self.current_browser()
        if browser:
            browser.setZoomFactor(min(browser.zoomFactor() + 0.1, 3.0))

    def zoom_out(self):
        browser = self.current_browser()
        if browser:
            browser.setZoomFactor(max(browser.zoomFactor() - 0.1, 0.5))

    def toggle_theme(self, action):
        self.dark_mode = not self.dark_mode
        action.setText("☀️" if self.dark_mode else "🌙")
        self.apply_ui_settings()
        self.apply_engine_settings()
        self.save_config()

    def save_config(self):
        data = {
            "pin_hash": self.stored_pin_hash,
            "timeout_minutes": self.timeout_minutes,
            "pin_required": self.pin_required,
            "dark_mode": self.dark_mode,
            "show_bookmarks_bar": self.show_bookmarks_bar,
            "default_zoom": self.default_zoom,
            "omnibar_height": self.omnibar_height,
            "search_engine": self.search_engine,
            "anti_porn_enabled": self.anti_porn_enabled,
            "blocked_adult_domains": self.blocked_adult_domains,
            "blocked_keywords": self.blocked_keywords,
            "autoload_images": self.autoload_images,
            "playback_requires_gesture": self.playback_requires_gesture,
            "js_can_open_windows": self.js_can_open_windows,
            "reading_from_canvas": self.reading_from_canvas,
            "dns_prefetch": self.dns_prefetch,
            "allow_hardware_apis": self.allow_hardware_apis,
            "js_enabled": self.js_enabled,
            "js_can_access_clipboard": self.js_can_access_clipboard,
            "allow_insecure_content": self.allow_insecure_content,
            "local_can_access_remote": self.local_can_access_remote,
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f)

    def keyPressEvent(self, event: QKeyEvent):
        expected_key = self.konami_code[self.konami_progress]
        if event.key() == expected_key:
            self.konami_progress += 1
            if self.konami_progress == len(self.konami_code):
                self.konami_progress = 0
                self.add_new_tab(QUrl("chrome://dino"), "Dino Game")
        else:
            self.konami_progress = 1 if event.key() == self.konami_code[0] else 0
        super().keyPressEvent(event)

    def current_browser(self):
        return self.tabs.currentWidget()

    def add_new_tab(self, qurl=None, title="New Tab"):
        if qurl is None:
            qurl = QUrl("about:blank")

        browser = QWebEngineView()
        browser.setZoomFactor(self.default_zoom)
        page = SecureWebPage(self.web_profile, browser, self)
        page.setBackgroundColor(Qt.GlobalColor.black if self.dark_mode else Qt.GlobalColor.white)
        browser.setPage(page)

        i = self.tabs.addTab(browser, title)
        self.tabs.setCurrentIndex(i)

        browser.urlChanged.connect(lambda q, b=browser: self.handle_url_changed(q, b))
        browser.titleChanged.connect(lambda t, b=browser: self.handle_title_changed(t, b))
        browser.loadFinished.connect(
            lambda ok, b=browser: b.page().runJavaScript(DARK_PAGE_JS if self.dark_mode else LIGHT_PAGE_JS)
        )
        browser.setUrl(qurl)

    def handle_url_changed(self, q, browser):
        domain = get_clean_domain(q)
        if self.is_blocked_adult_target(q.toString(), domain):
            self.show_blocked_notice(browser, domain or q.toString())
            return

        if domain and q.scheme() not in ["about", "qthelp", "qrc", "file", "chrome"]:
            if not self.is_domain_approved(domain):
                if not self.pin_dialog_open:
                    QTimer.singleShot(0, lambda: self.prompt_and_navigate(browser, q, domain))
                return

        if browser == self.current_browser():
            if q.toString().startswith("about:blank") or q.toString().startswith("chrome:"):
                self.omnibar.clear()
            else:
                self.omnibar.setText(q.toString())

        if not q.toString().startswith("chrome:"):
            entry = {"time": time.time(), "url": q.toString(), "title": browser.title() or q.toString()}
            if not self.history or self.history[-1]["url"] != q.toString():
                self.history.append(entry)
                if len(self.history) > 1000:
                    self.history.pop(0)
                self.save_history()

    def handle_title_changed(self, title, browser):
        if browser == self.current_browser():
            idx = self.tabs.indexOf(browser)
            if idx != -1:
                self.tabs.setTabText(idx, title[:15] if title else "New Tab")

    def close_tab(self, i):
        if self.tabs.count() < 2:
            return
        self.tabs.removeTab(i)

    def current_tab_changed(self, i):
        browser = self.current_browser()
        if browser:
            q = browser.url()
            if q.toString().startswith("about:blank") or q.toString().startswith("chrome:"):
                self.omnibar.clear()
            else:
                self.omnibar.setText(q.toString())

    def prompt_and_navigate(self, browser_view, url, domain):
        if not self.pin_required:
            browser_view.setUrl(url)
            return
        if self.pin_dialog_open:
            return
        self.pin_dialog_open = True
        try:
            dialog = PinEntryDialog(
                f"Website requires approval for {self.timeout_minutes} mins:\n<b>{domain}</b>", self
            )
            if dialog.exec() == QDialog.DialogCode.Accepted:
                entered_pin = dialog.get_pin()
                if hash_pin(entered_pin) == self.stored_pin_hash:
                    self.approve_domain(domain)
                    browser_view.setUrl(url)
                else:
                    QMessageBox.critical(self, "Access Denied", "Incorrect PIN.")
                    browser_view.setUrl(QUrl("about:blank"))
            else:
                browser_view.setUrl(QUrl("about:blank"))
        finally:
            self.pin_dialog_open = False

    def navigate_omnibar(self):
        text = self.omnibar.text().strip()
        if not text:
            return

        if text.startswith(("ws://", "wss://")):
            self.open_websocket_console()
            return

        if is_likely_url(text):
            if not text.startswith(("http://", "https://", "chrome://", "about:")):
                text = "https://" + text
            target_url = QUrl(text)
        else:
            if self.is_blocked_adult_target(text):
                self.show_blocked_notice(self.current_browser(), text)
                return
            target_url = self.build_search_url(text)

        domain = get_clean_domain(target_url)
        if self.is_blocked_adult_target(target_url.toString(), domain):
            self.show_blocked_notice(self.current_browser(), domain or target_url.toString())
            return

        if (urlparse(target_url.toString()).path or "").lower().endswith(".swf") and target_url.host() != "127.0.0.1":
            if domain and not self.is_domain_approved(domain):
                self.prompt_and_open_swf(self.current_browser(), target_url, domain)
            else:
                self.open_remote_swf(self.current_browser(), target_url.toString())
            return

        if domain and target_url.scheme() not in ["about", "qthelp", "qrc", "file", "chrome"] and not self.is_domain_approved(domain):
            self.prompt_and_navigate(self.current_browser(), target_url, domain)
        else:
            self.current_browser().setUrl(target_url)

    def is_domain_approved(self, domain):
        if not self.pin_required:
            return True
        if domain in self.approved_domains:
            if time.time() < self.approved_domains[domain]:
                return True
            del self.approved_domains[domain]
        return False

    def approve_domain(self, domain):
        self.approved_domains[domain] = time.time() + (self.timeout_minutes * 60)

    def open_history(self):
        dialog = HistoryDialog(self, self)
        dialog.exec()

    def open_settings(self):
        settings_dialog = SettingsDialog(self, parent=self)
        settings_dialog.exec()

    def open_security_settings(self):
        if self.pin_dialog_open:
            return
        self.pin_dialog_open = True
        unlocked = False
        try:
            dialog = PinEntryDialog("Enter current 4-digit PIN to access lock & security settings:", self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                if hash_pin(dialog.get_pin()) == self.stored_pin_hash:
                    unlocked = True
                else:
                    QMessageBox.critical(self, "Error", "Incorrect current PIN.")
        finally:
            self.pin_dialog_open = False

        if unlocked:
            security_dialog = SecurityDialog(self, parent=self)
            security_dialog.exec()


def main():
    app = QApplication(sys.argv)

    config_data = {}
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                config_data = json.load(f)
        except Exception:
            pass

    if not config_data.get("pin_hash"):
        setup_dialog = PinSetupDialog()
        if setup_dialog.exec() == QDialog.DialogCode.Accepted and setup_dialog.pin:
            config_data["pin_hash"] = hash_pin(setup_dialog.pin)
            config_data["timeout_minutes"] = 15
            config_data["dark_mode"] = False
            with open(CONFIG_FILE, "w") as f:
                json.dump(config_data, f)
        else:
            sys.exit(0)

    window = SiBrowser(config_data)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
