"""End-to-end testnet demo.

Creates fresh testnet accounts (merchant + two payers), funds them with
Friendbot, settles real testnet payments carrying invoice memos, then
reconciles them against a deliberately imperfect platform index:

  INV-001  25.00 XLM  paid, indexed            -> matched
  INV-002  40.50 XLM  paid, indexed            -> matched
  INV-003  12.75 XLM  paid, NOT indexed        -> notIndexed (revenue the
                                                  platform index missed)
  INV-004  90.00 XLM  paid, indexed as 99.00   -> amountMismatch
  INV-005  (no payment), indexed as 60.00      -> missingOnChain

Secret keys are written only to a git-ignored local file; the evidence
file contains public keys and transaction hashes only.
"""
from __future__ import annotations

import json
import time
import urllib.request
from decimal import Decimal
from pathlib import Path

from stellar_sdk import Asset, Keypair, Network, Server, TransactionBuilder

from .horizon import TESTNET_HORIZON, fetch_incoming_payments
from .reconcile import IndexEntry, reconcile

HERE = Path(__file__).resolve().parent.parent
KEYS_FILE = HERE / ".demo-keys.json"          # git-ignored, testnet only
EVIDENCE_FILE = HERE / "evidence" / "testnet-proof.json"
FRIENDBOT = "https://friendbot.stellar.org/?addr={}"


def fund(public_key: str) -> None:
    req = urllib.request.Request(
        FRIENDBOT.format(public_key),
        headers={"User-Agent": "nexus-stellar-demo/0.1 (+https://stellar.org)"})
    last_exc: Exception | None = None
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                r.read()
            return
        except Exception as exc:  # transient network / 5xx / disconnects
            last_exc = exc
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"friendbot funding failed for {public_key}") from last_exc


def load_account_retry(server: Server, public_key: str):
    from stellar_sdk.exceptions import ConnectionError as SdkConnectionError
    last_exc: Exception | None = None
    for attempt in range(6):
        try:
            return server.load_account(public_key)
        except SdkConnectionError as exc:
            last_exc = exc
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"load_account failed for {public_key}") from last_exc


def submit_resilient(server: Server, payer: Keypair, merchant_pk: str,
                     amount: str, memo: str) -> str:
    """Submit with hash-polling fallback: a POST timeout does not mean the
    transaction failed, so we poll by hash before rebuilding."""
    from stellar_sdk.exceptions import ConnectionError as SdkConnectionError
    from stellar_sdk.exceptions import NotFoundError

    for _attempt in range(3):
        account = load_account_retry(server, payer.public_key)
        tx = (TransactionBuilder(account, Network.TESTNET_NETWORK_PASSPHRASE,
                                 base_fee=100)
              .append_payment_op(merchant_pk, Asset.native(), amount)
              .add_text_memo(memo)
              .set_timeout(120)
              .build())
        tx.sign(payer)
        tx_hash = tx.hash().hex()
        try:
            resp = server.submit_transaction(tx)
            return resp["hash"]
        except SdkConnectionError:
            for _ in range(18):  # poll ~90 s
                time.sleep(5)
                try:
                    found = server.transactions().transaction(tx_hash).call()
                    if found.get("successful"):
                        return tx_hash
                except (NotFoundError, SdkConnectionError):
                    continue
    raise RuntimeError(f"payment {memo} could not be confirmed on testnet")


def pay(server: Server, payer: Keypair, merchant_pk: str,
        amount: str, memo: str) -> str:
    return submit_resilient(server, payer, merchant_pk, amount, memo)


def run_demo() -> dict:
    server = Server(TESTNET_HORIZON)
    merchant, payer_a, payer_b = (Keypair.random() for _ in range(3))
    for kp in (merchant, payer_a, payer_b):
        fund(kp.public_key)
    KEYS_FILE.write_text(json.dumps({
        "network": "testnet",
        "merchant": merchant.secret,
        "payer_a": payer_a.secret,
        "payer_b": payer_b.secret,
    }, indent=2))

    txs = {
        "INV-001": pay(server, payer_a, merchant.public_key, "25", "INV-001"),
        "INV-002": pay(server, payer_b, merchant.public_key, "40.5", "INV-002"),
        "INV-003": pay(server, payer_a, merchant.public_key, "12.75", "INV-003"),
        "INV-004": pay(server, payer_b, merchant.public_key, "90", "INV-004"),
    }
    time.sleep(6)  # let Horizon ingest

    index = [
        IndexEntry("INV-001", Decimal("25"), payer=payer_a.public_key),
        IndexEntry("INV-002", Decimal("40.5"), payer=payer_b.public_key),
        # INV-003 deliberately omitted: settled on-chain, absent from index
        IndexEntry("INV-004", Decimal("99"), payer=payer_b.public_key),  # wrong amount
        IndexEntry("INV-005", Decimal("60"), payer=payer_a.public_key),  # phantom
    ]

    payments = fetch_incoming_payments(merchant.public_key)
    report = reconcile(merchant.public_key, index, payments)

    evidence = {
        "network": "stellar-testnet",
        "horizon": TESTNET_HORIZON,
        "merchant": merchant.public_key,
        "payers": [payer_a.public_key, payer_b.public_key],
        "transactions": txs,
        "explorer": {k: f"https://stellar.expert/explorer/testnet/tx/{v}"
                     for k, v in txs.items()},
        "report": report.to_dict(),
    }
    EVIDENCE_FILE.parent.mkdir(exist_ok=True)
    EVIDENCE_FILE.write_text(json.dumps(evidence, indent=2))
    return evidence


if __name__ == "__main__":
    print(json.dumps(run_demo(), indent=2))
