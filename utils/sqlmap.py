import sqlmapapi
import time

class SqlmapScanner:
    def __init__(self):
        try:
            self.client = sqlmapapi.SqlmapAPIClient("http://127.0.0.1:8775")
        except:
            self.client = None

    def scan(self, url):
        if not self.client: return
        try:
            taskid = self.client.new_task()
            self.client.start_scan(taskid, url=url, level=3)
        except:
            pass