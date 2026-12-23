import unittest
import json
from copy import deepcopy
from decimal import Decimal
from pathlib import Path

from diluted_share_reconciler import analyze


class TestReport(unittest.TestCase):
    def fixture(self):
        return json.loads(Path(__file__).with_name("example.json").read_text())

    def test_weighting(self):
        r=analyze(self.fixture()); self.assertEqual(r["weighted_basic_shares"],Decimal(150));self.assertTrue(r["reconciled"])
    def test_sequential_dilution(self):
        r=analyze(self.fixture());self.assertEqual([x["included"] for x in r["instruments"]],[True,False])
    def test_loss_excludes_dilution(self):
        d=self.fixture();d["earnings"]=-300
        self.assertEqual(analyze(d)["calculated_diluted_shares"],Decimal(150))
    def test_gap_rejected(self):
        d=self.fixture();d["share_intervals"][1]["start"]="2026-01-07"
        with self.assertRaises(ValueError):analyze(d)
    def test_overlap(self):
        d=self.fixture();d["share_intervals"][1]["start"]="2026-01-05"
        with self.assertRaises(ValueError):analyze(d)
    def test_reported_mismatch(self):
        d=self.fixture();d["reported_diluted_shares"]=181
        self.assertFalse(analyze(d)["reconciled"])
    def test_negative_adjustment(self):
        d=self.fixture();d["instruments"][0]["incremental_earnings"]=-1
        with self.assertRaises(ValueError):analyze(d)

if __name__ == "__main__":
    unittest.main()
