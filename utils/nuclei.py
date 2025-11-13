from PyQt5.QtCore import QObject, pyqtSignal
import requests
import time

class NucleiScanner(QObject):
    result = pyqtSignal(dict)

    def __init__(self):
        super().__init__()
        self.api = "http://127.0.0.1:9093"

    def scan(self, url):
        try:
            requests.post(f"{self.api}/api/v1/scan", json={
                "target": url,
                "templates": ["laravel", "cves", "exposures"]
            }, timeout=3)
        except:
            pass