import unittest
from receipt_sprite.textparse import parse_receipt_text
from receipt_sprite.checker import check
SAMPLE="""Corner Store
2026-12-20
2 x Coffee 9.00
Bagel 3.25
Tax 0.98
Total $13.23
Ref: DEMO-1"""
class TestTextParse(unittest.TestCase):
    def test_sample_parses_and_checks_ok(self):
        out=parse_receipt_text(SAMPLE); r=out["receipt"]
        self.assertEqual(r["merchant"],"Corner Store"); self.assertEqual(r["total"],13.23)
        self.assertEqual(r["currency"],"USD"); self.assertEqual(r["reference"],"DEMO-1")
        self.assertEqual(len(r["items"]),2); self.assertEqual(out["missing"],[])
        self.assertEqual(check(r)["verdict"],"ok")
    def test_naira_and_slash_date(self):
        out=parse_receipt_text("Mama Put\n20/12/2026\nJollof rice 1500.00\nVAT 0.00\nTotal ₦1500.00")
        self.assertEqual(out["receipt"]["currency"],"NGN")
        self.assertEqual(out["receipt"]["date"],"2026-12-20")
    def test_missing_fields_reported_not_invented(self):
        out=parse_receipt_text("Some Shop\nCoffee 4.50")
        self.assertIn("total",out["missing"]); self.assertIn("date",out["missing"])
    def test_empty_rejected(self):
        self.assertRaises(ValueError,parse_receipt_text,"  ")
if __name__=="__main__": unittest.main()
