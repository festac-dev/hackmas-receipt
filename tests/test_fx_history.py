import io, json, os, tempfile, unittest
from receipt_sprite.fx import convert
from receipt_sprite.agent import ReceiptSprite
RECEIPT={"merchant":"Corner Store","date":"2026-12-20","currency":"USD",
 "items":[{"name":"Coffee","qty":1,"price":"4.50"}],"tax":"0.50","total":"5.00","reference":"R1"}
class Fx(unittest.TestCase):
    def test_convert_injected(self):
        payload=json.dumps({"base":"USD","date":"2026-12-24","rates":{"EUR":0.935}}).encode()
        r=convert(100,"USD","EUR",opener=lambda req,timeout=15: io.BytesIO(payload))
        self.assertEqual(r["converted"],93.5)
    def test_ngn_unavailable_not_invented(self):
        payload=json.dumps({"base":"USD","date":"2026-12-24","rates":{}}).encode()
        r=convert(100,"USD","NGN",opener=lambda req,timeout=15: io.BytesIO(payload))
        self.assertIsNone(r["converted"]); self.assertEqual(r["unavailable"],"NGN")
class History(unittest.TestCase):
    def test_history_persists_summaries(self):
        with tempfile.TemporaryDirectory() as d:
            path=os.path.join(d,"ledger.json")
            a=ReceiptSprite(path); a.handle({"receipt":RECEIPT})
            b=ReceiptSprite(path)
            self.assertEqual(len(b.history),1)
            self.assertEqual(b.history[0]["merchant"],"Corner Store")
            self.assertNotIn("items",b.history[0])
if __name__=="__main__": unittest.main()
