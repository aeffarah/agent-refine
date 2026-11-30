from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch
from urllib.error import URLError

import local_model_ready


class _FakeResponse:
    def __init__(self, payload: bytes):
        self._payload = payload

    def read(self) -> bytes:
        return self._payload

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class TestLocalModelReady(unittest.TestCase):
    def _run_main(self, argv: list[str], opener):
        stderr = io.StringIO()
        with (
            patch("sys.argv", ["local_model_ready.py", *argv]),
            patch("urllib.request.urlopen", opener),
            redirect_stderr(stderr),
        ):
            with self.assertRaises(SystemExit) as ctx:
                local_model_ready.main()
        return ctx.exception.code, stderr.getvalue()

    def test_default_model_matches_opencode_config(self):
        self.assertEqual(local_model_ready.DEFAULT_MODEL, "inkling-2-mini@q2_k_xl")

    def test_exits_zero_when_default_model_is_loaded(self):
        body = json.dumps(
            {"models": [{"key": "inkling-2-mini@q2_k_xl", "loaded_instances": [{"id": "inst-1"}]}]}
        ).encode()
        code, err = self._run_main([], lambda url, timeout: _FakeResponse(body))
        self.assertEqual(code, 0)
        self.assertEqual(err, "")

    def test_fails_when_installed_but_unloaded(self):
        body = json.dumps(
            {"models": [{"key": "inkling-2-mini@q2_k_xl", "loaded_instances": []}]}
        ).encode()
        code, err = self._run_main([], lambda url, timeout: _FakeResponse(body))
        self.assertEqual(code, 1)
        self.assertIn("installed but unloaded", err)

    def test_fails_when_server_unreachable(self):
        def boom(url, timeout):
            raise URLError("connection refused")

        code, err = self._run_main([], boom)
        self.assertEqual(code, 1)
        self.assertIn("unreachable server", err)


if __name__ == "__main__":
    unittest.main()
