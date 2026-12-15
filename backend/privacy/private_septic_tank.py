"""Owner-bound private retention for generation waste.

Stores discarded content in one local owner/provider boundary and exposes
aggregate numeric counters separately. This is filesystem/process-bound
containment, not hardware-backed isolation or tamper-proof storage.
"""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import sqlite3
import stat
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

_SCHEMA_VERSION = b"1"
_CATEGORIES = frozenset({
    "discarded_generation", "hallucination", "confabulation", "fallback_output",
})
_SCRYPT_N, _SCRYPT_R, _SCRYPT_P = 2**14, 8, 1
_MAX_CONTENT_BYTES = 1_048_576
_MAX_SQLITE_INTEGER = (1 << 63) - 1


class TankError(Exception):
    """Base class for private tank errors."""


class BoundaryViolation(TankError):
    """Raised when the configured owner/provider boundary does not match."""


class InvalidWasteRecord(TankError):
    """Raised when waste input or its numeric accounting is invalid."""


@dataclass(frozen=True)
class NumericMetrics:
    record_count: int
    discarded_tokens: int
    generated_tokens: int
    density_ppm: Optional[int]
    sequence: int

    def to_numeric_dict(self) -> dict[str, int]:
        result = {
            "record_count": self.record_count,
            "discarded_tokens": self.discarded_tokens,
            "generated_tokens": self.generated_tokens,
            "sequence": self.sequence,
        }
        if self.density_ppm is not None:
            result["density_ppm"] = self.density_ppm
        return result


@dataclass(frozen=True)
class PrivateWasteRecord:
    record_id: int
    created_ns: int
    category: str
    content: str
    discarded_tokens: int
    generated_tokens: int


