"""TC-033: exercise the two adapters against an isolated Unix HTTP server."""
import http.server
import json
import os
from pathlib import Path
import socketserver
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch, MagicMock

from test_codex_persistence import SCRIPT
from test_hacp_remote import remote


INFO = {"options": {"packages": ["keep"]}}
OK = json.dumps({"result": "ok", "data": INFO}).encode()


class Handler(http.server.BaseHTTPRequestHandler):
    def respond(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", "0")))
        self.server.calls.append((self.command, self.path, self.headers.get("Authorization"), body))
        self.send_response(self.server.code)
        self.send_header("Content-Length", str(len(self.server.payload) + self.server.extra))
        if self.server.code == 302:
            self.send_header("Location", "/different")
        self.end_headers()
        try:
            self.wfile.write(self.server.payload)
        except (BrokenPipeError, ConnectionResetError):
            pass  # The client enforces its response limit.

    do_GET = do_POST = respond

    def log_message(self, *args):
        pass


class TransportTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.endpoint = self.root / "api.sock"
        self.server = socketserver.UnixStreamServer(str(self.endpoint), Handler)
        self.endpoint.chmod(0o600)
        self.server.calls = []
        self.server.code, self.server.payload, self.server.extra = 200, OK, 0
        worker = threading.Thread(target=self.server.serve_forever, args=(0.01,), daemon=True)
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(worker.join, 2)
        self.addCleanup(self.server.shutdown)

        # Only the test fixture remaps the fixed system path and root owner.
        # Both directory and endpoint permissions are still checked.
        content = SCRIPT.read_text()
        adapter = content[content.index("dir_mode()"):content.index("dir_owner()")]
        adapter += content[content.index("supervisor_transport()"):content.index("supervisor_startup_matches()")]
        self.shell = adapter.replace("/run/supervisor/api/supervisor.sock", str(self.endpoint))
        self.shell = self.shell.replace('"$part" != /', f'"$part" != "{self.root}"')
        self.shell = self.shell.replace(')" = 0 ]', f')" = {os.getuid()} ]')
        self.environment = {"PATH": os.environ["PATH"], "SUPERVISOR_SOCKET": str(self.endpoint)}
        env = patch.dict(os.environ, self.environment, clear=True)
        env.start()
        self.addCleanup(env.stop)
        endpoint = patch.object(remote, "SUPERVISOR_API", self.endpoint)
        endpoint.start()
        self.addCleanup(endpoint.stop)
        original = Path.lstat

        def isolated_stat(path):
            result = list(original(path))
            if path in self.root.parents:
                result[0] &= ~0o022
            result[4] = 0
            return os.stat_result(result)

        stat_patch = patch.object(Path, "lstat", isolated_stat)
        stat_patch.start()
        self.addCleanup(stat_patch.stop)

    def shell_call(self, action="supervisor_read_info", body=""):
        return subprocess.run(["sh", "-c", self.shell + "\n" + action], text=True,
                              input=body, capture_output=True, timeout=5)

    def test_real_socket_only_get_and_post_and_no_bearer_on_dual_environment(self):
        for extra in ({}, {"SUPERVISOR_TOKEN": "fixture"}):
            with self.subTest(extra=bool(extra)), patch.dict(os.environ, extra):
                self.assertEqual(json.loads(self.shell_call().stdout), INFO)
                self.assertEqual(remote.supervisor("info"), INFO)
                body = {"options": {"init_commands": ["echo keep"]}}
                self.assertEqual(self.shell_call("supervisor_curl_request POST options",
                                                 json.dumps(body)).returncode, 0)
                remote.supervisor("options", body)
                self.assertEqual(len(self.server.calls), 4)
                for method, path, header, payload in self.server.calls:
                    self.assertIsNone(header)
                    if method == "POST":
                        self.assertEqual(path, "/addons/self/options")
                        self.assertEqual(json.loads(payload), body)
                    else:
                        self.assertEqual((method, path, payload), ("GET", "/addons/self/info", b""))
                self.server.calls.clear()

    def test_reject_unsafe_or_missing_socket_without_legacy_retry(self):
        os.environ["SUPERVISOR_TOKEN"] = "fixture"
        for value in ("", str(self.root / "other"), str(self.root)):
            os.environ["SUPERVISOR_SOCKET"] = value
            self.reject_transport()
        os.environ["SUPERVISOR_SOCKET"] = str(self.endpoint)
        self.root.chmod(0o777)
        self.reject_transport()
        self.root.chmod(0o700)
        self.endpoint.chmod(0o666)
        self.reject_transport()
        self.endpoint.rename(self.root / "saved")
        self.reject_transport()
        self.endpoint.symlink_to(self.root / "saved")
        self.reject_transport()
        self.assertEqual(self.server.calls, [])

    def reject_transport(self):
        result = self.shell_call("supervisor_transport")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        with self.assertRaises((OSError, remote.RemoteError)):
            remote.supervisor_connection({})

    def test_reject_redirect_truncation_oversize_and_malformed_info(self):
        for code, payload, extra in (
            (302, OK, 0), (403, OK, 0), (200, OK, 10), (200, OK + b" " * 1048576, 0),
            (200, b"private-fixture", 0), (200, OK + OK, 0), (200, b"[]", 0),
            (200, b'{"result":"ok","data":{"options":[]}}', 0),
            (200, b'{"result":"error","data":{"options":{}}}', 0),
        ):
            with self.subTest(code=code, size=len(payload), extra=extra):
                self.server.code, self.server.payload, self.server.extra = code, payload, extra
                response = self.shell_call()
                self.assertNotEqual(response.returncode, 0)
                self.assertEqual(response.stdout + response.stderr, "")
                with self.assertRaises(remote.RemoteError) as failure:
                    remote.supervisor("info")
                self.assertNotIn("private-fixture", str(failure.exception))
                self.assertEqual(len(self.server.calls), 2)
                self.server.calls.clear()

    def test_only_exact_methods_and_paths(self):
        for path, body in (("options", None), ("info", {}), ("info/other", None)):
            action = "GET" if body is None else "POST"
            self.assertNotEqual(self.shell_call(f"supervisor_curl_request {action} {path}").returncode, 0)
            with self.assertRaises(remote.RemoteError):
                remote.supervisor(path, body)
        self.assertEqual(self.server.calls, [])

    def test_legacy_requires_valid_authentication_and_direct_host(self):
        del os.environ["SUPERVISOR_SOCKET"]
        for invalid in ("", "value\ninjected", "two words", '"'):
            os.environ["SUPERVISOR_TOKEN"] = invalid
            self.reject_transport()
        os.environ["SUPERVISOR_TOKEN"] = "fixture"
        self.assertEqual(self.shell_call("supervisor_transport").stdout, "legacy\n")
        with patch.object(remote.http.client, "HTTPConnection") as constructor:
            response = MagicMock(status=200, length=len(OK))
            response.read.return_value = OK
            client = constructor.return_value
            client.getresponse.return_value.__enter__.return_value = response
            self.assertEqual(remote.supervisor("info"), INFO)
            constructor.assert_called_once_with("supervisor", timeout=20)
            request = client.request.call_args
            self.assertEqual(request.args, ("GET", "/addons/self/info"))
            self.assertEqual(request.kwargs["headers"]["Authorization"], "Bearer fixture")
            client.close.assert_called_once()
