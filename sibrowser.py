import sys
import os
import json
import hashlib
import time
from urllib.parse import quote_plus

# Enable WebUSB feature flag for Chromium before initializing Qt
os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = "--enable-features=WebUSB"

from PyQt6.QtCore import QUrl, Qt, QTimer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QToolBar, QLineEdit,
    QMessageBox, QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QListWidget,
    QListWidgetItem, QSpinBox, QFormLayout, QGroupBox,
    QWidget, QTableWidget, QTableWidgetItem, QHeaderView
)
from PyQt6.QtGui import QAction, QKeyEvent
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebEngineCore import QWebEnginePage

CONFIG_FILE = os.path.expanduser("~/.sibrowser_config.json")
HISTORY_FILE = os.path.expanduser("~/.sibrowser_history.json")
BOOKMARKS_FILE = os.path.expanduser("~/.sibrowser_bookmarks.json")

LIGHT_STYLESHEET = ""
DARK_STYLESHEET = """
    QMainWindow, QWidget { background-color: #1e1e1e; color: #f0f0f0; }
    QToolBar { background-color: #2d2d2d; border: none; spacing: 6px; padding: 6px; }
    QLineEdit { background-color: #333333; color: #ffffff; border: 1px solid #555555; border-radius: 4px; padding: 4px; }
    QTabWidget::pane { border: 1px solid #444444; }
    QTabBar::tab { background: #2d2d2d; color: #bbbbbb; padding: 8px 15px; border-top-left-radius: 4px; border-top-right-radius: 4px; }
    QTabBar::tab:selected { background: #0d6efd; color: white; }
    QPushButton { background-color: #3b3b3b; color: white; border: 1px solid #555555; border-radius: 4px; padding: 5px 10px; }
    QPushButton:hover { background-color: #4b4b4b; }
    QListWidget, QTableWidget { background-color: #252525; color: #f0f0f0; border: 1px solid #444444; }
    QGroupBox { border: 1px solid #555555; border-radius: 5px; margin-top: 10px; padding-top: 10px; }
    QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 3px; color: #ffffff; }
"""


def hash_pin(pin):
    return hashlib.sha256(pin.encode()).hexdigest()


def get_clean_domain(url):
    host = url.host().lower()
    if host.startswith("www."):
        host = host[4:]
    return host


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
    """Dialog to enter PIN when accessing a locked website or settings."""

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
    """Advanced Settings Dialog with Security, Timeout, and Active Session Management."""

    def __init__(self, browser_window, parent=None):
        super().__init__(parent)
        self.browser_window = browser_window
        self.setWindowTitle("SiBrowser - Settings")
        self.resize(500, 400)
        self.setModal(True)

        layout = QVBoxLayout()
        self.tabs = QTabWidget()

        # General & Security Tab
        general_tab = QWidget()
        general_layout = QVBoxLayout()

        pin_group = QGroupBox("Security")
        pin_layout = QVBoxLayout()
        change_pin_btn = QPushButton("Change 4-Digit PIN")
        change_pin_btn.clicked.connect(self.change_pin_action)
        pin_layout.addWidget(change_pin_btn)
        pin_group.setLayout(pin_layout)
        general_layout.addWidget(pin_group)

        timeout_group = QGroupBox("Website Access Duration")
        timeout_layout = QFormLayout()
        self.timeout_spinner = QSpinBox()
        self.timeout_spinner.setRange(1, 120)
        self.timeout_spinner.setValue(self.browser_window.timeout_minutes)
        self.timeout_spinner.setSuffix(" minutes")
        timeout_layout.addRow("Unlock duration per website:", self.timeout_spinner)

        save_timeout_btn = QPushButton("Save Timeout")
        save_timeout_btn.clicked.connect(self.save_timeout_action)
        timeout_layout.addRow(save_timeout_btn)
        timeout_group.setLayout(timeout_layout)
        general_layout.addWidget(timeout_group)

        general_layout.addStretch()
        general_tab.setLayout(general_layout)
        self.tabs.addTab(general_tab, "General")

        # Active Sessions Tab
        sessions_tab = QWidget()
        sessions_layout = QVBoxLayout()
        sessions_layout.addWidget(QLabel("Currently Unlocked Websites:"))
        self.domain_list = QListWidget()
        self.populate_domain_list()
        sessions_layout.addWidget(self.domain_list)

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

        layout.addWidget(self.tabs)
        self.setLayout(layout)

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

    def save_timeout_action(self):
        self.browser_window.timeout_minutes = self.timeout_spinner.value()
        self.browser_window.save_config()
        QMessageBox.information(
            self, "Success", f"Unlock duration updated to {self.browser_window.timeout_minutes} minutes."
        )


