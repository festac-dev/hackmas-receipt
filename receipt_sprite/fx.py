"""Live ECB reference-rate conversion via Frankfurter (keyless).
ECB publishes ~30 currencies; NGN is not one and is reported unavailable,
never invented. Reference rate != settlement rate."""
import json, urllib.error, urllib.parse, urllib.request
def convert(amount, from_cur, to_cur, opener=None):
    frm, to = str(from_cur or "").upper().strip(), str(to_cur or "").upper().strip()
    if len(frm) != 3 or len(to) != 3:
        raise ValueError("currency codes must be 3 letters")
    if frm == to:
        return {"amount": amount, "from": frm, "to": to, "converted": amount,
                "rate": 1.0, "date": None, "source": "same currency"}
    url = "https://api.frankfurter.dev/v1/latest?" + urllib.parse.urlencode(
        {"base": frm, "symbols": to})
    req = urllib.request.Request(url, headers={"user-agent": "receipt-sprite/0.3"})
    open_fn = opener or urllib.request.urlopen
    try:
        with open_fn(req, timeout=15) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code != 404: raise
        data = {"rates": {}, "date": None}  # unknown symbol: unavailable, below
    rate = data.get("rates", {}).get(to)
    if rate is None:
        return {"amount": amount, "from": frm, "to": to, "converted": None,
                "rate": None, "date": data.get("date"),
                "source": "Frankfurter/ECB", "unavailable": to,
                "note": f"ECB does not publish {to}; conversion not claimed."}
    return {"amount": amount, "from": frm, "to": to,
            "converted": round(float(amount) * rate, 2), "rate": rate,
            "date": data.get("date"),
            "source": "Frankfurter (ECB reference rate, keyless live fetch)"}
