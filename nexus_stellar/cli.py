"""CLI: reconcile any Stellar account against a platform index JSON.

Usage:
  python -m nexus_stellar.cli reconcile --account G... --index index.json [--mainnet]
  python -m nexus_stellar.cli demo

Index JSON format: [{"invoiceId": "INV-1", "amount": "25", "asset": "XLM",
                     "payer": "G... (optional)"}]
Read-only: this tool never signs or submits transactions outside `demo`,
which only creates throwaway testnet accounts funded by Friendbot.
"""
from __future__ import annotations

import argparse
import json
from decimal import Decimal
from pathlib import Path

from .horizon import MAINNET_HORIZON, TESTNET_HORIZON, fetch_incoming_payments
from .reconcile import IndexEntry, reconcile


def load_index(path: str) -> list[IndexEntry]:
    raw = json.loads(Path(path).read_text())
    return [IndexEntry(invoice_id=e["invoiceId"],
                       amount=Decimal(str(e["amount"])),
                       asset=e.get("asset", "XLM"),
                       payer=e.get("payer")) for e in raw]


def main() -> None:
    parser = argparse.ArgumentParser(prog="nexus-stellar")
    sub = parser.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("reconcile", help="reconcile an account against an index")
    rec.add_argument("--account", required=True)
    rec.add_argument("--index", required=True)
    rec.add_argument("--mainnet", action="store_true",
                     help="use mainnet Horizon (default: testnet)")
    sub.add_parser("demo", help="run the self-contained testnet demo")
    args = parser.parse_args()

    if args.cmd == "demo":
        from .demo import run_demo
        print(json.dumps(run_demo(), indent=2))
        return

    horizon = MAINNET_HORIZON if args.mainnet else TESTNET_HORIZON
    payments = fetch_incoming_payments(args.account, horizon)
    report = reconcile(args.account, load_index(args.index), payments)
    print(json.dumps(report.to_dict(), indent=2))


if __name__ == "__main__":
    main()
