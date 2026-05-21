"""
Server B - Asynchronous HTTP Server (simulates Nginx-style non-blocking server)
Run with: python server_b.py
"""
import asyncio
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

# Async server has a smaller simulated delay (non-blocking I/O advantage)
SIMULATED_WORK_MS = 2  # milliseconds - async servers handle I/O more efficiently

class AsyncStyleHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Simulate lighter, non-blocking style work
        import time
        time.sleep(SIMULATED_WORK_MS / 1000.0)

        if self.path == '/health':
            body = b'OK'
        elif self.path == '/data':
            payload = {"server": "B", "type": "async", "items": list(range(50))}
            body = json.dumps(payload).encode()
        else:
            body = b'<html><body><h1>Server B - Async Style</h1></body></html>'

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # Suppress request logs

class EfficientThreadedServer(HTTPServer):
    """Handle requests with a smaller thread pool (like Nginx worker processes)"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._pool = []

    def process_request(self, request, client_address):
        t = threading.Thread(target=self._new_request, args=(request, client_address))
        t.daemon = True
        t.start()

    def _new_request(self, request, client_address):
        self.finish_request(request, client_address)

if __name__ == '__main__':
    server = EfficientThreadedServer(('localhost', 8002), AsyncStyleHandler)
    print("Server B (Async-style) running on http://localhost:8002")
    print("Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer B stopped.")