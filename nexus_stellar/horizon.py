"""Horizon access: fetch incoming payments for a Stellar account."""
from __future__ import annotations

import time
from decimal import Decimal

from stellar_sdk import Server
from stellar_sdk.exceptions import ConnectionError as SdkConnectionError

from .reconcile import OnChainPayment

TESTNET_HORIZON = "https://horizon-testnet.stellar.org"
MAINNET_HORIZON = "https://horizon.stellar.org"


def asset_label(record: dict) -> str:
    if record.get("asset_type") == "native":
        return "XLM"
    return f"{record.get('asset_code')}:{record.get('asset_issuer')}"


def fetch_incoming_payments(account: str, horizon_url: str = TESTNET_HORIZON,
                            limit: int = 200) -> list[OnChainPayment]:
    """Return payment operations received by `account`, with tx memos."""
    server = Server(horizon_url)
    payments: list[OnChainPayment] = []
    memo_cache: dict[str, str | None] = {}

    def call_retry(fn):
        last_exc: Exception | None = None
        for attempt in range(6):
            try:
                return fn()
            except SdkConnectionError as exc:
                last_exc = exc
                time.sleep(5 * (attempt + 1))
        raise RuntimeError("Horizon request failed after retries") from last_exc

    def memo_for(tx_hash: str) -> str | None:
        if tx_hash not in memo_cache:
            tx = call_retry(lambda: server.transactions().transaction(tx_hash).call())
            memo_cache[tx_hash] = tx.get("memo") if tx.get("memo_type") == "text" else None
        return memo_cache[tx_hash]

    page = call_retry(lambda: server.payments().for_account(account)
                      .limit(limit).order(desc=False).call())
    while True:
        for rec in page["_embedded"]["records"]:
            if rec.get("type") != "payment" or rec.get("to") != account:
                continue
            payments.append(OnChainPayment(
                payment_id=rec["id"],
                tx_hash=rec["transaction_hash"],
                payer=rec["from"],
                payee=rec["to"],
                amount=Decimal(rec["amount"]),
                asset=asset_label(rec),
                memo=memo_for(rec["transaction_hash"]),
                created_at=rec.get("created_at"),
            ))
        next_href = page.get("_links", {}).get("next", {}).get("href")
        if not next_href or not page["_embedded"]["records"]:
            break
        page = server._client.get(next_href).json()
    return payments
