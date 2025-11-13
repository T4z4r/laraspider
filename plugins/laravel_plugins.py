import requests
import re

class LaravelChecks:
    def __init__(self, base, callback, screenshot):
        self.base = base
        self.callback = callback
        self.screenshot = screenshot

    def run_all(self, url, html):
        self.check_env(url)
        self.check_debug(url)
        self.check_version(html)
        self.check_headers()
        self.check_git(url)

    def check_env(self, url):
        if requests.get(f"{self.base}/.env").status_code == 200:
            msg = ".env file exposed!"
            self.callback("A05:2021", msg)
            self.screenshot.capture(msg)

    def check_debug(self, url):
        if "APP_DEBUG=true" in requests.get(url).text:
            self.callback("A05:2021", "Debug mode enabled")

    def check_version(self, html):
        m = re.search(r"Laravel v?([0-9\.]+)", html)
        if m and m.group(1) < "10.0":
            self.callback("A06:2021", f"Outdated Laravel {m.group(1)}")

    def check_headers(self):
        r = requests.get(self.base)
        if "X-Powered-By" in r.headers:
            self.callback("A05:2021", f"Header leak: {r.headers['X-Powered-By']}")

    def check_git(self, url):
        if requests.get(f"{url}/.git/HEAD").status_code == 200:
            self.callback("A08:2021", "Git repository exposed!")
            