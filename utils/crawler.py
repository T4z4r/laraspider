from PyQt5.QtCore import QTimer, QObject, pyqtSignal
import time

class LaravelCrawler(QObject):
    page_loaded = pyqtSignal(str, str)

    def __init__(self, browser, start_url):
        super().__init__()
        self.browser = browser
        self.start_url = start_url
        self.visited = set()
        self.queue = []
        self.running = False

    def start(self):
        self.running = True
        self.browser.setUrl(QUrl(self.start_url))
        QTimer.singleShot(3000, self.check_load)

    def check_load(self):
        if not self.running: return
        url = self.browser.url().toString()
        if url in self.visited: return
        self.visited.add(url)
        self.browser.page().toHtml(lambda html: self.page_loaded.emit(url, html))
        self.extract_links(url)
        QTimer.singleShot(2000, self.next_page)

    def extract_links(self, url):
        self.browser.page().runJavaScript("""
            (function() {
                let links = [];
                document.querySelectorAll('a[href]').forEach(a => {
                    let href = a.getAttribute('href');
                    if (href && !href.startsWith('javascript:')) {
                        links.push(new URL(href, location).href);
                    }
                });
                return links;
            })();
        """, lambda links: self.add_to_queue(links, url))

    def add_to_queue(self, links, base):
        for link in links:
            if link.startswith(self.start_url) and link not in self.visited and link not in self.queue:
                self.queue.append(link)

    def next_page(self):
        if self.queue and self.running:
            next_url = self.queue.pop(0)
            self.browser.setUrl(QUrl(next_url))
            QTimer.singleShot(3000, self.check_load)

    def stop(self):
        self.running = False