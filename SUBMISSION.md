# Stellar Hacks: Full Orbit — pacote de submissão (NEXUS Stellar Reconciler)

**Estado:** pronto a submeter após (1) criação do repo público pelo Founder e
(2) «sim» expresso. Nenhuma submissão efectuada. Prazo: **29 dez 2026 20:00 UTC**.

## Regras confirmadas (fonte oficial DoraHacks, lidas 14 dez 2026)

- Sem tema nem tecnologia obrigatórios; qualquer projecto que corra em Stellar.
- Repo público open-source (GitHub/GitLab/Bitbucket) com README claro: o que
  faz, para quem, como correr; declarar o que estiver incompleto/mock.
- Algo a correr em Stellar (testnet ou mainnet) com contract IDs ou tx hashes
  verificáveis pelos juízes.
- Instruções de execução claras (juízes clonam e correm); vídeo de demo
  **opcional**.
- Só trabalho feito durante o hackathon é pontuado.
- Julgamento /100: produto funcional 30 · inovação 25 · market fit 25 ·
  qualidade de código 20.
- Prémios (top 10, pagos em XLM): 1.º $3.000 · 2.º $2.000 · 3.º $1.250 ·
  4.º $1.000 · 5.º $750 · 6.º–10.º $400 cada. Menos de 10 projectos
  elegíveis → prémios restantes não atribuídos.
- Elegibilidade: indivíduos/equipas 18+, mundial (Portugal elegível);
  vencedor passa verificação de identidade (Didit) e entrega W-9/W-8BEN em
  14 dias. Participantes mantêm a propriedade e escolhem a licença (MIT).
- Submissões: 14 dez 16:00 UTC → 29 dez 20:00 UTC, via DoraHacks.

## Texto de submissão DoraHacks (pronto a colar)

**Project name:** NEXUS Stellar Reconciler

**One-liner:** Verify what a payment platform *says* you earned against what
actually settled on Stellar — and catch the revenue its index missed.

**Description:**
Payment platforms keep their own earnings index. Sometimes it is wrong: in
our original Stacks deployment of this reconciliation model, a public sample
found 25 settled movements missing from the platform index — money that
arrived but was never reported. NEXUS Stellar Reconciler brings that check to
Stellar. It fetches an account's incoming payments from Horizon (with
invoice memos), compares them against a platform index (invoice id, amount,
asset, payer), and reports coverage, precision, amount fidelity and every
discrepancy with transaction hashes as proof: matched payments, amount
mismatches, settled-but-unindexed revenue, and indexed-but-never-settled
entries. Matching is memo-first with a conservative unique fallback; amounts
use Decimal end to end; the tool is read-only and never signs transactions.

**What runs on Stellar:** a self-contained testnet demo creates a merchant
and two payer accounts (Friendbot), settles four real testnet payments with
invoice memos, and reconciles them against a deliberately imperfect index.
Recorded run (all `successful: true`):
- Merchant `GAD6GNSMYAYSZ4BSG5KRKBISP3NQ24JKMUW5PURJOMRGZ5IK44H2PURF`
- `933ff9355d19bb31c0f67f0edc56b67deaae6cace74acf9f95eafa12e157f834` (INV-001)
- `b555266ea6eaf07d6daadd4b1eddea64fefa3e654dc01f62af6ceb78c921dea3` (INV-002)
- `cd2312bc445ffa983c7a712675bd24254c8ef0c702006173112f5d91db9fd6d0` (INV-003)
- `350900b06b5693e5d3bd4d1676bc989c9336f66138377d5eaa59d18a28bd41ec` (INV-004)

Result: coverage 75%, precision 75%, amount fidelity 66.67% — INV-003
detected as settled-but-unindexed, INV-004 as a −9 XLM mismatch, INV-005 as
indexed-but-never-settled.

**How to run:** `pip install -r requirements.txt && python -m nexus_stellar.cli demo`
Offline unit tests: `python -m unittest discover -s tests -v` (9 tests).

**Honest scope:** working reconciler CLI, no hosted UI yet; path payments and
Soroban token events out of scope; memo-less fallback only on unique matches.
Built with AI assistance under human supervision; the reconciliation model
originates from our NEXUS SOVEREIGN work, all Stellar code written during the
hackathon window.

**Tags:** payments, agents, developer-tooling, reconciliation

## Vídeo (opcional — guião 90 s)

1. (0–10 s) Problema: «a plataforma diz que ganhaste X; a cadeia diz outra
   coisa» — exemplo dos 25 movimentos por reconciliar.
2. (10–35 s) `python -m nexus_stellar.cli demo` a correr: contas criadas,
   4 pagamentos testnet liquidados (mostrar hashes).
3. (35–65 s) Relatório: coverage/precision/fidelity + INV-003 detectado
   como receita não indexada.
4. (65–85 s) Explorer testnet a confirmar uma tx; CLI read-only contra a
   mesma conta.
5. (85–90 s) Fecho: read-only, Decimal, MIT, pronto para mainnet read-only.

## Checklist de submissão (pós-«sim»)

1. Founder cria repo público `Chaly-87/nexus-stellar-reconciler` (o conector
   GitHub não cria repos) e faz push do commit local preparado.
2. About do repo: descrição + tópicos (`stellar`, `reconciliation`,
   `payments`, `hackathon`).
3. (Opcional) gravar vídeo do guião acima e ligar na submissão.
4. Submeter no DoraHacks com o texto acima + link do repo + hashes.
5. Registar recibo (URL/ID/timestamp) no ledger; recompensa só conta com
   txid XLM verificado. Se vencer: Didit + W-8BEN em 14 dias (Founder).

## P5 — Inteligência económica

- **Recompensa anunciada:** $10.000 em XLM, top 10 (1.º $3.000 … 6.º–10.º $400).
- **Elegibilidade PT:** mundial, 18+, individual aceite; W-8BEN no pagamento.
- **Prazo:** 29 dez 2026 20:00 UTC. **Concorrentes:** ~557 registados
  (agregador HackOdds, 13 dez; projectos submetidos DESCONHECIDO).
- **Probabilidade fundamentada:** P(top-10) ≈ 8–15% — produto funcional
  provado em testnet e narrativa de mercado real (reconciliação de índices),
  mas campo aberto e concorrência numerosa; P(1.º–3.º) ≈ 2–4%.
- **Horas:** ~5 h executadas (investigação + protótipo + prova + pacote);
  restantes ~1–2 h (repo, vídeo opcional, submissão).
- **Custos:** 0 € (testnet/Friendbot; SDK open-source).
- **EV:** ≈ $55–140 (distribuição top-10 ponderada) — estimativa, não receita.
- **Reutilização:** motor de reconciliação reutilizável comercialmente
  (NEXUS multi-cadeia: Stacks + Stellar; relatório vendável a merchants/
  agentes pagos em XLM/USDC Stellar).
- **Evidências:** página oficial DoraHacks + regras; prova testnet em
  `evidence/testnet-proof.json` (hashes verificáveis no explorer/Horizon).
