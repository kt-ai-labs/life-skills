"""Strict loopback HTTP and HTTPS providers, using synthetic direct and imported settings."""

import json
from pathlib import Path
import tempfile
import unittest

from evalkit import config
from evalkit.util import EvalKitError


class ProviderTransportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def selected(self, mode, settings):
        raw = {"codex_home": str(self.root), "provider": {"id": "fictional"}}
        if mode == "direct":
            raw["provider"]["settings"] = settings
        else:
            text = "[unrelated]\nprivate = 'synthetic unrelated field'\n[model_providers.fictional]\n"
            text += "\n".join(key + " = " + json.dumps(value) for key, value in settings.items())
            (self.root / "config.toml").write_text(text)
        return config._codex_import(raw, self.root)["provider"]["settings"]

    def test_https_endpoints_accepted_direct_and_imported(self):
        for mode in ("direct", "imported"):
            for endpoint in ("https://inference.example.invalid/v1", "https://localhost:8443/v1",
                             "https://127.0.0.1:8443", "https://[::1]:8443", "HTTPS://example.invalid"):
                with self.subTest(mode=mode, endpoint=endpoint):
                    settings = {"base_url": endpoint, "wire_api": "responses"}
                    self.assertEqual(self.selected(mode, settings), settings)

    def test_strict_loopback_http_accepted_direct_and_imported(self):
        for mode in ("direct", "imported"):
            for endpoint in ("http://localhost", "HTTP://LOCALHOST:8080/v1", "http://localhost:1",
                             "http://127.0.0.1", "http://127.10.20.30:65535/v1", "http://127.255.255.255",
                             "http://[::1]", "http://[::1]:8080/v1", "http://[0:0:0:0:0:0:0:1]:8080",
                             "http://localhost/path%20name"):
                with self.subTest(mode=mode, endpoint=endpoint):
                    settings = {"base_url": endpoint, "wire_api": "responses"}
                    self.assertEqual(self.selected(mode, settings), settings)

    def test_non_loopback_and_ambiguous_http_rejected(self):
        for mode in ("direct", "imported"):
            for endpoint in ("http://inference.example.invalid/v1", "http://10.0.0.1", "http://192.168.1.1",
                             "http://172.16.0.1", "http://169.254.1.1", "http://0.0.0.0", "http://128.0.0.1",
                             "http://[::]", "http://[2001:db8::1]", "http://[::ffff:127.0.0.1]",
                             "http://[::127.0.0.1]", "http://[::1%lo0]", "http://[::1%25lo0]",
                             "http://localhost.", "http://localhost.example.invalid", "http://examplelocalhost",
                             "http://local%68ost", "http://%31%32%37.0.0.1", "http://127.1", "http://127.0.1",
                             "http://2130706433", "http://0177.0.0.1", "http://127.000.0.1", "http://0x7f000001"):
                with self.subTest(mode=mode, endpoint=endpoint):
                    with self.assertRaisesRegex(EvalKitError, "must be HTTPS"):
                        self.selected(mode, {"base_url": endpoint})

    def test_authority_port_and_empty_delimiters_rejected_for_both_schemes(self):
        authorities = ("@localhost", ":@localhost", "user@localhost", "user:synthetic-secret@localhost",
                       "localhost:", "localhost:0", "localhost:65536", "localhost:-1", "localhost:+80",
                       "localhost:abc", "localhost:8:80", "localhost:\uff18\uff10", "[::1", "::1]", "::1",
                       "[::1]suffix", "[::1]:", "[::1]:0", "[::1]:65536", "[localhost]",
                       "[::1]synthetic-secret", "[synthetic-secret]", "local%68ost", "[::1%lo0]")
        for mode in ("direct", "imported"):
            for scheme in ("https", "http"):
                endpoints = [scheme + "://" + authority for authority in authorities]
                endpoints += [scheme + "://localhost" + tail for tail in ("?", "#", "?key=synthetic-secret", "#synthetic-secret")]
                endpoints += [scheme + "://localhost" + tail for tail in ("\\path", " ", "/path with space", "\t", "\n", "\r", "\x7f")]
                endpoints += [" " + scheme + "://localhost", scheme + ":///path", scheme + "://"]
                for endpoint in endpoints:
                    with self.subTest(mode=mode, endpoint=repr(endpoint)):
                        with self.assertRaises(EvalKitError) as error:
                            self.selected(mode, {"base_url": endpoint})
                        self.assertNotIn("synthetic-secret", str(error.exception))

    def test_remaining_url_constraints_and_nonsecret_errors(self):
        for mode in ("direct", "imported"):
            for endpoint in ("ftp://example.invalid", "https:///path", "https://user:synthetic-secret@example.invalid",
                             "https://example.invalid?synthetic-secret=value", "https://example.invalid#synthetic-secret"):
                with self.subTest(mode=mode, endpoint=endpoint):
                    with self.assertRaises(EvalKitError) as error:
                        self.selected(mode, {"base_url": endpoint})
                    self.assertNotIn("synthetic-secret", str(error.exception))

    def test_remaining_setting_types_retries_wire_api_and_no_endpoint(self):
        for mode in ("direct", "imported"):
            self.assertEqual(self.selected(mode, {}), {})
            valid = {"name": "Fictional", "wire_api": "responses", "requires_openai_auth": False,
                     "supports_websockets": True, "request_max_retries": 0, "stream_max_retries": 1,
                     "stream_idle_timeout_ms": 1000}
            self.assertEqual(self.selected(mode, valid), valid)
            for settings in ({"base_url": 1}, {"wire_api": "chat"}, {"request_max_retries": -1},
                             {"stream_max_retries": -1}, {"stream_idle_timeout_ms": -1},
                             {"request_max_retries": True}, {"requires_openai_auth": "true"},
                             {"env_key": "SYNTHETIC_KEY"}):
                with self.subTest(mode=mode, settings=settings):
                    with self.assertRaises(EvalKitError):
                        self.selected(mode, settings)
        self.assertNotIn("provider", config._codex_import({}, self.root))
        self.assertEqual(config._codex_import({"provider": {"id": "openai", "settings": {}}}, self.root)
                         ["provider"]["settings"], {})


if __name__ == "__main__":
    unittest.main()
