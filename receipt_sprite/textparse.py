"""OCR-free receipt text parser: turns pasted/typed receipt text (the
output of any OCR, email receipt, or manual transcription) into the
structured receipt dict checker.check() expects. It does not read images
and does not claim to: unparsed lines come back as warnings."""
from __future__ import annotations
import re
from datetime import datetime
MONEY=r"[$€£₦]?\s*(\d{1,3}(?:,\d{3})*(?:\.\d{2})?|\d+(?:\.\d{2})?)"
SYMBOLS={"$":"USD","€":"EUR","£":"GBP","₦":"NGN"}
def _amount(s): return float(s.replace(",",""))
def parse_receipt_text(text):
    if not isinstance(text,str) or not text.strip(): raise ValueError("receipt text is required")
    if len(text)>50_000: raise ValueError("receipt text too large")
    lines=[l.strip() for l in text.splitlines() if l.strip()]
    receipt={"items":[]}; warnings=[]; currency=None
    for sym,code in SYMBOLS.items():
        if sym in text: currency=code; break
    m=re.search(r"\b(USD|EUR|GBP|NGN|KES|GHS|ZAR)\b",text)
    if m: currency=m.group(1)
    receipt["currency"]=currency or "USD"
    if not currency: warnings.append("currency not found; defaulted to USD")
    for i,line in enumerate(lines):
        low=line.lower()
        # date
        if "date" not in receipt:
            dm=re.search(r"\b(\d{4}-\d{2}-\d{2})\b",line) or re.search(r"\b(\d{1,2})[/-](\d{1,2})[/-](\d{4})\b",line)
            if dm:
                try:
                    receipt["date"]=dm.group(1) if len(dm.group(1))==10 else \
                        datetime(int(dm.group(3)),int(dm.group(2)),int(dm.group(1))).date().isoformat()
                    continue
                except ValueError: warnings.append(f"unparseable date line: {line}")
        rm=re.search(r"(?:ref(?:erence)?|receipt\s*(?:no|#)|invoice)\s*[:#]?\s*([A-Za-z0-9][A-Za-z0-9-]{2,})",line,re.I)
        if rm and "reference" not in receipt: receipt["reference"]=rm.group(1); continue
        tm=re.search(r"^(?:grand\s*)?total\b[^0-9$€£₦]*"+MONEY+r"\s*$",line,re.I)
        if tm: receipt["total"]=_amount(tm.group(1)); continue
        xm=re.search(r"^(?:tax|vat|gst)\b[^0-9$€£₦]*"+MONEY+r"\s*$",line,re.I)
        if xm: receipt["tax"]=_amount(xm.group(1)); continue
        if re.match(r"^(subtotal|change|cash|card|balance|amount paid|paid)\b",low): continue
        # item: "2 x Coffee 4.50" | "Coffee x2 9.00" | "Coffee 4.50"
        im=re.match(r"^(?:(\d+)\s*[x×]\s*)?(.+?)(?:\s*[x×]\s*(\d+))?\s+"+MONEY+r"\s*$",line)
        if im and any(c.isalpha() for c in im.group(2)):
            qty=int(im.group(1) or im.group(3) or 1)
            total_line=_amount(im.group(4))
            # "2 x Coffee 9.00" is ambiguous: treat amount as line total,
            # store unit price so qty*price reconstructs it exactly.
            receipt["items"].append({"name":im.group(2).strip(" -"),"qty":qty,
                                     "price":round(total_line/qty,2) if qty else total_line})
            continue
        if i==0 and "merchant" not in receipt:
            receipt["merchant"]=line[:80]; continue
        warnings.append(f"unparsed line: {line}")
    if "merchant" not in receipt and lines: receipt["merchant"]=lines[0][:80]
    receipt.setdefault("tax",0)
    missing=[f for f in ("merchant","date","total") if f not in receipt]+([] if receipt["items"] else ["items"])
    return {"receipt":receipt,"warnings":warnings,"missing":missing,
            "method":"text-parse (no OCR; paste OCR/email/manual text)"}
