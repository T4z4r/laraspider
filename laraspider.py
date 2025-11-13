#!/usr/bin/env python3
"""
LARASPIDER v1.0 - Full Laravel Security Scanner
Author: T4z4r
"""

import sys
import os
import json
import threading
import requests
import time
import hashlib
import logging
from datetime import datetime
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtWebEngineWidgets import QWebEngineView
from utils.crawler import LaravelCrawler
from utils.nuclei import NucleiScanner
from utils.sqlmap import SqlmapScanner
from utils.screenshot import ScreenshotEngine
from plugins.laravel_plugins import LaravelChecks
from jinja2 import Template
import weasyprint

# === CONFIG ===
APP_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(APP_DIR, "results")
SCREENSHOTS_DIR = os.path.join(OUTPUT_DIR, "screenshots")
CONFIG_FILE = os.path.join(APP_DIR, "config", "settings.json")

os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

logging.basicConfig(
    filename=os.path.join(OUTPUT_DIR, "laraspider.log"),
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(message)s'
)

class Laraspider(QMainWindow):
    def __init__(self):
        super().__init__()
        self.target_url = ""
        self.crawler = None
        self.nuclei = None
        self.sqlmap = None
        self.screenshot = None
        self.checks = None
        self.vulns = {}
        self.nuclei_results = []
        self.screenshot_counter = 0
        self.load_config()
        self.init_ui()

    def load_config(self):
        default = {"target": "http://localhost:8000", "nuclei_templates": ["laravel", "cves"]}
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE) as f:
                cfg = json.load(f)
                self.target_url = cfg.get("target", default["target"])
        else:
            self.target_url = default["target"]

    def save_config(self):
        cfg = {"target": self.target_url}
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(cfg, f, indent=2)

    def init_ui(self):
        self.setWindowTitle("Laraspider v1.0 - Laravel Security Spider")
        self.setGeometry(50, 50, 1800, 1000)
        self.setStyleSheet(self.get_styles())

        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)

        # === Left Sidebar ===
        self.sidebar = QTreeWidget()
        self.sidebar.setHeaderLabel("Navigation")
        self.sidebar.itemClicked.connect(self.navigate)
        layout.addWidget(self.sidebar, 1)

        # === Splitter ===
        splitter = QSplitter()
        layout.addWidget(splitter, 5)

        # === Browser ===
        self.browser = QWebEngineView()
        self.browser.loadStarted.connect(lambda: self.status.showMessage("Loading..."))
        self.browser.loadFinished.connect(self.on_page_load)
        splitter.addWidget(self.browser)

        # === Right Panel ===
        right = self.create_right_panel()
        splitter.addWidget(right)

        splitter.setSizes([280, 1100, 400])

        # === Toolbar ===
        self.create_toolbar()

        self.status = self.statusBar()
        self.status.showMessage(f"Laraspider Ready | Author: T4z4r | {datetime.now().strftime('%Y-%m-%d')}")

    def get_styles(self):
        return """
        QMainWindow { background: #0d1117; color: #f0f6fc; }
        QToolBar { background: #161b22; border: none; }
        QToolButton { color: white; padding: 8px; font-weight: bold; }
        QTextEdit, QListWidget { background: #161b22; color: #f0f6fc; border: 1px solid #30363d; }
        QTabWidget::pane { border: 1px solid #30363d; }
        QTabBar::tab { background: #21262d; color: #8b949e; padding: 10px; }
        QTabBar::tab:selected { background: #f78166; color: white; }
        """

    def create_right_panel(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)

        title = QLabel("Laraspider v1.0")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #f78166; margin: 10px;")
        layout.addWidget(title)

        self.tabs = QTabWidget()
        self.owasp_tab = QTextEdit(); self.owasp_tab.setReadOnly(True)
        self.nuclei_tab = QTextEdit(); self.nuclei_tab.setReadOnly(True)
        self.screenshot_tab = QListWidget()
        self.screenshot_tab.itemClicked.connect(self.show_screenshot)

        self.tabs.addTab(self.owasp_tab, "OWASP Top 10")
        self.tabs.addTab(self.nuclei_tab, "Nuclei")
        self.tabs.addTab(self.screenshot_tab, "Screenshots")
        layout.addWidget(self.tabs)

        return widget

    def create_toolbar(self):
        tb = self.addToolBar("Laraspider")
        tb.setMovable(False)
        tb.addAction(self.icon("play"), "Start Scan", self.start_scan)
        tb.addAction(self.icon("stop"), "Stop", self.stop_scan)
        tb.addAction(self.icon("save"), "Export", self.export_report)
        tb.addAction(self.icon("broom"), "Clear", self.clear_all)

    def icon(self, name):
        icons = {
            "play": "▶", "stop": "■", "save": "💾", "broom": "🧹"
        }
        action = QAction(icons[name], name, self)
        action.setFont(QFont("Segoe UI Emoji", 12))
        return action

    def start_scan(self):
        url, ok = QInputDialog.getText(self, "Laraspider", "Target URL:", text=self.target_url)
        if not ok or not url: return
        self.target_url = url.rstrip("/")
        self.save_config()

        self.clear_all()
        self.status.showMessage(f"Spidering: {self.target_url}")

        self.crawler = LaravelCrawler(self.browser, self.target_url)
        self.nuclei = NucleiScanner()
        self.sqlmap = SqlmapScanner()
        self.screenshot = ScreenshotEngine(self.browser, SCREENSHOTS_DIR)
        self.checks = LaravelChecks(self.target_url, self.add_finding, self.screenshot)

        self.crawler.page_loaded.connect(self.on_crawler_page)
        self.nuclei.result.connect(self.on_nuclei_result)
        self.crawler.start()

    def stop_scan(self):
        if self.crawler: self.crawler.stop()
        self.status.showMessage("Scan stopped.")

    def on_crawler_page(self, url, html):
        self.checks.run_all(url, html)
        self.nuclei.scan(url)

    def on_nuclei_result(self, result):
        msg = f"[{result['severity'].upper()}] {result['template']} - {result['name']}"
        if msg not in self.nuclei_results:
            self.nuclei_results.append(msg)
            self.nuclei_tab.append(f"<span style='color:#f78166'>NUCLEI</span>: {msg}<br>")

    def add_finding(self, category, message):
        if category not in self.vulns:
            self.vulns[category] = []
        if message not in self.vulns[category]:
            self.vulns[category].append(message)
            self.owasp_tab.append(f"<b style='color:#ff6b6b'>{category}</b>: {message}<br>")

    def navigate(self, item):
        url = item.data(0, Qt.UserRole)
        if url:
            self.browser.setUrl(QUrl(url))

    def show_screenshot(self, item):
        path = item.data(Qt.UserRole)
        img = QPixmap(path).scaled(500, 400, Qt.KeepAspectRatio)
        dialog = QDialog(self)
        dialog.setWindowTitle("Laraspider Screenshot")
        dialog.resize(550, 450)
        layout = QVBoxLayout(dialog)
        label = QLabel()
        label.setPixmap(img)
        layout.addWidget(label)
        dialog.exec_()

    def clear_all(self):
        self.vulns.clear()
        self.nuclei_results.clear()
        self.screenshot_counter = 0
        self.owasp_tab.clear()
        self.nuclei_tab.clear()
        self.screenshot_tab.clear()
        self.sidebar.clear()

    def export_report(self):
        report = {
            "tool": "Laraspider",
            "author": "T4z4r",
            "target": self.target_url,
            "timestamp": datetime.now().isoformat(),
            "owasp": self.vulns,
            "nuclei": self.nuclei_results,
            "screenshots": os.listdir(SCREENSHOTS_DIR)
        }
        with open(os.path.join(OUTPUT_DIR, "laraspider_report.json"), "w") as f:
            json.dump(report, f, indent=2)

        with open(os.path.join(APP_DIR, "templates", "report_template.html")) as f:
            template = Template(f.read())
        html = template.render(**report)
        html_path = os.path.join(OUTPUT_DIR, "laraspider_report.html")
        pdf_path = os.path.join(OUTPUT_DIR, "laraspider_report.pdf")
        with open(html_path, "w") as f:
            f.write(html)
        weasyprint.HTML(string=html).write_pdf(pdf_path)
        self.status.showMessage("Report exported!")

# === MAIN ===
if __name__ == "__main__":
    print("""
    ╔══════════════════════════════════════╗
    ║             LARASPIDER               ║
    ║   Laravel Security Spider v1.0       ║
    ║           Author: T4z4r              ║
    ╚══════════════════════════════════════╝
    """)
    app = QApplication(sys.argv)
    spider = Laraspider()
    spider.show()
    sys.exit(app.exec_())