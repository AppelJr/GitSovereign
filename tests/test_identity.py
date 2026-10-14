import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from identity import normalize_device_id, normalize_login_id


class IdentityTests(unittest.TestCase):
    def test_ios_serial_style_accepted(self):
        # The exact device id that failed enrollment
        self.assertEqual(normalize_device_id("HJ20361FMV"), "HJ20361FMV")

    def test_lowercase_normalized(self):
        self.assertEqual(normalize_device_id("hj20361fmv"), "HJ20361FMV")

    def test_hex_still_accepted(self):
        self.assertEqual(normalize_device_id("a1b2c3d4e5f6"), "A1B2C3D4E5F6")

    def test_too_short_rejected(self):
        with self.assertRaises(ValueError):
            normalize_device_id("SHORT")

    def test_too_long_rejected(self):
        with self.assertRaises(ValueError):
            normalize_device_id("A" * 33)

    def test_invalid_chars_rejected(self):
        with self.assertRaises(ValueError):
            normalize_device_id("HJ-20361")

    def test_login_id(self):
        self.assertEqual(normalize_login_id("Appel420"), "Appel420")
        with self.assertRaises(ValueError):
            normalize_login_id("   ")


if __name__ == "__main__":
    unittest.main()
