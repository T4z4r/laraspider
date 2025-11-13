from PyQt5.QtCore import QTimer
import os

class ScreenshotEngine:
    def __init__(self, browser, dir):
        self.browser = browser
        self.dir = dir
        self.counter = 0

    def capture(self, reason):
        self.counter += 1
        filename = os.path.join(self.dir, f"vuln_{self.counter:03d}_{hashlib.md5(reason.encode()).hexdigest()[:8]}.png")
        self.browser.page().runJavaScript("""
            (function() {
                return {w: document.documentElement.scrollWidth, h: document.documentElement.scrollHeight};
            })();
        """, lambda size: self.resize_and_save(size, filename))

    def resize_and_save(self, size, filename):
        old = self.browser.size()
        self.browser.resize(size['w'], size['h'])
        QTimer.singleShot(500, lambda: self.save(old, filename))

    def save(self, old_size, filename):
        self.browser.grab().save(filename)
        self.browser.resize(old_size)