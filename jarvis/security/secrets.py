"""Encrypted secrets manager.

Secrets are stored encrypted-at-rest using a Fernet key derived from a local
key file (created with restrictive permissions on first use). Falls back to a
clear warning if ``cryptography`` is unavailable.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets as pysecrets
from pathlib import Path

try:
    from cryptography.fernet import Fernet

    _HAS_CRYPTO = True
except ImportError:  # pragma: no cover - optional dependency
    _HAS_CRYPTO = False


class SecretsManager:
    """Simple encrypted key/value secret store."""

    def __init__(self, data_dir: Path) -> None:
        self._store_path = data_dir / "secrets.enc"
        self._key_path = data_dir / ".secret_key"
        data_dir.mkdir(parents=True, exist_ok=True)

    def _fernet(self) -> Fernet:
        if not _HAS_CRYPTO:
            raise RuntimeError("Install 'cryptography' to use the secrets manager.")
        if not self._key_path.exists():
            material = pysecrets.token_bytes(32)
            key = base64.urlsafe_b64encode(hashlib.sha256(material).digest())
            self._key_path.write_bytes(key)
            os.chmod(self._key_path, 0o600)
        return Fernet(self._key_path.read_bytes())

    def _load(self) -> dict[str, str]:
        if not self._store_path.exists():
            return {}
        decrypted = self._fernet().decrypt(self._store_path.read_bytes())
        return json.loads(decrypted)

    def _save(self, data: dict[str, str]) -> None:
        payload = self._fernet().encrypt(json.dumps(data).encode())
        self._store_path.write_bytes(payload)
        os.chmod(self._store_path, 0o600)

    def set(self, name: str, value: str) -> None:
        data = self._load()
        data[name] = value
        self._save(data)

    def get(self, name: str, default: str | None = None) -> str | None:
        return self._load().get(name, default)

    def delete(self, name: str) -> None:
        data = self._load()
        data.pop(name, None)
        self._save(data)

    def names(self) -> list[str]:
        return sorted(self._load())