class PrivateSepticTank:
    """Append-only API for one owner/provider lane.

    The caller must provision a private directory (0700) and a high-entropy
    boundary secret. The secret is never persisted. The database contains a
    scrypt verifier and AES-GCM ciphertext, not plaintext generation content.
    """

    def __init__(self, database_path: str | os.PathLike[str], *,
                 boundary_id: str, boundary_secret: str) -> None:
        if not isinstance(boundary_id, str) or not boundary_id.strip():
            raise BoundaryViolation("a non-empty boundary identifier is required")
        if not isinstance(boundary_secret, str) or len(boundary_secret) < 32:
            raise BoundaryViolation("boundary_secret must contain at least 32 characters")

        raw_path = Path(database_path).expanduser()
        if raw_path.is_symlink():
            raise BoundaryViolation("database path must not be a symbolic link")
        raw_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        parent = raw_path.parent
        if parent.is_symlink():
            raise BoundaryViolation("tank directory must not be a symbolic link")
        parent_stat = parent.stat()
        if stat.S_IMODE(parent_stat.st_mode) & 0o077:
            raise BoundaryViolation("tank directory permissions must be owner-only")
        if hasattr(os, "getuid") and parent_stat.st_uid != os.getuid():
            raise BoundaryViolation("tank directory must be owned by the current OS user")

        self._path = raw_path.absolute()
        self._boundary_id = boundary_id
        self._lock = threading.RLock()
        self._key: bytes | None = None

        try:
            fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            self._check_database_file()
        else:
            os.close(fd)
        self._initialize(boundary_secret)

    @staticmethod
    def _derive(secret: str, salt: bytes) -> bytes:
        return hashlib.scrypt(
            secret.encode("utf-8"), salt=salt, n=_SCRYPT_N,
            r=_SCRYPT_R, p=_SCRYPT_P, dklen=32,
        )

    @staticmethod
    def _encryption_key(master: bytes) -> bytes:
        return hmac.new(master, b"PrivateSepticTank/AES-256-GCM/v1", hashlib.sha256).digest()

    @staticmethod
    def _verifier(master: bytes) -> bytes:
        return hmac.new(master, b"PrivateSepticTank/credential-verifier/v1", hashlib.sha256).digest()

    def _check_database_file(self) -> None:
        if self._path.is_symlink():
            raise BoundaryViolation("database path must not be a symbolic link")
        info = self._path.stat()
        if not stat.S_ISREG(info.st_mode):
            raise BoundaryViolation("database path must be a regular file")
        if stat.S_IMODE(info.st_mode) & 0o077:
            raise BoundaryViolation("existing database permissions must be owner-only")
        if hasattr(os, "getuid") and info.st_uid != os.getuid():
            raise BoundaryViolation("database must be owned by the current OS user")

    def _connect(self) -> sqlite3.Connection:
        self._check_database_file()
        conn = sqlite3.connect(self._path, timeout=5.0)
        conn.execute("PRAGMA journal_mode=DELETE")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA foreign_keys=ON")
        os.chmod(self._path, 0o600)
        return conn

    @contextmanager
    def _connection(self):
        conn = self._connect()
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _initialize(self, boundary_secret: str) -> None:
        with self._lock, self._connection() as conn:
            existing_tables = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
            existing_names = {row[0] for row in existing_tables}
            if existing_names and "tank_meta" not in existing_names:
                raise BoundaryViolation("database contains an unrecognized schema")
            if "tank_meta" in existing_names:
                meta = dict(conn.execute("SELECT key,value FROM tank_meta").fetchall())
                required = {"tank_meta", "waste_records", "tank_sequence"}
                if not required.issubset(existing_names) or not meta:
                    raise BoundaryViolation("database schema is incomplete")
            else:
                meta = {}

            conn.execute(
                "CREATE TABLE IF NOT EXISTS tank_meta "
                "(key TEXT PRIMARY KEY, value BLOB NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS waste_records ("
                "id INTEGER PRIMARY KEY AUTOINCREMENT, created_ns INTEGER NOT NULL, "
                "category TEXT NOT NULL, content BLOB NOT NULL, "
                "discarded_tokens INTEGER NOT NULL, generated_tokens INTEGER NOT NULL)"
            )
            conn.execute(
                "CREATE TABLE IF NOT EXISTS tank_sequence ("
                "singleton INTEGER PRIMARY KEY CHECK(singleton=1), sequence INTEGER NOT NULL)"
            )
            if not meta:
                salt = secrets.token_bytes(16)
                master = self._derive(boundary_secret, salt)
                conn.executemany("INSERT INTO tank_meta(key,value) VALUES(?,?)", [
                    ("schema_version", _SCHEMA_VERSION),
                    ("boundary_id", self._boundary_id.encode("utf-8")),
                    ("salt", salt),
                    ("secret_verifier", self._verifier(master)),
                ])
                conn.execute("INSERT INTO tank_sequence(singleton,sequence) VALUES(1,0)")
                self._key = self._encryption_key(master)
            else:
                if meta.get("schema_version") != _SCHEMA_VERSION:
                    raise BoundaryViolation("unsupported tank schema version")
                if not hmac.compare_digest(meta.get("boundary_id", b""), self._boundary_id.encode("utf-8")):
                    raise BoundaryViolation("database belongs to a different owner/provider boundary")
                salt = meta.get("salt", b"")
                if len(salt) != 16:
                    raise BoundaryViolation("database salt is invalid")
                master = self._derive(boundary_secret, salt)
                if not hmac.compare_digest(meta.get("secret_verifier", b""), self._verifier(master)):
                    raise BoundaryViolation("boundary credential verification failed")
                self._key = self._encryption_key(master)
            sequence_row = conn.execute(
                "SELECT sequence FROM tank_sequence WHERE singleton=1"
            ).fetchone()
            if sequence_row is None or int(sequence_row[0]) < 0:
                raise BoundaryViolation("tank sequence metadata is missing or invalid")

    def ingest(self, *, content: str, category: str,
               discarded_tokens: int, generated_tokens: int) -> int:
        if not isinstance(content, str) or not content:
            raise InvalidWasteRecord("content must be a non-empty string")
        if len(content.encode("utf-8")) > _MAX_CONTENT_BYTES:
            raise InvalidWasteRecord("content exceeds the one-megabyte retention limit")
        if not isinstance(category, str) or category not in _CATEGORIES:
            raise InvalidWasteRecord("unsupported private waste category")
        for name, value in (("discarded_tokens", discarded_tokens),
                            ("generated_tokens", generated_tokens)):
            if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= _MAX_SQLITE_INTEGER:
                raise InvalidWasteRecord(f"{name} must be a non-negative SQLite-safe integer")
        if discarded_tokens > generated_tokens:
            raise InvalidWasteRecord("discarded_tokens cannot exceed generated_tokens")

        created_ns = time.time_ns()
        aad = f"{self._boundary_id}:{created_ns}:{category}".encode("utf-8")
        nonce = secrets.token_bytes(12)
        payload = nonce + AESGCM(self._require_key()).encrypt(
            nonce, content.encode("utf-8"), aad
        )
        with self._lock, self._connection() as conn:
            totals = conn.execute(
                "SELECT COALESCE(SUM(discarded_tokens),0), "
                "COALESCE(SUM(generated_tokens),0) FROM waste_records"
            ).fetchone()
            if any(int(total) + incoming > _MAX_SQLITE_INTEGER
                   for total, incoming in zip(totals, (discarded_tokens, generated_tokens))):
                raise InvalidWasteRecord("aggregate token counter would exceed SQLite integer range")
            cur = conn.execute(
                "INSERT INTO waste_records(created_ns,category,content,discarded_tokens,generated_tokens) "
                "VALUES(?,?,?,?,?)",
                (created_ns, category, payload, discarded_tokens, generated_tokens),
            )
            conn.execute("UPDATE tank_sequence SET sequence=sequence+1 WHERE singleton=1")
            return int(cur.lastrowid)

    def read_private_record(self, record_id: int, *, boundary_secret: str) -> PrivateWasteRecord:
        if isinstance(record_id, bool) or not isinstance(record_id, int) or record_id <= 0:
            raise InvalidWasteRecord("record_id must be a positive integer")
        self._verify_secret(boundary_secret)
        with self._lock, self._connection() as conn:
            row = conn.execute(
                "SELECT id,created_ns,category,content,discarded_tokens,generated_tokens "
                "FROM waste_records WHERE id=?", (record_id,),
            ).fetchone()
        if row is None:
            raise KeyError(record_id)
        aad = f"{self._boundary_id}:{row[1]}:{row[2]}".encode("utf-8")
        encrypted = bytes(row[3])
        try:
            plaintext = AESGCM(self._require_key()).decrypt(encrypted[:12], encrypted[12:], aad)
            content = plaintext.decode("utf-8")
        except Exception as exc:
            raise BoundaryViolation("private content authentication failed") from exc
        return PrivateWasteRecord(row[0], row[1], row[2], content, row[4], row[5])

    def _require_key(self) -> bytes:
        if self._key is None:
            raise BoundaryViolation("private encryption key is unavailable")
        return self._key

    def _verify_secret(self, boundary_secret: str) -> None:
        if not isinstance(boundary_secret, str) or len(boundary_secret) < 32:
            raise BoundaryViolation("boundary credential is required")
        with self._lock, self._connection() as conn:
            meta = dict(conn.execute("SELECT key,value FROM tank_meta").fetchall())
        master = self._derive(boundary_secret, meta["salt"])
        if not hmac.compare_digest(meta["secret_verifier"], self._verifier(master)):
            raise BoundaryViolation("boundary credential verification failed")

    def numeric_metrics(self) -> NumericMetrics:
        with self._lock, self._connection() as conn:
            row = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(discarded_tokens),0), "
                "COALESCE(SUM(generated_tokens),0) FROM waste_records"
            ).fetchone()
            sequence_row = conn.execute(
                "SELECT sequence FROM tank_sequence WHERE singleton=1"
            ).fetchone()
        if sequence_row is None:
            raise BoundaryViolation("tank sequence metadata is missing")
        records, discarded, generated = map(int, row)
        sequence = int(sequence_row[0])
        if sequence != records:
            raise BoundaryViolation("tank sequence does not match stored record count")
        density = discarded * 1_000_000 // generated if generated else None
        return NumericMetrics(records, discarded, generated, density, sequence)

    @property
    def storage_path(self) -> str:
        """Local administrative path; excluded from public numeric metrics."""
        return str(self._path)
