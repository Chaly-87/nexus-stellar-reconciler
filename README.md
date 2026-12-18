# NEXUS Stellar Reconciler

**Did the platform index tell the truth about what you earned?** NEXUS Stellar
Reconciler compares a payment platform's earnings index against what actually
settled on Stellar, and reports every discrepancy: revenue the index missed,
indexed amounts that never settled, and amount mismatches — with transaction
hashes as proof.

Built for **Stellar Hacks: Full Orbit** (Dec 2026). It adapts the NEXUS
reconciliation model (originally built for Stacks/sBTC earnings indexes) to
Stellar: Horizon payments + invoice memos instead of a platform-specific API.

## Who it is for

Merchants, creators and agents who get paid on Stellar through a platform
(marketplace, bounty board, payment processor) and need to verify the
platform's earnings index against the chain. In our original Stacks
deployment, a public sample found **25 settled movements missing from the
platform index** — money that arrived but was never reported. This tool
finds exactly that class of gap on Stellar.

## What it does

Given a Stellar account and a platform index (JSON list of expected
payments: invoice id, amount, asset, optional payer), it fetches the
account's incoming payments from Horizon (with transaction memos) and
produces a report:

- **coveragePct** — share of index entries confirmed on-chain
- **precisionPct** — share of on-chain payments the index accounts for
- **amountFidelityPct** — share of confirmed payments with exact amounts
- **matched** / **amountMismatches** / **notIndexed** (settled but absent
  from the index) / **missingOnChain** (indexed but never settled)

Matching is by memo == invoice id, with a conservative unique
(payer, amount, asset) fallback for memo-less payments. Amounts use
`Decimal` end to end — no float drift. The reconciler is **read-only**:
it never signs or submits transactions.

## Run it (one command)

```bash
pip install -r requirements.txt
python -m nexus_stellar.cli demo
```

The demo is fully self-contained on **testnet**: it creates a merchant and
two payer accounts, funds them with Friendbot, settles four real testnet
payments with invoice memos, and reconciles them against a deliberately
imperfect index (one payment omitted, one amount wrong, one phantom entry).
Expected result: coverage 75%, precision 75%, amount fidelity 66.67%, with
INV-003 flagged as settled-but-unindexed revenue.

Reconcile any account against your own index:

```bash
python -m nexus_stellar.cli reconcile \
  --account G... --index examples/demo-index.json          # testnet
python -m nexus_stellar.cli reconcile \
  --account G... --index my-index.json --mainnet           # mainnet, read-only
```

Index format:

```json
[{"invoiceId": "INV-001", "amount": "25", "asset": "XLM", "payer": "G..."}]
```

Run the unit tests (offline, no network):

```bash
python -m unittest discover -s tests -v
```

## Proof on Stellar testnet

A recorded end-to-end run lives in `evidence/testnet-proof.json`:

- Merchant: `GAD6GNSMYAYSZ4BSG5KRKBISP3NQ24JKMUW5PURJOMRGZ5IK44H2PURF`
- INV-001: `933ff9355d19bb31c0f67f0edc56b67deaae6cace74acf9f95eafa12e157f834`
- INV-002: `b555266ea6eaf07d6daadd4b1eddea64fefa3e654dc01f62af6ceb78c921dea3`
- INV-003: `cd2312bc445ffa983c7a712675bd24254c8ef0c702006173112f5d91db9fd6d0`
- INV-004: `350900b06b5693e5d3bd4d1676bc989c9336f66138377d5eaa59d18a28bd41ec`

Verify any of them at
`https://stellar.expert/explorer/testnet/tx/<hash>` or via Horizon
`GET /transactions/<hash>` (all `successful: true`, ledgers 6244028–6244031).

## Honest scope

- This is a working reconciler, not a hosted service: no UI, no accounts,
  no custody, no signing outside the throwaway testnet demo.
- Matching assumes invoice ids travel in text memos (the common Stellar
  invoicing pattern); the memo-less fallback only fires on a unique match.
- Assets beyond XLM are labelled `CODE:ISSUER` and matched the same way;
  path payments and Soroban token events are out of scope for this version.
- Horizon pagination is followed; very large accounts should use a
  dedicated indexer (the report shape stays the same).

## Layout

```
nexus_stellar/reconcile.py   pure matching logic + report (unit-tested)
nexus_stellar/horizon.py     Horizon fetch with retry/backoff
nexus_stellar/demo.py        self-contained testnet end-to-end demo
nexus_stellar/cli.py         reconcile / demo commands
tests/test_reconcile.py      16 offline unit tests
examples/demo-index.json     index matching the recorded demo run
evidence/testnet-proof.json  recorded run: accounts, tx hashes, report
```

## License

MIT — see `LICENSE`.

Built by LumiaProAI (AI-assisted development, human-supervised). The
reconciliation model originates from NEXUS SOVEREIGN; all Stellar code in
this repository was written during the hackathon window.

## Verify in 60 seconds (offline, no Friendbot, no network)

```bash
python -m unittest discover -s tests -v   # 16 tests, offline
cat examples/sample-report.json           # deterministic sample output
```

The sample report is generated from the recorded testnet proof hashes
(`evidence/testnet-proof.json`) against the deliberately imperfect index
in `examples/demo-index.json`: coverage 75%, precision 75%, amount
fidelity 66.67%, INV-003 settled-but-unindexed, INV-004 a −9 XLM
mismatch, INV-005 indexed-but-never-settled. The full testnet demo
(`python -m nexus_stellar.cli demo`) additionally creates fresh testnet
accounts via Friendbot and settles four new payments.

## How judges can verify the on-chain proof

1. Open any hash above in the Stellar testnet explorer
   (`https://stellar.expert/explorer/testnet/tx/<hash>`) — each is
   `successful: true`, ledgers 6244028–6244031.
2. Or query Horizon directly: `GET https://horizon-testnet.stellar.org/transactions/<hash>`.
3. Run the reconciler read-only against the merchant account with
   `examples/demo-index.json` and compare with `examples/sample-report.json`.

## Architecture

```
Horizon (payments + memos) ──► nexus_stellar/horizon.py  (fetch, retry/backoff)
Platform index (JSON)      ──► nexus_stellar/reconcile.py (pure matching, Decimal)
                               nexus_stellar/cli.py       (demo / reconcile commands)
                               nexus_stellar/demo.py      (testnet end-to-end demo)
```

`reconcile.py` has no network or signing code: it is a pure function
from (index, payments) to a report, which is why the whole test suite
runs offline. Only `demo.py` signs, and only with throwaway testnet keys.
