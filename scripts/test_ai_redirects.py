"""Offline regression. No network requests, headers, or credentials captured."""

import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread
from unittest.mock import patch
from urllib.error import HTTPError

import httpx

from scripts.verify_lmstudio import probe


class LocalRedirect(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.paths.append(self.path)
        if self.path == "/v1/models":
            self.send_response(302)
            self.send_header("Location", "/unexpected")
        else:
            self.send_response(404)
        self.end_headers()

    def log_message(self, *args):
        pass


def test_redirect():
    with HTTPServer(("127.0.0.1", 0), LocalRedirect) as server:
        server.paths = []
        t = Thread(target=server.serve_forever, daemon=True)
        t.start()
        with patch.dict(
            os.environ,
            {"LMSTUDIO_BASE_URL": "http://127.0.0.1:1234/v1", "LMSTUDIO_API_KEY": ""},
        ):
            from socket import socket

            connect = socket.connect

            def local(sock, address):
                assert address == ("127.0.0.1", 1234)
                return connect(sock, server.server_address)

            with patch.object(socket, "connect", local):
                try:
                    probe(models_only=True)
                except (HTTPError, httpx.HTTPStatusError):
                    pass
        server.shutdown()
        t.join()
        print(
            json.dumps(
                {
                    "probe_paths": server.paths,
                    "redirect_blocked": server.paths == ["/v1/models"],
                }
            )
        )
        assert server.paths == ["/v1/models"]


if __name__ == "__main__":
    test_redirect()
