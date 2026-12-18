import json
import tempfile
import unittest
from pathlib import Path

from agent_reliability.hyperliquid_import import (
    import_hyperliquid,
    to_ledger_events,
    validate_address,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "docs" / "financial_policy.example.json").read_text(encoding="utf-8"))
ADDR = "0xec4931e905574c806abaf923c603e25bd2930b60"


class HyperliquidImportTests(unittest.TestCase):
    def sample(self):
        return {
            "fills": [{
                "closedPnl": "2.8556", "fee": "0.140924", "coin": "LINK",
                "dir": "Close Short", "px": "6.9992", "sz": "24.2",
                "builderFee": "0.067752", "hash": "0xabc", "time": 1797333199855,
            }],
            "funding": [{"time": 1797336000026, "delta": {
                "type": "funding", "usdc": "0.244193", "coin": "LINK",
                "fundingRate": "0.0000125", "szi": "-24.2"}}],
            "ledger_updates": [{"time": 1795433197630, "hash": "0xdef", "delta": {
                "type": "send", "amount": "45.178634", "token": "USDC", "fee": "0"}}],
            "spot_state": {"balances": [{"coin": "USDC", "total": "48.137503"}]},
            "perps_state": {"marginSummary": {"accountValue": "0.0"}, "assetPositions": []},
            "open_orders": [],
        }

    def test_address_validation(self):
        self.assertEqual(validate_address(ADDR), ADDR)
        with self.assertRaises(ValueError):
            validate_address("0x123")

    def test_events_and_reconciliation(self):
        raw = self.sample()
        events = to_ledger_events(raw)
        self.assertEqual([e["type"] for e in events], ["deposit", "trade", "funding"])
        self.assertEqual(events[1]["builder_fee"], "0.067752")
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "hl"
            summary = import_hyperliquid(ADDR, out, POLICY, fetcher=lambda a: raw)
            self.assertTrue((out / "raw.json").exists())
            self.assertTrue((out / "events.jsonl").exists())
            self.assertTrue((out / "summary.json").exists())
            self.assertEqual(summary["principal"], 45.178634)
            self.assertEqual(summary["trading_net"], 2.958869)
            self.assertEqual(summary["funding_net"], 0.244193)
            self.assertEqual(summary["wallet_balance_estimate"], 48.137503)
            self.assertTrue(summary["reconciliation"]["ok"])
            self.assertEqual(summary["reconciliation"]["difference"], 0.0)
            self.assertEqual(summary["hyperliquid"]["fills"], 1)
            self.assertEqual(summary["builder_fee_total"], 0.067752)
            self.assertFalse(summary["builder_fee_deducted"])
            unknown = dict(POLICY)
            unknown = json.loads(json.dumps(POLICY))
            unknown.pop("fees", None)
            summary2 = import_hyperliquid(ADDR, Path(tmp) / "hl2", unknown, fetcher=lambda a: raw)
            self.assertIn("builderFee", " ".join(summary2["warnings"]))

    def test_bad_fetcher_does_not_modify(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                import_hyperliquid("0xbad", Path(tmp) / "x", POLICY, fetcher=lambda a: self.sample())


if __name__ == "__main__":
    unittest.main()
