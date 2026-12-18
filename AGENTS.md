# AGENTS.md — run instructions for judges and agents

## One command (full testnet demo)
```bash
pip install -r requirements.txt && python -m nexus_stellar.cli demo
```
Creates throwaway testnet accounts (Friendbot), settles 4 payments with
invoice memos, reconciles against a deliberately imperfect index.
Expected: coverage 75%, precision 75%, amount fidelity 66.67%.

## Offline verification (no network)
```bash
python -m unittest discover -s tests -v
```
16 tests over the pure reconciliation logic. Sample output:
`examples/sample-report.json`.

## Safety
The reconciler is read-only. It never signs or submits transactions.
Only `demo.py` signs, with throwaway testnet keys it creates itself.
No secrets are required or read.
