import unittest
from decimal import Decimal

from nexus_stellar.reconcile import IndexEntry, OnChainPayment, reconcile

MERCHANT = "G" + "M" * 55
PAYER_A = "G" + "A" * 55
PAYER_B = "G" + "B" * 55


def pay(pid, payer, amount, memo=None):
    return OnChainPayment(payment_id=pid, tx_hash=f"tx{pid}", payer=payer,
                          payee=MERCHANT, amount=Decimal(amount), memo=memo)


class TestReconcile(unittest.TestCase):
    def setUp(self):
        self.payments = [
            pay("1", PAYER_A, "25", "INV-001"),
            pay("2", PAYER_B, "40.5", "INV-002"),
            pay("3", PAYER_A, "12.75", "INV-003"),
            pay("4", PAYER_B, "90", "INV-004"),
        ]
        self.index = [
            IndexEntry("INV-001", Decimal("25")),
            IndexEntry("INV-002", Decimal("40.5")),
            IndexEntry("INV-004", Decimal("99")),
            IndexEntry("INV-005", Decimal("60")),
        ]
        self.report = reconcile(MERCHANT, self.index, self.payments)

    def test_matched(self):
        self.assertEqual([m["invoiceId"] for m in self.report.matched],
                         ["INV-001", "INV-002"])

    def test_not_indexed(self):
        self.assertEqual([n["memo"] for n in self.report.not_indexed], ["INV-003"])
        self.assertEqual(self.report.not_indexed[0]["amount"], "12.75")

    def test_amount_mismatch(self):
        self.assertEqual(len(self.report.amount_mismatches), 1)
        m = self.report.amount_mismatches[0]
        self.assertEqual(m["invoiceId"], "INV-004")
        self.assertEqual(m["delta"], "-9")

    def test_missing_onchain(self):
        self.assertEqual([m["invoiceId"] for m in self.report.missing_onchain],
                         ["INV-005"])

    def test_metrics(self):
        self.assertEqual(self.report.coverage_pct, 75.0)        # 3/4 index confirmed
        self.assertEqual(self.report.precision_pct, 75.0)       # 3/4 on-chain accounted
        self.assertEqual(self.report.amount_fidelity_pct, 66.67)  # 2/3 exact

    def test_memo_less_fallback_unique(self):
        payments = [pay("9", PAYER_A, "7.5", None)]
        index = [IndexEntry("INV-100", Decimal("7.5"), payer=PAYER_A)]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(len(report.matched), 1)

    def test_memo_less_fallback_ambiguous_stays_missing(self):
        payments = [pay("9", PAYER_A, "7.5", None), pay("10", PAYER_A, "7.5", None)]
        index = [IndexEntry("INV-100", Decimal("7.5"))]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(len(report.matched), 0)
        self.assertEqual(len(report.missing_onchain), 1)
        self.assertEqual(len(report.not_indexed), 2)

    def test_outgoing_ignored(self):
        outgoing = OnChainPayment(payment_id="x", tx_hash="txx", payer=MERCHANT,
                                  payee=PAYER_A, amount=Decimal("5"), memo="INV-001")
        report = reconcile(MERCHANT, self.index, self.payments + [outgoing])
        self.assertEqual(report.onchain_total, 4)

    def test_empty(self):
        report = reconcile(MERCHANT, [], [])
        self.assertIsNone(report.coverage_pct)
        self.assertIsNone(report.precision_pct)
        self.assertIsNone(report.amount_fidelity_pct)


class TestReconcileEdgeCases(unittest.TestCase):
    """Edge cases added 2026-12-16 (local improvement package, not yet pushed)."""

    def test_duplicate_memo_prefers_exact_amount(self):
        payments = [pay("1", PAYER_A, "10", "INV-DUP"), pay("2", PAYER_A, "25", "INV-DUP")]
        index = [IndexEntry("INV-DUP", Decimal("25"))]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual([m["txHash"] for m in report.matched], ["tx2"])
        self.assertEqual([n["txHash"] for n in report.not_indexed], ["tx1"])

    def test_asset_mismatch_is_not_exact_match(self):
        payments = [OnChainPayment(payment_id="1", tx_hash="tx1", payer=PAYER_A,
                                   payee=MERCHANT, amount=Decimal("25"),
                                   asset="USDC:GISSUER", memo="INV-A")]
        index = [IndexEntry("INV-A", Decimal("25"), asset="XLM")]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(len(report.matched), 0)
        self.assertEqual(len(report.amount_mismatches), 1)
        self.assertEqual(report.amount_mismatches[0]["asset"], "USDC:GISSUER")

    def test_non_xlm_asset_exact_match(self):
        payments = [OnChainPayment(payment_id="1", tx_hash="tx1", payer=PAYER_A,
                                   payee=MERCHANT, amount=Decimal("25.00"),
                                   asset="USDC:GISSUER", memo="INV-A")]
        index = [IndexEntry("INV-A", Decimal("25"), asset="USDC:GISSUER")]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(len(report.matched), 1)

    def test_decimal_trailing_zeros_match_exactly(self):
        payments = [pay("1", PAYER_A, "40.50", "INV-Z")]
        index = [IndexEntry("INV-Z", Decimal("40.5"))]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(len(report.matched), 1)
        self.assertEqual(report.amount_fidelity_pct, 100.0)

    def test_overpayment_delta_positive(self):
        payments = [pay("1", PAYER_A, "30", "INV-O")]
        index = [IndexEntry("INV-O", Decimal("25"))]
        report = reconcile(MERCHANT, index, payments)
        self.assertEqual(report.amount_mismatches[0]["delta"], "5")

    def test_to_dict_shape_and_json_serialisable(self):
        import json as _json
        payments = [pay("1", PAYER_A, "25", "INV-001")]
        index = [IndexEntry("INV-001", Decimal("25"))]
        d = reconcile(MERCHANT, index, payments).to_dict()
        _json.dumps(d)  # must not raise
        self.assertEqual(d["coveragePct"], 100.0)
        self.assertEqual(d["matched"][0]["invoiceId"], "INV-001")

    def test_empty_index_all_payments_not_indexed(self):
        payments = [pay("1", PAYER_A, "25", "INV-001")]
        report = reconcile(MERCHANT, [], payments)
        self.assertIsNone(report.coverage_pct)
        self.assertEqual(report.precision_pct, 0.0)
        self.assertEqual(len(report.not_indexed), 1)

if __name__ == "__main__":
    unittest.main()
