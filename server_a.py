"""
Server A - Synchronous HTTP Server (simulates Apache-style blocking server)
Run with: python server_a.py
"""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import time
import threading

# Simulate a blocking server with a small artificial delay
SIMULATED_WORK_MS = 5  # milliseconds of "work" per request

class SyncHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Simulate blocking I/O work (like a traditional threaded server)
        time.sleep(SIMULATED_WORK_MS / 1000.0)

        if self.path == '/health':
            body = b'OK'
        elif self.path == '/data':
            payload = {"server": "A", "type": "sync", "items": list(range(50))}
            body = json.dumps(payload).encode()
        else:
            body = b'<html><body><h1>Server A - Sync</h1></body></html>'

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # Suppress request logs for cleaner output

class ThreadedHTTPServer(HTTPServer):
    """Handle requests in separate threads (like Apache with worker MPM)"""
    def process_request(self, request, client_address):
        t = threading.Thread(target=self._new_request, args=(request, client_address))
        t.daemon = True
        t.start()

    def _new_request(self, request, client_address):
        self.finish_request(request, client_address)

if __name__ == '__main__':
    server = ThreadedHTTPServer(('localhost', 8001), SyncHandler)
    print("Server A (Sync/Threaded) running on http://localhost:8001")
    print("Press Ctrl+C to stop")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer A stopped.")