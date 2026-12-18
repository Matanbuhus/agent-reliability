import copy
import json
import unittest
from pathlib import Path

from agent_reliability.finance_policy import validate_policy

EXAMPLE = Path(__file__).resolve().parents[1] / "docs" / "financial_policy.example.json"


class FinancePolicyTests(unittest.TestCase):
    def setUp(self):
        self.policy = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def test_example_is_valid(self):
        res = validate_policy(self.policy)
        self.assertTrue(res["ok"], res["errors"])
        self.assertEqual(res["errors"], [])
        self.assertTrue(res["warnings"])  # allowlists must be configured before trading

    def test_legal_and_split_invariants(self):
        p = copy.deepcopy(self.policy)
        p["partners"]["agent"]["legal_person"] = True
        p["partners"]["human"]["profit_share"] = 0.6
        p["capital"]["principal_protected"] = False
        p["waterfall"]["split_after_reserve"]["agent"] = 0.6
        res = validate_policy(p)
        self.assertFalse(res["ok"])
        joined = " ".join(res["errors"])
        self.assertIn("legal_person", joined)
        self.assertIn("profit_share", joined)
        self.assertIn("principal_protected", joined)
        self.assertIn("split_after_reserve", joined)

    def test_withdrawal_and_secret_guards(self):
        p = copy.deepcopy(self.policy)
        p["limits"]["max_withdrawal_without_approval_usd"] = 5
        p["wallet"]["seed_phrase_in_chat"] = True
        p["approvals"]["withdrawals"] = "agent"
        p["wallet"]["seed_phrase"] = "should-not-be-here"
        res = validate_policy(p)
        self.assertFalse(res["ok"])
        joined = " ".join(res["errors"])
        self.assertIn("max_withdrawal_without_approval_usd", joined)
        self.assertIn("seed_phrase_in_chat", joined)
        self.assertIn("approvals.withdrawals", joined)
        self.assertIn("secret-like field", joined)

    def test_cli_check_strict(self):
        from agent_reliability.cli import main
        self.assertEqual(main(["finance-policy", "check", "--file", str(EXAMPLE)]), 0)
        self.assertEqual(
            main(["finance-policy", "check", "--file", str(EXAMPLE), "--strict"]), 1
        )


if __name__ == "__main__":
    unittest.main()
