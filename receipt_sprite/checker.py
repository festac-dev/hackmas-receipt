"""Deterministic receipt checking. No model, no network: arithmetic and rules.

A receipt is a dict:
  {merchant, date (YYYY-MM-DD), currency, items:[{name, qty, price}],
   tax, total, reference (optional)}
All money is handled in integer minor units (cents/kobo) to avoid float drift.
"""
from __future__ import annotations
import hashlib, json, re
from datetime import date
from decimal import Decimal, InvalidOperation

def minor(value) -> int:
    """Convert a money value (str/float/int) to integer minor units."""
    if isinstance(value,bool) or value is None: raise ValueError(f"not a money value: {value!r}")
    try:
        d=Decimal(str(value))
        if not d.is_finite(): raise ValueError(f"not a money value: {value!r}")
        return int((d * 100).to_integral_value())
    except (InvalidOperation, ValueError):
        raise ValueError(f"not a money value: {value!r}")

def fingerprint(receipt: dict) -> str:
    """Stable hash of the identifying fields, for duplicate detection."""
    core = {
        "merchant": str(receipt.get("merchant", "")).strip().lower(),
        "date": receipt.get("date"),
        "currency": str(receipt.get("currency", "")).upper(),
        "total": minor(receipt["total"]) if receipt.get("total") is not None else None,
        "reference": receipt.get("reference"),
        "items": sorted(
            (str(i.get("name", "")).strip().lower(), i.get("qty", 1), minor(i.get("price", 0)))
            for i in receipt.get("items", [])
        ),
    }
    return hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:16]

def check(receipt: dict, *, expected_total=None, expected_currency=None,
          seen: set[str] | None = None, today: date | None = None) -> dict:
    """Return {verdict: ok|flagged|rejected, reasons:[...], computed:{...}}."""
    reasons, hard = [], []
    today = today or date.today()

    for field in ("merchant", "date", "currency", "items", "total"):
        if receipt.get(field) in (None, "", []):
            hard.append(f"missing field: {field}")
    if hard:
        return {"verdict": "rejected", "reasons": hard, "computed": {}}

    try:
        total = minor(receipt["total"])
        tax = minor(receipt.get("tax", 0))
        if not isinstance(receipt["items"],list) or not all(isinstance(i,dict) for i in receipt["items"]):
            raise ValueError("items must be a list of objects")
        for i in receipt["items"]:
            q=i.get("qty",1)
            if not isinstance(q,int) or isinstance(q,bool) or q<=0: raise ValueError("item qty must be a positive integer")
        subtotal = sum(minor(i["price"]) * int(i.get("qty", 1)) for i in receipt["items"])
    except (ValueError, KeyError, TypeError) as e:
        return {"verdict": "rejected", "reasons": [f"unreadable amounts: {e}"], "computed": {}}

    if subtotal + tax != total:
        reasons.append(
            f"arithmetic mismatch: items {subtotal/100:.2f} + tax {tax/100:.2f} "
            f"= {(subtotal+tax)/100:.2f}, receipt says {total/100:.2f}")
    if total <= 0:
        hard.append("total is not positive")
    if any(minor(i["price"]) < 0 for i in receipt["items"]):
        reasons.append("negative item price (refund or tamper?)")

    try:
        d = date.fromisoformat(str(receipt["date"]))
        if d > today:
            reasons.append(f"date {d} is in the future")
    except ValueError:
        hard.append(f"unparseable date: {receipt['date']!r}")

    cur = str(receipt["currency"]).upper()
    if not re.fullmatch(r"[A-Z]{3}", cur):
        reasons.append(f"currency {cur!r} is not a 3-letter code")
    if expected_currency and cur != expected_currency.upper():
        reasons.append(f"currency {cur}, expected {expected_currency.upper()}")
    if expected_total is not None:
        try:
            if minor(expected_total) != total:
                reasons.append(f"total {total/100:.2f}, expected {minor(expected_total)/100:.2f}")
        except ValueError:
            reasons.append("expected total is not a readable amount")

    fp = fingerprint(receipt)
    if seen is not None and fp in seen:
        reasons.append(f"duplicate receipt (fingerprint {fp} already seen)")

    verdict = "rejected" if hard else ("flagged" if reasons else "ok")
    return {"verdict": verdict, "reasons": hard + reasons,
            "computed": {"subtotal": subtotal / 100, "tax": tax / 100,
                         "total": total / 100, "fingerprint": fp}}