class SecureWebPage(QWebEnginePage):
    """Custom web page handling PIN authorization per domain and WebUSB requests safely."""

    def __init__(self, profile, browser_view, browser_window):
        super().__init__(profile)
        self.browser_view = browser_view
        self.browser_window = browser_window
        self.featurePermissionRequested.connect(self.handle_feature_permission)

    def handle_feature_permission(self, security_origin, feature):
        if feature == QWebEnginePage.Feature.WebUsb:
            self.setFeaturePermission(
                security_origin,
                feature,
                QWebEnginePage.PermissionPolicy.PermissionGrantedByUser,
            )

    def acceptNavigationRequest(self, url, nav_type, isMainFrame):
        if isMainFrame:
            domain = get_clean_domain(url)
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
        self.dark_mode = config_data.get("dark_mode", False)
        self.approved_domains = {}
        self.history = self.load_history()
        self.bookmarks = self.load_bookmarks()
        self.pin_dialog_open = False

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

        # Main Layout & Tabs
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.tabs.setTabsClosable(True)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self.current_tab_changed)
        self.setCentralWidget(self.tabs)

        # Navigation Toolbar
        navbar = QToolBar("Navigation")
        self.addToolBar(navbar)

        back_btn = QAction("←", self)
        back_btn.triggered.connect(lambda: self.current_browser().back() if self.current_browser() else None)
        navbar.addAction(back_btn)

        forward_btn = QAction("→", self)
        forward_btn.triggered.connect(lambda: self.current_browser().forward() if self.current_browser() else None)
        navbar.addAction(forward_btn)

        reload_btn = QAction("🔄", self)
        reload_btn.triggered.connect(lambda: self.current_browser().reload() if self.current_browser() else None)
        navbar.addAction(reload_btn)

        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Enter URL or Web Address")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        navbar.addWidget(self.url_bar)

        self.search_bar = QLineEdit()
        self.search_bar.setPlaceholderText("🔍 isci.si Search...")
        self.search_bar.setMaximumWidth(200)
        self.search_bar.returnPressed.connect(self.perform_isci_search)
        navbar.addWidget(self.search_bar)

        zoom_in_btn = QAction("🔍+", self)
        zoom_in_btn.setToolTip("Zoom In")
        zoom_in_btn.triggered.connect(self.zoom_in)
        navbar.addAction(zoom_in_btn)

        zoom_out_btn = QAction("🔍-", self)
        zoom_out_btn.setToolTip("Zoom Out")
        zoom_out_btn.triggered.connect(self.zoom_out)
        navbar.addAction(zoom_out_btn)

        theme_btn = QAction("🌙" if not self.dark_mode else "☀️", self)
        theme_btn.setToolTip("Toggle Dark/Light Mode")
        theme_btn.triggered.connect(lambda: self.toggle_theme(theme_btn))
        navbar.addAction(theme_btn)

        new_tab_btn = QAction("➕ Tab", self)
        new_tab_btn.triggered.connect(lambda: self.add_new_tab())
        navbar.addAction(new_tab_btn)

        history_btn = QAction("📜 History", self)
        history_btn.triggered.connect(self.open_history)
        navbar.addAction(history_btn)

        settings_btn = QAction("⚙️ Settings", self)
        settings_btn.triggered.connect(self.open_settings)
        navbar.addAction(settings_btn)

        # Bookmarks Toolbar
        self.bookmarkbar = QToolBar("Bookmarks")
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, self.bookmarkbar)
        self.rebuild_bookmark_bar()

        self.apply_theme()
        self.add_new_tab()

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
            {"title": "Google", "url": "https://www.google.com"},
            {"title": "GitHub", "url": "https://www.github.com"},
            {"title": "isci.si", "url": "https://www.isci.si"},
        ]

    def save_bookmarks(self):
        try:
            with open(BOOKMARKS_FILE, "w") as f:
                json.dump(self.bookmarks, f)
        except Exception:
            pass

    def rebuild_bookmark_bar(self):
        self.bookmarkbar.clear()
        add_bm_action = QAction("⭐ Add Bookmark", self)
        add_bm_action.triggered.connect(self.add_current_bookmark)
        self.bookmarkbar.addAction(add_bm_action)
        self.bookmarkbar.addSeparator()

        for bm in self.bookmarks:
            action = QAction(bm["title"], self)
            action.triggered.connect(lambda checked, u=bm["url"]: self.open_bookmark(u))
            self.bookmarkbar.addAction(action)

    def add_current_bookmark(self):
        browser = self.current_browser()
        if browser:
            url = browser.url().toString()
            title = browser.title() or url
            if url and not url.startswith("about:"):
                self.bookmarks.append({"title": title[:15], "url": url})
                self.save_bookmarks()
                self.rebuild_bookmark_bar()
                QMessageBox.information(self, "Bookmarked", f"Added {title} to bookmarks!")

    def open_bookmark(self, url_str):
        target_url = QUrl(url_str)
        domain = get_clean_domain(target_url)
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
        self.apply_theme()
        self.save_config()

    def apply_theme(self):
        self.setStyleSheet(DARK_STYLESHEET if self.dark_mode else LIGHT_STYLESHEET)

    def save_config(self):
        data = {
            "pin_hash": self.stored_pin_hash,
            "timeout_minutes": self.timeout_minutes,
            "dark_mode": self.dark_mode,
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
        page = SecureWebPage(browser.page().profile(), browser, self)
        browser.setPage(page)

        i = self.tabs.addTab(browser, title)
        self.tabs.setCurrentIndex(i)

        browser.urlChanged.connect(lambda q, b=browser: self.handle_url_changed(q, b))
        browser.titleChanged.connect(lambda t, b=browser: self.handle_title_changed(t, b))
        browser.setUrl(qurl)

    def handle_url_changed(self, q, browser):
        domain = get_clean_domain(q)
        if domain and q.scheme() not in ["about", "qthelp", "qrc", "file", "chrome"]:
            if not self.is_domain_approved(domain):
                if not self.pin_dialog_open:
                    QTimer.singleShot(0, lambda: self.prompt_and_navigate(browser, q, domain))
                return

        if browser == self.current_browser():
            if q.toString().startswith("about:blank") or q.toString().startswith("chrome:"):
                self.url_bar.clear()
            else:
                self.url_bar.setText(q.toString())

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
                self.url_bar.clear()
            else:
                self.url_bar.setText(q.toString())

    def prompt_and_navigate(self, browser_view, url, domain):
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

    def navigate_to_url(self):
        text = self.url_bar.text().strip()
        if not text:
            return
        if not text.startswith("http://") and not text.startswith("https://") and not text.startswith("chrome://"):
            text = "https://" + text

        target_url = QUrl(text)
        domain = get_clean_domain(target_url)
        if domain and domain not in ["about", "qthelp", "qrc", "file", "chrome"] and not self.is_domain_approved(domain):
            self.prompt_and_navigate(self.current_browser(), target_url, domain)
        else:
            self.current_browser().setUrl(target_url)

    def perform_isci_search(self):
        query = self.search_bar.text().strip()
        if query:
            search_url = QUrl(f"https://www.isci.si/search?q={quote_plus(query)}")
            domain = get_clean_domain(search_url)
            if domain and not self.is_domain_approved(domain):
                self.prompt_and_navigate(self.current_browser(), search_url, domain)
            else:
                self.current_browser().setUrl(search_url)
            self.search_bar.clear()

    def is_domain_approved(self, domain):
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
        if self.pin_dialog_open:
            return
        self.pin_dialog_open = True
        try:
            dialog = PinEntryDialog("Enter current 4-digit PIN to access settings:", self)
            if dialog.exec() == QDialog.DialogCode.Accepted:
                if hash_pin(dialog.get_pin()) == self.stored_pin_hash:
                    settings_dialog = SettingsDialog(self, self)
                    settings_dialog.exec()
                else:
                    QMessageBox.critical(self, "Error", "Incorrect current PIN.")
        finally:
            self.pin_dialog_open = False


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
