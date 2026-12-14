"""NEXUS Stellar Reconciler — pure reconciliation logic (no network).

Compares a platform earnings index (what a payment platform *says* a
merchant earned) against on-chain Stellar payments (what actually settled),
and reports coverage, precision, amount fidelity and every discrepancy.

This mirrors the NEXUS SOVEREIGN reconciliation model (originally built for
Stacks/sBTC) adapted to Stellar Horizon data.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Optional


@dataclass(frozen=True)
class IndexEntry:
    invoice_id: str
    amount: Decimal
    asset: str = "XLM"
    payer: Optional[str] = None


@dataclass(frozen=True)
class OnChainPayment:
    payment_id: str
    tx_hash: str
    payer: str
    payee: str
    amount: Decimal
    asset: str = "XLM"
    memo: Optional[str] = None
    created_at: Optional[str] = None


@dataclass
class ReconciliationReport:
    account: str
    index_total: int
    onchain_total: int
    matched: list = field(default_factory=list)          # exact id+amount matches
    amount_mismatches: list = field(default_factory=list)  # id matched, amount differs
    not_indexed: list = field(default_factory=list)       # on-chain, absent from index
    missing_onchain: list = field(default_factory=list)   # indexed, never settled

    @property
    def coverage_pct(self) -> Optional[float]:
        """Share of index entries confirmed on-chain (exact or mismatched id)."""
        if self.index_total == 0:
            return None
        confirmed = len(self.matched) + len(self.amount_mismatches)
        return round(100.0 * confirmed / self.index_total, 2)

    @property
    def precision_pct(self) -> Optional[float]:
        """Share of on-chain payments the index accounts for."""
        if self.onchain_total == 0:
            return None
        accounted = len(self.matched) + len(self.amount_mismatches)
        return round(100.0 * accounted / self.onchain_total, 2)

    @property
    def amount_fidelity_pct(self) -> Optional[float]:
        """Of id-confirmed payments, share whose amount matches exactly."""
        confirmed = len(self.matched) + len(self.amount_mismatches)
        if confirmed == 0:
            return None
        return round(100.0 * len(self.matched) / confirmed, 2)

    def to_dict(self) -> dict:
        return {
            "account": self.account,
            "indexTotal": self.index_total,
            "onchainTotal": self.onchain_total,
            "coveragePct": self.coverage_pct,
            "precisionPct": self.precision_pct,
            "amountFidelityPct": self.amount_fidelity_pct,
            "matched": self.matched,
            "amountMismatches": self.amount_mismatches,
            "notIndexed": self.not_indexed,
            "missingOnChain": self.missing_onchain,
        }


def reconcile(account: str, index: list[IndexEntry],
              payments: list[OnChainPayment]) -> ReconciliationReport:
    """Reconcile index entries against on-chain payments for one account.

    Matching: primary key is the payment memo == invoice_id. Entries without
    a memo match fall back to a unique (payer, amount, asset) match.
    Only incoming payments to `account` are considered.
    """
    incoming = [p for p in payments if p.payee == account]
    report = ReconciliationReport(
        account=account, index_total=len(index), onchain_total=len(incoming))

    by_memo: dict[str, list[OnChainPayment]] = {}
    for p in incoming:
        if p.memo:
            by_memo.setdefault(p.memo, []).append(p)

    used: set[str] = set()

    def claim(entry: IndexEntry, payment: OnChainPayment) -> None:
        used.add(payment.payment_id)
        record = {
            "invoiceId": entry.invoice_id,
            "txHash": payment.tx_hash,
            "payer": payment.payer,
            "asset": payment.asset,
            "indexedAmount": str(entry.amount),
            "onchainAmount": str(payment.amount),
        }
        if entry.amount == payment.amount and entry.asset == payment.asset:
            report.matched.append(record)
        else:
            record["delta"] = str(payment.amount - entry.amount)
            report.amount_mismatches.append(record)

    unmatched_entries: list[IndexEntry] = []
    for entry in index:
        candidates = [p for p in by_memo.get(entry.invoice_id, [])
                      if p.payment_id not in used]
        if candidates:
            # Prefer an exact-amount candidate when several share a memo.
            exact = [p for p in candidates
                     if p.amount == entry.amount and p.asset == entry.asset]
            claim(entry, exact[0] if exact else candidates[0])
        else:
            unmatched_entries.append(entry)

    # Fallback: unique (payer, amount, asset) match for memo-less payments.
    still_missing: list[IndexEntry] = []
    for entry in unmatched_entries:
        pool = [p for p in incoming
                if p.payment_id not in used
                and p.amount == entry.amount and p.asset == entry.asset
                and (entry.payer is None or p.payer == entry.payer)]
        if len(pool) == 1:
            claim(entry, pool[0])
        else:
            still_missing.append(entry)

    for entry in still_missing:
        report.missing_onchain.append({
            "invoiceId": entry.invoice_id,
            "indexedAmount": str(entry.amount),
            "asset": entry.asset,
            "payer": entry.payer,
        })

    for p in incoming:
        if p.payment_id not in used:
            report.not_indexed.append({
                "txHash": p.tx_hash,
                "payer": p.payer,
                "amount": str(p.amount),
                "asset": p.asset,
                "memo": p.memo,
                "createdAt": p.created_at,
            })

    return report
