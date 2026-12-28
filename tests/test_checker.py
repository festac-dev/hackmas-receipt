import sys, unittest
from datetime import date
sys.path.insert(0, ".")
from receipt_sprite.checker import check, fingerprint, minor

GOOD = {"merchant": "Corner Store", "date": "2026-12-20", "currency": "USD",
        "items": [{"name": "Coffee", "qty": 2, "price": "4.50"},
                  {"name": "Bagel", "qty": 1, "price": "3.25"}],
        "tax": "0.98", "total": "13.23", "reference": "R1"}
TODAY = date(2026, 12, 26)

class TestChecker(unittest.TestCase):
    def test_minor(self):
        self.assertEqual(minor("13.23"), 1323)
        self.assertEqual(minor(0.1 + 0.2), 30)
    def test_good_receipt_ok(self):
        r = check(GOOD, today=TODAY)
        self.assertEqual(r["verdict"], "ok"); self.assertEqual(r["reasons"], [])
    def test_arithmetic_mismatch_flagged(self):
        r = check({**GOOD, "total": "99.99"}, today=TODAY)
        self.assertEqual(r["verdict"], "flagged")
        self.assertIn("arithmetic mismatch", r["reasons"][0])
    def test_missing_field_rejected(self):
        r = check({"merchant": "x"}, today=TODAY)
        self.assertEqual(r["verdict"], "rejected")
    def test_future_date_flagged(self):
        r = check({**GOOD, "date": "2027-01-01"}, today=TODAY)
        self.assertEqual(r["verdict"], "flagged")
    def test_expected_total_and_currency(self):
        r = check(GOOD, expected_total="10.00", expected_currency="NGN", today=TODAY)
        self.assertEqual(r["verdict"], "flagged"); self.assertEqual(len(r["reasons"]), 2)
    def test_duplicate_flagged(self):
        fp = fingerprint(GOOD)
        r = check(GOOD, seen={fp}, today=TODAY)
        self.assertTrue(any("duplicate" in x for x in r["reasons"]))
    def test_fingerprint_stable(self):
        self.assertEqual(fingerprint(GOOD), fingerprint(dict(GOOD)))

if __name__ == "__main__":
    unittest.main()

class TestHardening(unittest.TestCase):
    def test_bool_money_rejected(self):
        r=dict(GOOD); r["total"]=True
        self.assertEqual(check(r)["verdict"],"rejected")
    def test_bad_qty_rejected(self):
        r=dict(GOOD); r["items"]=[{"name":"x","qty":0,"price":"1.00"}]
        self.assertEqual(check(r)["verdict"],"rejected")
    def test_bad_expected_total_flagged_not_crash(self):
        self.assertEqual(check(GOOD,expected_total="abc")["verdict"],"flagged")
