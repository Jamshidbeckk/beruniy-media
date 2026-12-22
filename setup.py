"""Render readiness page before the operator configures Telegram."""
import os
from http.server import HTTPServer,BaseHTTPRequestHandler
class Ready(BaseHTTPRequestHandler):
    def do_GET(self):
        body=b"Yukla service. Telegram is not connected."
        self.send_response(200)
        self.send_header('Content-Type','text/plain; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def log_message(self,*args):
        pass

def wait_for_config():
    print("BOT_TOKEN is missing. Set it in Render Environment and restart.")
    HTTPServer(('0.0.0.0',int(os.getenv('PORT','10000'))),Ready).serve_forever()
