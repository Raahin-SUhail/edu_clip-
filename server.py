
import http.server
import socketserver
import os

PORT = 8080

class CustomRequestHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Force UTF-8 for HTML
        if self.path.endswith('.html') or self.path == '/':
             # This is tricky because end_headers is called AFTER send_head which sends Content-Type.
             # Better to override guess_type or send_head.
             pass
        self.send_header('Access-Control-Allow-Origin', '*')
        super().end_headers()

    def guess_type(self, path):
        mimetype = super().guess_type(path)
        if mimetype == 'text/html':
            return 'text/html; charset=utf-8'
        return mimetype

if __name__ == "__main__":
    # Allow address reuse
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("", PORT), CustomRequestHandler) as httpd:
        print(f"Serving at http://localhost:{PORT}")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
