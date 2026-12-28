import copy, json, os, threading, unittest, urllib.request, urllib.error
from datetime import datetime, timezone
from unittest import mock

from receipt_sprite.credential import (
    issue_credential, issue_credential_v2, verify_credential_v2,
    signing_public_key, CredentialError)

SECRET = "test-secret-for-v2-credentials-only"
RECEIPT = {"merchant": "Corner Store", "date": "2026-12-20", "currency": "USD",
           "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                     {"name": "Bagel", "qty": 1, "price": "3.25"}],
           "tax": "0.98", "total": "13.23", "reference": "DEMO-1"}
NOW = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)


class V2Credentials(unittest.TestCase):
    def test_round_trip_offline_no_secret_needed(self):
        c = issue_credential_v2(RECEIPT, "ok", SECRET, now=NOW)
        self.assertEqual(c["v"], 2)
        self.assertEqual(c["alg"], "Ed25519")
        self.assertNotIn(SECRET, json.dumps(c))
        # Verification needs only the public key: no secret in env.
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertTrue(verify_credential_v2(
                c, receipt=RECEIPT,
                pinned_public_key=signing_public_key(SECRET)))

    def test_tamper_fails(self):
        c = issue_credential_v2(RECEIPT, "ok", SECRET, now=NOW)
        for mutate in (
                lambda d: d.update(verdict="flagged"),
                lambda d: d.update(issued_at="2026-12-29T12:00:00Z"),
                lambda d: d.update(receipt_hash="0" * 64),
                lambda d: d.update(signature="0" * 128)):
            bad = copy.deepcopy(c); mutate(bad)
            self.assertFalse(verify_credential_v2(bad, receipt=RECEIPT))

    def test_wrong_receipt_and_wrong_pin_fail(self):
        c = issue_credential_v2(RECEIPT, "ok", SECRET, now=NOW)
        other = dict(RECEIPT, total="99.99")
        self.assertFalse(verify_credential_v2(c, receipt=other))
        self.assertFalse(verify_credential_v2(
            c, pinned_public_key=signing_public_key("another-secret-16+chars")))

    def test_self_signed_forgery_fails_against_pin(self):
        # Attacker issues with their own secret: self-consistent, but
        # not this issuer. Pinning is what catches it.
        forged = issue_credential_v2(RECEIPT, "ok",
                                     "attacker-secret-16+chars", now=NOW)
        self.assertTrue(verify_credential_v2(forged, receipt=RECEIPT))
        self.assertFalse(verify_credential_v2(
            forged, receipt=RECEIPT,
            pinned_public_key=signing_public_key(SECRET)))

    def test_no_secret_fails_closed(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(CredentialError):
                issue_credential_v2(RECEIPT, "ok")
            self.assertIsNone(signing_public_key())


class V2Server(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from http.server import ThreadingHTTPServer
        from receipt_sprite import server
        server._hits.clear()
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.port = cls.httpd.server_address[1]
        cls.thread = threading.Thread(target=cls.httpd.serve_forever,
                                      daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown(); cls.httpd.server_close()

    def _req(self, path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as r:
                return r.status, json.loads(r.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")

    def test_public_key_and_v2_flow_and_guards(self):
        env = {"RECEIPT_SIGNING_SECRET": SECRET}
        with mock.patch.dict(os.environ, env):
            status, key = self._req("/public-key")
            self.assertEqual(status, 200)
            self.assertEqual(key["public_key"], signing_public_key(SECRET))

            status, out = self._req("/credential", {"receipt": RECEIPT})
            self.assertEqual(status, 200)
            cred = out["credential"]
            self.assertEqual(cred["v"], 2)
            self.assertTrue(verify_credential_v2(
                cred, receipt=RECEIPT, pinned_public_key=key["public_key"]))

            status, out = self._req(
                "/verify-credential",
                {"credential": cred, "receipt": RECEIPT})
            self.assertEqual((status, out["valid"]), (200, True))
            bad = dict(cred, verdict="flagged")
            status, out = self._req(
                "/verify-credential",
                {"credential": bad, "receipt": RECEIPT})
            self.assertEqual((status, out["valid"]), (200, False))

            # Legacy v1 HMAC credential still verifies on the server.
            v1 = issue_credential(RECEIPT, "ok", SECRET, now=NOW)
            status, out = self._req(
                "/verify-credential", {"credential": v1, "receipt": RECEIPT})
            self.assertEqual((status, out["valid"]), (200, True))

            # History is never public, even with no token configured.
            status, _ = self._req("/history")
            self.assertEqual(status, 401)

            # Oversized body and item flood are refused, not processed.
            status, _ = self._req("/check", {"receipt": dict(
                RECEIPT, merchant="x" * 70_000)})
            self.assertEqual(status, 413)
            status, _ = self._req("/check", {"receipt": dict(
                RECEIPT, items=[{"name": "a", "qty": 1, "price": "1.00"}] * 201)})
            self.assertEqual(status, 413)


if __name__ == "__main__":
    unittest.main()
