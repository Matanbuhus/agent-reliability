import copy
import json
import unittest
from pathlib import Path

from agent_reliability.financial_ledger import load_events, simulate, validate_event

ROOT = Path(__file__).resolve().parents[1]
POLICY = json.loads((ROOT / "docs" / "financial_policy.example.json").read_text(encoding="utf-8"))
EVENTS = ROOT / "docs" / "financial_ledger.example.jsonl"


class FinancialLedgerTests(unittest.TestCase):
    def test_example_waterfall_50_50_after_reserve(self):
        events = load_events(EVENTS)
        summary = simulate(POLICY, events)
        self.assertEqual(summary["principal"], 100.0)
        self.assertEqual(summary["trading_net"], 29.0)
        self.assertEqual(summary["agent_expenses_total"], 20.0)
        self.assertEqual(summary["agent_expenses_paid_from_profit"], 20.0)
        self.assertEqual(summary["expense_payable"], 0.0)
        self.assertEqual(summary["net_profit"], 9.0)
        self.assertEqual(summary["reserve"], 1.8)
        self.assertEqual(summary["distributable"], 7.2)
        self.assertEqual(summary["human_share"], 3.6)
        self.assertEqual(summary["agent_share"], 3.6)
        self.assertEqual(summary["agent_fund"], 3.6)
        self.assertFalse(summary["agent_share_withdrawable"])
        self.assertEqual(summary["wallet_balance_estimate"], 109.0)
        self.assertEqual(summary["by_category"], {"llm_api": 20.0})

    def test_loss_no_distribution_and_expense_payable(self):
        events = [
            {"type": "deposit", "amount": 100},
            {"type": "trade", "pnl": -10, "fee": 1},
            {"type": "expense", "amount": 5, "category": "llm_api"},
        ]
        summary = simulate(POLICY, events)
        self.assertEqual(summary["trading_net"], -11.0)
        self.assertEqual(summary["expense_payable"], 5.0)
        self.assertEqual(summary["net_profit"], -16.0)
        self.assertEqual(summary["loss_carryforward"], 16.0)
        self.assertEqual(summary["reserve"], 0.0)
        self.assertEqual(summary["distributable"], 0.0)
        self.assertEqual(summary["human_share"], 0.0)
        self.assertEqual(summary["agent_share"], 0.0)
        self.assertEqual(summary["wallet_balance_estimate"], 89.0)
        joined = " ".join(summary["warnings"])
        self.assertIn("negative net profit", joined)
        self.assertIn("expense payable", joined)

    def test_expense_partially_paid_from_profit(self):
        events = [
            {"type": "deposit", "amount": 100},
            {"type": "trade", "pnl": 5, "fee": 0},
            {"type": "expense", "amount": 10, "category": "data"},
        ]
        summary = simulate(POLICY, events)
        self.assertEqual(summary["agent_expenses_paid_from_profit"], 5.0)
        self.assertEqual(summary["expense_payable"], 5.0)
        self.assertEqual(summary["net_profit"], -5.0)
        self.assertEqual(summary["wallet_balance_estimate"], 100.0)

    def test_builder_fee_treatment(self):
        events = [{"type": "deposit", "amount": 100},
                  {"type": "trade", "pnl": 10, "fee": 1, "builder_fee": 2}]
        p1 = copy.deepcopy(POLICY)
        p1["fees"]["builder_fee_treatment"] = "not_deducted_from_spot_usdc"
        s1 = simulate(p1, events)
        self.assertEqual(s1["trading_net"], 9.0)
        self.assertFalse(s1["builder_fee_deducted"])
        p2 = copy.deepcopy(POLICY)
        p2["fees"]["builder_fee_treatment"] = "deducted_from_profit"
        s2 = simulate(p2, events)
        self.assertEqual(s2["trading_net"], 7.0)
        self.assertTrue(s2["builder_fee_deducted"])

    def test_invalid_events_and_policy(self):
        with self.assertRaises(ValueError):
            validate_event({"type": "withdraw", "amount": 10})
        with self.assertRaises(ValueError):
            validate_event({"type": "trade", "pnl": 1, "fee": -1})
        bad_policy = copy.deepcopy(POLICY)
        bad_policy["partners"]["agent"]["legal_person"] = True
        with self.assertRaises(ValueError):
            simulate(bad_policy, [])

    def test_cli_dry_run(self):
        from agent_reliability.cli import main
        rc = main([
            "finance-ledger", "dry-run",
            "--policy", str(ROOT / "docs" / "financial_policy.example.json"),
            "--events", str(EVENTS),
        ])
        self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
