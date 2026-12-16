import random
import string
import sys
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from agent_reliability import redact_secrets
from agent_reliability.journal import quote_in_source


class FuzzTests(unittest.TestCase):
    def test_redaction_never_crashes_and_is_idempotent(self):
        rng = random.Random(12345)
        alphabet = string.printable + "абвгдеёжзийклмнопрстуфхцчшщъыьэюяАБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
        for _ in range(1000):
            s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 200)))
            out = redact_secrets(s)
            self.assertIsInstance(out, str)
            self.assertEqual(redact_secrets(out), out)

    def test_quote_check_never_crashes(self):
        rng = random.Random(54321)
        alphabet = string.printable + "абвгдеёжзийклмнопрстуфхцчшщъыьэюя"
        for _ in range(1000):
            a = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 100)))
            b = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 100)))
            self.assertIsInstance(quote_in_source(a, b), bool)


if __name__ == "__main__":
    unittest.main()
