import os, unittest
from unittest import mock
from receipt_sprite.server import connector_check

class ConnectorCheck(unittest.TestCase):
    def test_not_configured_without_token(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            r = connector_check()
        self.assertEqual(r["status"], "not-configured")
    def test_token_never_returned(self):
        with mock.patch.dict(os.environ, {"FLY_API_TOKEN": "secret-x"}, clear=True), \
             mock.patch("receipt_sprite.server.urllib.request.urlopen",
                        side_effect=OSError("down")):
            r = connector_check()
        self.assertEqual(r["status"], "error")
        self.assertNotIn("secret-x", str(r))
if __name__ == "__main__":
    unittest.main()
