import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from load_constraints import (  # noqa: E402
    HARD_CONSTRAINTS, assert_constraint, constitution_digest, constraints_block,
    load_summary, requires_approval, verify_constraints_block, ConstraintViolation,
)


class ConstitutionTests(unittest.TestCase):
    def test_digest_is_stable(self):
        self.assertEqual(constitution_digest(), constitution_digest())

    def test_assert_constraint_fails_closed(self):
        assert_constraint(True, "ok")
        with self.assertRaises(ConstraintViolation):
            assert_constraint(False, "blocked")

    def test_approval_gates_and_negation(self):
        for phrase in ("发布到公众号", "send email", "充值", "trade token", "生产部署", "删除数据", "grant access"):
            needed, gates = requires_approval(phrase)
            self.assertTrue(needed, phrase)
            self.assertTrue(gates)
        for phrase in ("仅起草公众号文章", "只做研究，不交易", "只做本地测试，不部署", "写一份猫咪报告"):
            needed, gates = requires_approval(phrase)
            self.assertFalse(needed, phrase)
            self.assertEqual(gates, [])

    def test_receipt_block_round_trip_and_tampering(self):
        block = constraints_block()
        self.assertEqual(block["hard_constraints"], list(HARD_CONSTRAINTS))
        self.assertEqual(verify_constraints_block(block), [])
        block["no_auto_merge"] = False
        self.assertTrue(verify_constraints_block(block))

    def test_summary_contains_digest_and_gates(self):
        summary = load_summary()
        self.assertIn(constitution_digest(), summary)
        self.assertIn("Human approval gates", summary)


if __name__ == "__main__":
    unittest.main()
