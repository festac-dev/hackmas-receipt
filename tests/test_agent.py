import os, sys, tempfile, unittest
sys.path.insert(0, ".")
from receipt_sprite.agent import ReceiptSprite
from tests.test_checker import GOOD

class TestAgent(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.path = os.path.join(self.dir, "ledger.json")
    def test_remembers_and_flags_duplicate(self):
        s = ReceiptSprite(self.path)
        self.assertEqual(s.handle({"receipt": GOOD})["verdict"], "ok")
        second = s.handle({"receipt": GOOD})
        self.assertEqual(second["verdict"], "flagged")
        self.assertIn("duplicate", second["reply"])
    def test_memory_survives_restart(self):
        ReceiptSprite(self.path).handle({"receipt": GOOD})
        again = ReceiptSprite(self.path).handle({"receipt": GOOD})
        self.assertEqual(again["verdict"], "flagged")
    def test_rejected_not_remembered(self):
        s = ReceiptSprite(self.path)
        s.handle({"receipt": {"merchant": "x"}})
        self.assertEqual(len(s.seen), 0)
    def test_no_receipt(self):
        self.assertEqual(ReceiptSprite(self.path).handle({})["verdict"], "rejected")

if __name__ == "__main__":
    unittest.main()
