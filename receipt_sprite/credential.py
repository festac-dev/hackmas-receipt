"""HMAC-SHA256 signed receipt credentials. Stdlib only.

A credential attests: "this receipt (by hash) got this verdict at this
time", signed with a server secret from the RECEIPT_SIGNING_SECRET
environment variable.

Honest limit: this is HMAC, not a public-key signature. Anyone who can
verify a credential holds the shared secret and could also forge one.
Verification is therefore for trusted parties (the issuer itself, an
internal auditor with the secret, or POST /verify-credential on the
issuer's server), not for the general public. Ed25519 would remove
that limit; it is not in the Python standard library, so it is not
pretended here.

Fail closed: with no secret (or a too-short one) issuing raises and
verifying returns False. There is no default/dev secret.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
from datetime import datetime, timezone

KIND = "receipt-sprite-credential"
VERSION = 1
SECRET_ENV = "RECEIPT_SIGNING_SECRET"
MIN_SECRET_LEN = 16
VERDICTS = ("ok", "flagged", "rejected")
_FIELDS = {"kind", "v", "receipt_hash", "verdict", "issued_at", "signature"}
_HEX64 = re.compile(r"[0-9a-f]{64}")


class CredentialError(ValueError):
    """Issuing was refused (no/short secret, bad receipt or verdict)."""


def canonical_json(obj) -> bytes:
    """Deterministic JSON bytes: sorted keys, tight separators, UTF-8."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def receipt_hash(receipt: dict) -> str:
    """Full SHA-256 of the canonical receipt JSON (not the 16-char
    duplicate fingerprint in checker.py, which is too short to attest)."""
    if not isinstance(receipt, dict) or not receipt:
        raise CredentialError("receipt must be a non-empty JSON object")
    return hashlib.sha256(canonical_json(receipt)).hexdigest()


def _secret(secret: str | None) -> str | None:
    s = os.environ.get(SECRET_ENV) if secret is None else secret
    if not isinstance(s, str) or len(s) < MIN_SECRET_LEN:
        return None
    return s


def _verdict_str(verdict) -> str:
    # Accept a verdict string or a checker.check() result dict.
    v = verdict.get("verdict") if isinstance(verdict, dict) else verdict
    if v not in VERDICTS:
        raise CredentialError(f"verdict must be one of {VERDICTS}, got {v!r}")
    return v


def _sign(payload: dict, secret: str) -> str:
    return hmac.new(secret.encode("utf-8"), canonical_json(payload),
                    hashlib.sha256).hexdigest()


def issue_credential(receipt: dict, verdict, secret: str | None = None,
                     *, now: datetime | None = None) -> dict:
    """Return {kind, v, receipt_hash, verdict, issued_at, signature}.

    Raises CredentialError if no usable secret is configured (fail
    closed), the receipt is not an object, or the verdict is unknown.
    The secret is never included in the credential.
    """
    s = _secret(secret)
    if s is None:
        raise CredentialError(
            f"refusing to issue: {SECRET_ENV} is unset or shorter than "
            f"{MIN_SECRET_LEN} characters")
    payload = {
        "kind": KIND,
        "v": VERSION,
        "receipt_hash": receipt_hash(receipt),
        "verdict": _verdict_str(verdict),
        "issued_at": (now or datetime.now(timezone.utc))
                     .astimezone(timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    return {**payload, "signature": _sign(payload, s)}


def verify_credential(cred, secret: str | None = None,
                      *, receipt: dict | None = None) -> bool:
    """Constant-time signature check. Returns False (never raises) for
    a missing/short secret, malformed credential, any tampered field,
    wrong secret, or — when `receipt` is given — a receipt whose hash
    does not match the credential."""
    s = _secret(secret)
    if s is None or not isinstance(cred, dict) or set(cred) != _FIELDS:
        return False
    if cred["kind"] != KIND or cred["v"] != VERSION:
        return False
    if cred["verdict"] not in VERDICTS:
        return False
    if not isinstance(cred["receipt_hash"], str) \
            or not _HEX64.fullmatch(cred["receipt_hash"]):
        return False
    if not isinstance(cred["signature"], str) \
            or not _HEX64.fullmatch(cred["signature"]):
        return False
    if not isinstance(cred["issued_at"], str):
        return False
    try:
        datetime.strptime(cred["issued_at"], "%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return False
    if receipt is not None:
        try:
            if not hmac.compare_digest(receipt_hash(receipt),
                                       cred["receipt_hash"]):
                return False
        except CredentialError:
            return False
    payload = {k: cred[k] for k in _FIELDS - {"signature"}}
    return hmac.compare_digest(_sign(payload, s), cred["signature"])
