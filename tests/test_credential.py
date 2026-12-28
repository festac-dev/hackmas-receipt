import copy, json, os, threading, unittest, urllib.request, urllib.error
from datetime import datetime, timezone
from unittest import mock
from receipt_sprite.credential import (issue_credential, verify_credential,
                                       receipt_hash, CredentialError)

SECRET = "test-signing-secret-0123456789"
RECEIPT = {"merchant": "Corner Store", "date": "2026-12-20", "currency": "USD",
           "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                     {"name": "Bagel", "qty": 1, "price": "3.25"}],
           "tax": "0.98", "total": "13.23", "reference": "DEMO-1"}
NOW = datetime(2026, 12, 27, 12, 0, 0, tzinfo=timezone.utc)

class IssueVerify(unittest.TestCase):
    def test_round_trip_shape_and_secret_not_leaked(self):
        c = issue_credential(RECEIPT, "ok", SECRET, now=NOW)
        self.assertEqual(set(c), {"kind", "v", "receipt_hash", "verdict",
                                  "issued_at", "signature"})
        self.assertEqual(c["kind"], "receipt-sprite-credential")
        self.assertEqual(c["v"], 1)
        self.assertEqual(c["receipt_hash"], receipt_hash(RECEIPT))
        self.assertEqual(c["issued_at"], "2026-12-27T12:00:00Z")
        self.assertNotIn(SECRET, json.dumps(c))
        self.assertTrue(verify_credential(c, SECRET))
        self.assertTrue(verify_credential(c, SECRET, receipt=RECEIPT))

    def test_accepts_checker_result_dict(self):
        c = issue_credential(RECEIPT, {"verdict": "flagged", "reasons": ["x"]},
                             SECRET, now=NOW)
        self.assertEqual(c["verdict"], "flagged")
        self.assertTrue(verify_credential(c, SECRET))

    def test_key_order_does_not_change_hash(self):
        reordered = dict(reversed(list(RECEIPT.items())))
        self.assertEqual(receipt_hash(RECEIPT), receipt_hash(reordered))

    def test_no_secret_fails_closed(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(CredentialError):
                issue_credential(RECEIPT, "ok")
            c = issue_credential(RECEIPT, "ok", SECRET, now=NOW)
            self.assertFalse(verify_credential(c))  # no env secret
        with self.assertRaises(CredentialError):
            issue_credential(RECEIPT, "ok", "")
        with self.assertRaises(CredentialError):
            issue_credential(RECEIPT, "ok", "short")
        self.assertFalse(verify_credential(c, "short"))

    def test_env_secret_used_when_not_passed(self):
        with mock.patch.dict(os.environ, {"RECEIPT_SIGNING_SECRET": SECRET}):
            c = issue_credential(RECEIPT, "ok", now=NOW)
            self.assertTrue(verify_credential(c))

    def test_tamper_any_field_fails(self):
        c = issue_credential(RECEIPT, "ok", SECRET, now=NOW)
        for field, bad in [("verdict", "rejected"),
                           ("issued_at", "2026-12-28T12:00:00Z"),
                           ("receipt_hash", "0" * 64),
                           ("kind", "other"), ("v", 2),
                           ("signature", "0" * 64)]:
            t = copy.deepcopy(c); t[field] = bad
            self.assertFalse(verify_credential(t, SECRET), field)
        extra = dict(c, admin=True)
        self.assertFalse(verify_credential(extra, SECRET))
        missing = {k: v for k, v in c.items() if k != "verdict"}
        self.assertFalse(verify_credential(missing, SECRET))

    def test_wrong_secret_and_wrong_receipt_fail(self):
        c = issue_credential(RECEIPT, "ok", SECRET, now=NOW)
        self.assertFalse(verify_credential(c, "other-signing-secret-012345"))
        altered = dict(RECEIPT, total="99.99")
        self.assertFalse(verify_credential(c, SECRET, receipt=altered))

    def test_malformed_never_raises(self):
        for bad in (None, "x", [], {}, {"kind": 1}, 42):
            self.assertFalse(verify_credential(bad, SECRET))
        with self.assertRaises(CredentialError):
            issue_credential(RECEIPT, "great", SECRET)
        with self.assertRaises(CredentialError):
            issue_credential("not-a-dict", "ok", SECRET)
        with self.assertRaises(CredentialError):
            issue_credential({}, "ok", SECRET)

class CredentialEndpoints(unittest.TestCase):
    def setUp(self):
        from http.server import ThreadingHTTPServer
        from receipt_sprite.server import Handler
        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def post(self, path, obj, headers=None):
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(obj).encode(), method="POST",
            headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_issue_then_verify_and_tamper(self):
        env = {"RECEIPT_SIGNING_SECRET": SECRET}
        with mock.patch.dict(os.environ, env, clear=False):
            os.environ.pop("SPRITE_TOKEN", None)
            code, out = self.post("/credential", {"receipt": RECEIPT})
            self.assertEqual(code, 200)
            cred = out["credential"]
            self.assertEqual(cred["verdict"], "ok")
            code, out = self.post("/verify-credential",
                                  {"credential": cred, "receipt": RECEIPT})
            self.assertEqual((code, out["valid"]), (200, True))
            cred["verdict"] = "rejected"
            code, out = self.post("/verify-credential", {"credential": cred})
            self.assertEqual((code, out["valid"]), (200, False))

    def test_client_cannot_dictate_verdict(self):
        tampered = dict(RECEIPT, total="23.23")
        with mock.patch.dict(os.environ, {"RECEIPT_SIGNING_SECRET": SECRET}):
            os.environ.pop("SPRITE_TOKEN", None)
            code, out = self.post("/credential",
                                  {"receipt": tampered, "verdict": "ok"})
            self.assertEqual(code, 200)
            self.assertEqual(out["credential"]["verdict"], "flagged")

    def test_no_signing_secret_is_503_fail_closed(self):
        with mock.patch.dict(os.environ, {}):
            os.environ.pop("RECEIPT_SIGNING_SECRET", None)
            os.environ.pop("SPRITE_TOKEN", None)
            code, _ = self.post("/credential", {"receipt": RECEIPT})
            self.assertEqual(code, 503)
            code, _ = self.post("/verify-credential", {"credential": {}})
            self.assertEqual(code, 503)

    def test_token_guard_applies(self):
        env = {"RECEIPT_SIGNING_SECRET": SECRET, "SPRITE_TOKEN": "tok-123"}
        with mock.patch.dict(os.environ, env):
            code, _ = self.post("/credential", {"receipt": RECEIPT})
            self.assertEqual(code, 401)
            code, _ = self.post("/credential", {"receipt": RECEIPT},
                                {"Authorization": "Bearer tok-123"})
            self.assertEqual(code, 200)

if __name__ == "__main__":
    unittest.main()
