import json
from http.server import BaseHTTPRequestHandler, HTTPServer


class Webhook(BaseHTTPRequestHandler):
    def do_POST(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 65536:
            return self.send_error(400)
        for alert in json.loads(self.rfile.read(size))["alerts"]:
            print(
                json.dumps(
                    {
                        "name": alert["labels"]["alertname"],
                        "state": alert["status"],
                        "start": alert["startsAt"],
                        "end": alert["endsAt"],
                    }
                ),
                flush=True,
            )
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


HTTPServer(("", 9191), Webhook).serve_forever()
