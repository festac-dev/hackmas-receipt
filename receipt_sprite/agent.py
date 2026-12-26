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
        self.seen: set[str] = set()
        if os.path.exists(ledger_path):
            try:
                with open(ledger_path) as f:
                    self.seen = set(json.load(f))
            except (ValueError, OSError):
                self.seen = set()

    def _save(self):
        tmp = self.ledger_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(sorted(self.seen), f)
        os.replace(tmp, self.ledger_path)

    def handle(self, message: dict) -> dict:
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
        result["remembered"] = len(self.seen)
        result["reply"] = {
            "ok": "Receipt checks out. Arithmetic, date and currency all agree.",
            "flagged": "Hold on: " + "; ".join(result["reasons"]),
            "rejected": "I can't accept this receipt: " + "; ".join(result["reasons"]),
        }[result["verdict"]]
        return result
