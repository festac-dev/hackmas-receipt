"""Signed receipt credentials. Stdlib only.

v2 (current): Ed25519 public-key signatures (see ed25519.py),
verifiable offline by anyone holding the pinned public key from
GET /public-key. The signing seed is derived from the deployment
secret in RECEIPT_SIGNING_SECRET, so no extra key material exists.

v1 (legacy, still verifiable on the server): HMAC-SHA256. Anyone who
can verify an HMAC credential holds the shared secret and could also
forge one, which is exactly the limit v2 removes.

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


# --- v2: Ed25519 public-key credentials (offline-verifiable) ---
# The signing seed is derived from the same deployment secret, so no
# new secret material exists to store or leak: seed =
# SHA-256("receipt-sprite-ed25519-v2" || secret). Rotating the secret
# rotates the keypair. Anyone can verify a v2 credential offline with
# the public key from GET /public-key; pin that key (compare its
# fingerprint out of band) rather than trusting the key embedded in a
# credential, which alone only proves self-consistency.
from . import ed25519 as _ed

VERSION2 = 2
ALG = "Ed25519"
_FIELDS2 = {"kind", "v", "alg", "receipt_hash", "verdict", "issued_at",
            "public_key", "signature"}
_HEX128 = re.compile(r"[0-9a-f]{128}")
_pub_cache: dict[str, str] = {}


def _seed(secret: str) -> bytes:
    return hashlib.sha256(
        b"receipt-sprite-ed25519-v2\x00" + secret.encode("utf-8")).digest()


def signing_public_key(secret: str | None = None) -> str | None:
    """Hex Ed25519 public key for the configured secret, or None if no
    usable secret is configured (fail closed, like issuing)."""
    s = _secret(secret)
    if s is None:
        return None
    tag = hashlib.sha256(s.encode("utf-8")).hexdigest()
    if tag not in _pub_cache:
        _pub_cache.clear()
        _pub_cache[tag] = _ed.public_key(_seed(s)).hex()
    return _pub_cache[tag]


def public_key_fingerprint(public_key_hex: str) -> str:
    return hashlib.sha256(bytes.fromhex(public_key_hex)).hexdigest()


def issue_credential_v2(receipt: dict, verdict, secret: str | None = None,
                        *, now: datetime | None = None) -> dict:
    """Ed25519-signed credential; verifiable offline by anyone holding
    the public key. Raises CredentialError with no usable secret."""
    s = _secret(secret)
    if s is None:
        raise CredentialError(
            f"refusing to issue: {SECRET_ENV} is unset or shorter than "
            f"{MIN_SECRET_LEN} characters")
    payload = {
        "kind": KIND,
        "v": VERSION2,
        "alg": ALG,
        "receipt_hash": receipt_hash(receipt),
        "verdict": _verdict_str(verdict),
        "issued_at": (now or datetime.now(timezone.utc))
                     .astimezone(timezone.utc)
                     .strftime("%Y-%m-%dT%H:%M:%SZ"),
        "public_key": signing_public_key(s),
    }
    sig = _ed.sign(_seed(s), canonical_json(payload)).hex()
    return {**payload, "signature": sig}


def verify_credential_v2(cred, *, receipt: dict | None = None,
                         pinned_public_key: str | None = None) -> bool:
    """Offline public-key verification. No secret needed. When
    `pinned_public_key` is given, the credential's key must match it
    exactly — that is what binds a credential to this issuer."""
    if not isinstance(cred, dict) or set(cred) != _FIELDS2:
        return False
    if cred["kind"] != KIND or cred["v"] != VERSION2 or cred["alg"] != ALG:
        return False
    if cred["verdict"] not in VERDICTS:
        return False
    if not isinstance(cred["receipt_hash"], str) \
            or not _HEX64.fullmatch(cred["receipt_hash"]):
        return False
    if not isinstance(cred["public_key"], str) \
            or not _HEX64.fullmatch(cred["public_key"]):
        return False
    if pinned_public_key is not None and not hmac.compare_digest(
            cred["public_key"], pinned_public_key.lower()):
        return False
    if not isinstance(cred["signature"], str) \
            or not _HEX128.fullmatch(cred["signature"]):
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
    payload = {k: cred[k] for k in _FIELDS2 - {"signature"}}
    return _ed.verify(bytes.fromhex(cred["public_key"]),
                      canonical_json(payload),
                      bytes.fromhex(cred["signature"]))
