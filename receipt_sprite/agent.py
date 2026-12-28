"""Receipt Sprite: a tiny persistent agent.

It remembers every receipt fingerprint it has checked (a JSON ledger on
disk), so the same receipt submitted twice gets flagged the second time.
That memory is the point of running it on a Sprite: the sandbox persists
between calls, so the ledger survives restarts without a database.
"""
from __future__ import annotations
import json, os
from .checker import check

class ReceiptSprite:
    def __init__(self, ledger_path: str = "ledger.json"):
        self.ledger_path = ledger_path
        self.history_path = ledger_path + ".history.json"
        self.history = []
        if os.path.exists(self.history_path):
            try:
                with open(self.history_path) as f:
                    data = json.load(f)
                    self.history = data if isinstance(data, list) else []
            except (ValueError, OSError):
                self.history = []
        self.seen: set[str] = set()
        if os.path.exists(ledger_path):
            try:
                with open(ledger_path) as f:
                    data=json.load(f)
                    # A corrupt/wrong-shaped ledger must not silently become
                    # a set of dict keys; only a list of strings counts.
                    self.seen = set(data) if isinstance(data,list) and all(isinstance(x,str) for x in data) else set()
            except (ValueError, OSError):
                self.seen = set()

    def _save(self):
        parent=os.path.dirname(os.path.abspath(self.ledger_path)); os.makedirs(parent,exist_ok=True)
        tmp = self.ledger_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(sorted(self.seen), f)
        os.replace(tmp, self.ledger_path)

    def handle(self, message) -> dict:
        if not isinstance(message,dict):
            return {"verdict":"rejected","reasons":["message must be an object"],"computed":{}}
        """One agent turn. message: {receipt, expected_total?, expected_currency?}"""
        receipt = message.get("receipt")
        if not isinstance(receipt, dict):
            return {"verdict": "rejected", "reasons": ["no receipt object"], "computed": {}}
        result = check(receipt,
                       expected_total=message.get("expected_total"),
                       expected_currency=message.get("expected_currency"),
                       seen=self.seen)
        fp = result["computed"].get("fingerprint")
        if fp and result["verdict"] != "rejected":
            self.seen.add(fp)
            self._save()
        if result["verdict"] != "rejected":
            # Summary only (no full receipt): merchant/date/total/verdict.
            self.history.append({"merchant": receipt.get("merchant"),
                                 "date": receipt.get("date"),
                                 "currency": receipt.get("currency"),
                                 "total": receipt.get("total"),
                                 "verdict": result["verdict"],
                                 "fingerprint": fp})
            self.history = self.history[-500:]
            parent = os.path.dirname(os.path.abspath(self.history_path))
            os.makedirs(parent, exist_ok=True)
            tmp = self.history_path + ".tmp"
            with open(tmp, "w") as f: json.dump(self.history[-500:], f)
            os.replace(tmp, self.history_path)
        result["remembered"] = len(self.seen)
        result["reply"] = {
            "ok": "Receipt checks out. Arithmetic, date and currency all agree.",
            "flagged": "Hold on: " + "; ".join(result["reasons"]),
            "rejected": "I can't accept this receipt: " + "; ".join(result["reasons"]),
        }[result["verdict"]]
        return result
