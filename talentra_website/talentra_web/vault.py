"""Encryption of candidate contact details: AES-256 in GCM mode, which also notices any change of the stored value.

The key is in the file .contact_key beside server.py, never in the database and never in Git. Without it nobody can read the
values, not even with a copy of the whole database. If the file is lost the values are lost too, so keep a copy of it in a safe place.
Stored form: b"v1:" + 12 random bytes + ciphertext + 16 bytes of proof. "v1" is the key's version, so that a new key can be added later.
"""
from __future__ import annotations

import os
import secrets
from pathlib import Path

try:
    from cryptography.exceptions import InvalidTag
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
except ImportError:                                 # the site works without the package, but shows no encrypted contacts
    AESGCM = None

    class InvalidTag(Exception):
        pass

KEY_FILE = Path(__file__).resolve().parent.parent / ".contact_key"
MARK = b"v1:"


def ready():
    return AESGCM is not None and KEY_FILE.exists()


def make_key():
    """Make the key once. An existing key is never replaced."""
    if AESGCM is None:
        raise RuntimeError("The package cryptography is missing.")
    if not KEY_FILE.exists():
        fd = os.open(KEY_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
        return True
    return False


def _key():
    return AESGCM(bytes.fromhex(KEY_FILE.read_text().strip()))


def _bound(candidate, kind):
    """The value is tied to its candidate and kind, so a row copied to another person cannot be opened."""
    return f"candidate_contact:{candidate}:{kind}".encode()


def lock(value, candidate, kind):
    nonce = os.urandom(12)
    return MARK + nonce + _key().encrypt(nonce, value.encode("utf-8"), _bound(candidate, kind))


def unlock(stored, candidate, kind):
    """The readable value, or None if it is not encrypted, was changed, or belongs to another candidate or key."""
    stored = bytes(stored or b"")
    if not ready() or not stored.startswith(MARK):
        return None
    try:
        return _key().decrypt(stored[3:15], stored[15:], _bound(candidate, kind)).decode("utf-8")
    except (InvalidTag, ValueError):
        return None


def save(tx, candidate, kind, value, primary=False):
    """Store one contact. Does nothing before UPGRADE_DATABASE.bat has made the key and given the right to write."""
    if not value or not ready():
        return
    from .db import Error
    try:
        tx.insert("candidate_contact", candidate_profile_id=candidate, contact_type=kind, contact_value_encrypted=lock(value, candidate, kind), is_primary=primary)
    except Error as err:
        if err.errno != 1142:
            raise


def contact(db, candidate, kind):
    """The newest contact of this kind in readable form. HEX, because the pages' database layer returns bytes as text."""
    if not ready():
        return None
    v = db.value("SELECT HEX(contact_value_encrypted) v FROM candidate_contact WHERE candidate_profile_id=%s AND contact_type=%s ORDER BY is_primary DESC, id DESC LIMIT 1", (candidate, kind))
    return unlock(bytes.fromhex(v), candidate, kind) if v else None
