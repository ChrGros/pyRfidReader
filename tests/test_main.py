import importlib.util
import io
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


class StopServerLoop(Exception):
    pass


class FakeConnection:
    def __init__(self):
        self.sent = []
        self.sent_all = []

    def send(self, data):
        self.sent.append(data)

    def sendall(self, data):
        self.sent_all.append(data)


class MainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class FakePin:
            OUT = 1

            def __init__(self, *args, **kwargs):
                pass

            def value(self, value):
                pass

        class FakeServerSocket:
            def setsockopt(self, *args):
                pass

            def bind(self, address):
                pass

            def listen(self, backlog):
                pass

            def accept(self):
                raise StopServerLoop()

        machine = types.ModuleType("machine")
        machine.Pin = FakePin

        utime = types.ModuleType("utime")
        utime.sleep = lambda seconds: None

        rfid = types.ModuleType("rc522")
        rfid.selfTest = lambda: None

        network = types.ModuleType("network")
        network.STA_IF = 0

        class FakeWLAN:
            def __init__(self, interface):
                pass

            def active(self, enabled):
                pass

            def connect(self, ssid, password):
                pass

            def isconnected(self):
                return True

            def ifconfig(self):
                return ("127.0.0.1", "255.0.0.0", "127.0.0.1", "127.0.0.1")

        network.WLAN = FakeWLAN

        socket_module = types.ModuleType("socket")
        socket_module.SOL_SOCKET = 1
        socket_module.SO_REUSEADDR = 2
        socket_module.getaddrinfo = lambda *args: [
            (None, None, None, None, ("127.0.0.1", 80))
        ]
        socket_module.socket = FakeServerSocket

        modules = {
            "machine": machine,
            "utime": utime,
            "rc522": rfid,
            "network": network,
            "socket": socket_module,
        }
        spec = importlib.util.spec_from_file_location("main_under_test", ROOT / "main.py")
        cls.main = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, modules):
            try:
                spec.loader.exec_module(cls.main)
            except StopServerLoop:
                pass

    def test_send_file_streams_content_with_mime_type(self):
        connection = FakeConnection()
        content = b"x" * 1025

        with patch("builtins.open", return_value=io.BytesIO(content)):
            self.main.send_file(connection, "page.html")

        self.assertIn(b"Content-Type: text/html; charset=utf-8", connection.sent[0])
        self.assertEqual(connection.sent_all, [content[:1024], content[1024:]])

    def test_send_file_uses_binary_content_type_for_unknown_extension(self):
        connection = FakeConnection()

        with patch("builtins.open", return_value=io.BytesIO(b"data")):
            self.main.send_file(connection, "asset.unknown")

        self.assertIn(b"Content-Type: application/octet-stream", connection.sent[0])
        self.assertEqual(connection.sent_all, [b"data"])

    def test_send_file_returns_not_found_when_file_cannot_be_opened(self):
        connection = FakeConnection()

        with patch("builtins.open", side_effect=OSError("missing")):
            self.main.send_file(connection, "missing.html")

        self.assertEqual(len(connection.sent), 1)
        self.assertIn(b"404 Not Found", connection.sent[0])
