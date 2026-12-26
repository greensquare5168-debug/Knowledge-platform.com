#!/usr/bin/env python3
"""本機預覽伺服器：把 /Knowledge-platform.com/ 對應到 repo 根，其餘照原路徑找 repo 內檔案。
用法：python3 bin/preview_server.py [port]   (預設 8902)
"""
import os, sys
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # 網站demo2

class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k):
        super().__init__(*a, directory=ROOT, **k)
    def translate_path(self, path):
        p = path.split('?', 1)[0].split('#', 1)[0]
        if p.startswith('/Knowledge-platform.com'):
            p = p[len('/Knowledge-platform.com'):] or '/'
        return super().translate_path(p)
    def log_message(self, *a):
        pass

if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8902
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
