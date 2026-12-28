import unittest
from numeric_field import decide, valid

class TestNumeric(unittest.TestCase):
    def test_agreement_and_review(self):
        self.assertTrue(decide("0012","0012",length=4)["review"])
        self.assertEqual(decide("0012","0012",length=4)["reason"], "agreement_unverified")
        self.assertTrue(decide("OO12","0012",length=4)["review"])
        self.assertIsNone(decide("OO12","12",length=4)["text"])
        self.assertTrue(decide("1234","1235")["review"])
    def test_formats(self):
        self.assertTrue(valid("$5,705.34","amount"))
        self.assertTrue(valid("($5,705.34)","amount"))
        self.assertFalse(valid("5,705-34","amount"))
        self.assertFalse(valid("2025-02-29","date"))
        self.assertTrue(valid("2024-02-29","date"))

if __name__ == "__main__":
    unittest.main()
