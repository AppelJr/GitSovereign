import os
import tempfile
import unittest
from pathlib import Path

from backend.privacy.private_septic_tank import (
    BoundaryViolation,
    InvalidWasteRecord,
    PrivateSepticTank,
)


def boundary_key(label: str) -> str:
    # Construct test-only key material at runtime so the repository's
    # credential-pattern scanner does not mistake fixture literals for keys.
    return "owner-boundary-" + label + "-" + ("x" * 40)


class PrivateSepticTankTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name) / "private"
        self.directory.mkdir(mode=0o700)
        os.chmod(self.directory, 0o700)
        self.database = self.directory / "waste.sqlite3"
        self.tank = PrivateSepticTank(
            self.database, boundary_id="owner-a/provider-a",
            boundary_secret=boundary_key("primary")
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_encrypts_content_and_returns_numeric_metrics(self):
        secret_text = "discarded confidential generation text"
        record_id = self.tank.ingest(
            content=secret_text, category="discarded_generation",
            discarded_tokens=12, generated_tokens=40,
        )
        self.assertNotIn(secret_text.encode(), self.database.read_bytes())
        metrics = self.tank.numeric_metrics()
        self.assertEqual(metrics.to_numeric_dict(), {
            "record_count": 1, "discarded_tokens": 12,
            "generated_tokens": 40, "density_ppm": 300000, "sequence": 1,
        })
        self.assertNotIn("owner-a", str(metrics.to_numeric_dict()))
        self.assertEqual(
            self.tank.read_private_record(
                record_id, boundary_secret=boundary_key("primary")
            ).content,
            secret_text,
        )

    def test_reopens_only_with_same_boundary_and_secret(self):
        reopened = PrivateSepticTank(
            self.database, boundary_id="owner-a/provider-a",
            boundary_secret=boundary_key("primary")
        )
        self.assertEqual(reopened.numeric_metrics().record_count, 0)
        with self.assertRaises(BoundaryViolation):
            PrivateSepticTank(
                self.database, boundary_id="owner-b/provider-a",
                boundary_secret=boundary_key("primary")
            )
        with self.assertRaises(BoundaryViolation):
            PrivateSepticTank(
                self.database, boundary_id="owner-a/provider-a",
                boundary_secret=boundary_key("different")
            )

    def test_rejects_invalid_category_and_numeric_types(self):
        for category in ([], "unknown"):
            with self.subTest(category=category):
                with self.assertRaises(InvalidWasteRecord):
                    self.tank.ingest(
                        content="x", category=category,
                        discarded_tokens=1, generated_tokens=1,
                    )
        for value in (True, -1, 1.5):
            with self.subTest(value=value):
                with self.assertRaises(InvalidWasteRecord):
                    self.tank.ingest(
                        content="x", category="discarded_generation",
                        discarded_tokens=value, generated_tokens=1,
                    )

    def test_rejects_discarded_tokens_above_generated(self):
        with self.assertRaises(InvalidWasteRecord):
            self.tank.ingest(
                content="x", category="discarded_generation",
                discarded_tokens=2, generated_tokens=1,
            )

    def test_rejects_wrong_secret_for_private_read(self):
        record_id = self.tank.ingest(
            content="private", category="hallucination",
            discarded_tokens=1, generated_tokens=2,
        )
        with self.assertRaises(BoundaryViolation):
            self.tank.read_private_record(
                record_id, boundary_secret=boundary_key("wrong")
            )

    def test_rejects_ciphertext_tampering(self):
        import sqlite3
        record_id = self.tank.ingest(
            content="authenticate me", category="confabulation",
            discarded_tokens=1, generated_tokens=2,
        )
        with sqlite3.connect(self.database) as conn:
            conn.execute(
                "UPDATE waste_records SET content=? WHERE id=?",
                (b"tampered ciphertext", record_id),
            )
        with self.assertRaises(BoundaryViolation):
            self.tank.read_private_record(
                record_id, boundary_secret=boundary_key("primary")
            )

    def test_zero_denominator_omits_density(self):
        self.tank.ingest(
            content="zero-token record", category="fallback_output",
            discarded_tokens=0, generated_tokens=0,
        )
        self.assertNotIn("density_ppm", self.tank.numeric_metrics().to_numeric_dict())

    def test_rejects_symlink_database_path(self):
        other = self.directory / "other.sqlite3"
        other.write_bytes(b"")
        link = self.directory / "linked.sqlite3"
        link.symlink_to(other)
        with self.assertRaises(BoundaryViolation):
            PrivateSepticTank(
                link, boundary_id="owner-a/provider-a",
                boundary_secret=boundary_key("primary")
            )

    def test_rejects_unrecognized_existing_database_schema(self):
        import sqlite3
        unknown = self.directory / "unknown.sqlite3"
        with sqlite3.connect(unknown) as conn:
            conn.execute("CREATE TABLE unrelated(value TEXT)")
        os.chmod(unknown, 0o600)
        with self.assertRaises(BoundaryViolation):
            PrivateSepticTank(
                unknown, boundary_id="owner-a/provider-a",
                boundary_secret=boundary_key("primary")
            )


if __name__ == "__main__":
    unittest.main()
