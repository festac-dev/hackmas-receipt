import json, os, unittest
from unittest import mock
from receipt_sprite.server import connector_check

class _Resp:
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def read(self): return b'[{"name": "hackmas-receipt"}]'

class ConnectorCheck(unittest.TestCase):
    def test_not_configured_without_gateway(self):
        # Locally there is no sprite-env / connector: honest not-configured.
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch("receipt_sprite.server.subprocess.run",
                        side_effect=FileNotFoundError("sprite-env")):
            r = connector_check()
        self.assertEqual(r["status"], "not-configured")

    def test_gateway_discovery_no_auth_header(self):
        find_out = json.dumps({"match": "connected", "connector": {
            "gateway_base_url": "http://sprite.internal/v1/gateway/fly/conn-1"}})
        seen = {}
        def fake_urlopen(req, timeout=None):
            seen["url"] = req.full_url
            seen["auth"] = req.get_header("Authorization")
            return _Resp()
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch("receipt_sprite.server.subprocess.run",
                        return_value=mock.Mock(stdout=find_out)), \
             mock.patch("receipt_sprite.server.urllib.request.urlopen", fake_urlopen):
            r = connector_check()
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["apps_visible"], 1)
        self.assertTrue(seen["url"].endswith("/v1/apps?org_slug=festus-joseph"))
        self.assertIsNone(seen["auth"])  # gateway adds the credential
        self.assertNotIn("conn-1", str(r))  # gateway URL never returned

    def test_restricted_connector_is_not_configured(self):
        find_out = json.dumps({"match": "restricted", "connector": {}})
        with mock.patch.dict(os.environ, {}, clear=True), \
             mock.patch("receipt_sprite.server.subprocess.run",
                        return_value=mock.Mock(stdout=find_out)):
            r = connector_check()
        self.assertEqual(r["status"], "not-configured")
        self.assertEqual(r["match"], "restricted")

    def test_env_override_gateway_error_never_leaks(self):
        env = {"RECEIPT_CONNECTOR_GATEWAY_URL":
               "http://sprite.internal/v1/gateway/fly/conn-secret"}
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch("receipt_sprite.server.urllib.request.urlopen",
                        side_effect=OSError("down")):
            r = connector_check()
        self.assertEqual(r["status"], "error")
        self.assertNotIn("conn-secret", str(r))

if __name__ == "__main__":
    unittest.main()
