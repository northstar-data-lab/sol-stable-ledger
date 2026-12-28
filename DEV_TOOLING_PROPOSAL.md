# Developer Tooling Grant Proposal
**Solana Foundation — Application Template**

---

## 1. Applicant Information

- **Project / Tool Name**: `sol-stable-ledger` (Read-Only Solana Stablecoin, Token-2022 & Fee Reconciliation CLI + MCP Server)
- **Applicant / Organization**: Northstar Data Lab
- **Primary Contact**: Northstar Data Lab — `northstardatalab.hq@gmail.com` — GitHub: `https://github.com/northstar-data-lab`
- **Total Amount Requested (USD)**: `$2,000`
- **Relevant Experience & Track Record**:
  Northstar Data Lab builds production-grade open-source financial data, regulatory intelligence, and Model Context Protocol (MCP) developer tooling with institutional accounting rigor. Shipped open-source repositories and live cloud data tools include:
  - `sol-stable-ledger` (Live Solana Mainnet POC — MIT): https://github.com/northstar-data-lab/sol-stable-ledger
  - `taiwan-mops-supply-chain-intel` (Production Apify MCP Actor): https://github.com/northstar-data-lab/taiwan-mops-supply-chain-intel
  - `pharma-medtech-regulatory-intel` (Production Apify MCP Actor): https://github.com/northstar-data-lab/pharma-medtech-regulatory-intel
  - `saas-pricing-changelog-monitor` (Production Apify MCP Actor): https://github.com/northstar-data-lab/saas-pricing-changelog-monitor
  - `hk-property-market-intel` (Production Apify MCP Actor): https://github.com/northstar-data-lab/hk-property-market-intel

---

## 2. Overview of Ecosystem Impact

### How is this project a public good for the Solana community?
As Solana becomes the primary settlement layer for stablecoin payments, DAO treasuries, grant disbursements, and AI agent commerce, builders and finance operators face an acute open-source tooling gap:

1. **Token-2022 Blind Spot (`USDG` & `PYUSD`)**: On Solana Mainnet, both Paxos Global Dollar (`USDG`, `2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH`, MAS-regulated in Singapore) and PayPal USD (`PYUSD`, `2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo`) operate under **Token-2022** (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`). Most legacy open-source Solana wallet scripts and accounting exporters only query the classic SPL Token program (`Tokenkeg...`), silently omitting USDG and PYUSD holdings and transfers.
2. **Opaque Network Fee Accounting**: Existing scripts collapse base transaction fees (`5,000 lamports/sig`), compute-budget priority fees, Jito MEV tips, Token-2022 `transferCheckedWithFee` deductions, and failed-transaction fee burns into raw lamport deltas — making audit-ready bookkeeping impossible without costly enterprise SaaS subscriptions.
3. **Zero-Custody AI Agent Compatibility**: Finance and developer AI agents (Claude, Cursor, custom MCP workflows) lack a lightweight, zero-private-key, MIT-licensed Model Context Protocol (MCP) server for deterministic on-chain treasury auditing.

`sol-stable-ledger` addresses all three gaps as a completely public, free, MIT-licensed open-source public good with zero vendor lock-in and zero custody risk.

### Specific benefits to Solana developers
- **Solana Pay & Stablecoin App Developers**: Drop-in Python library and CLI to reconcile merchant/treasury wallets across `USDG`, `PYUSD`, `USDC`, `USDT`, `EURC`, and `USDS` over any standard Solana JSON-RPC (public Mainnet, Helius, QuickNode, Triton) without writing custom Token-2022 parsers.
- **DAO Treasurers, SMEs & Grant Recipients**: Single-command export to **Xero Bank Statement CSV**, **QuickBooks Online CSV**, **Generic Double-Entry CSV**, **Canonical JSON**, and **Executive Markdown** with SPL Memo invoice references and Solscan audit links.
- **AI / Agentic Developers**: Plug-and-play stdio MCP server (`sol-stable-ledger mcp`) exposing 3 strictly read-only tools (`solana_stablecoin_balances`, `solana_reconcile_wallet`, `solana_explain_transaction`) directly to LLM coding and finance agents.

---

## 3. Product Design

### Architecture & how it works
`sol-stable-ledger` follows a clean, stateless, strictly read-only pipeline (never accepts, imports, or signs with private keys):

1. **Dual-Program Async RPC Layer (`rpc.py`)**: Uses `httpx.AsyncClient` against standard Solana JSON-RPC 2.0 with exponential backoff on HTTP 429 and configurable concurrency. Concurrently invokes `getBalance`, `getTokenAccountsByOwner` for **both** `SPL Token` and `Token-2022` program IDs, paginated `getSignaturesForAddress`, and `getTransaction` (`encoding: "jsonParsed"`, `maxSupportedTransactionVersion: 0`).
2. **Verified Stablecoin & Jito Registry (`registry.py`)**: Maintains verified Mainnet mint addresses, decimals, issuers, and program classifications for `USDG`, `PYUSD`, `USDC`, `USDT`, `EURC`, and `USDS`, plus official Jito Block Engine tip accounts and SPL Memo v1/v2 program IDs (with `--all-tokens` support for arbitrary SPL/Token-2022 mints).
3. **Forensic Reconciliation Engine (`reconciler.py`)**: Computes exact `Decimal`-precision signed balance deltas from `preTokenBalances` vs. `postTokenBalances`, maps counterparty authorities, extracts SPL Memos, detects `transferCheckedWithFee` Token-2022 fees, separates base fee vs. priority fee vs. Jito tip vs. failed-tx fee burn, and aggregates trial balances by asset.
4. **Bookkeeping Exporter Layer (`exporters.py`)**: Deterministic serializers for Canonical JSON, Generic Double-Entry CSV, Xero CSV, QuickBooks Online CSV, and Markdown executive summaries.
5. **Zero-Dependency MCP Server (`mcp_server.py`)**: Pure-Python line-delimited JSON-RPC 2.0 MCP server over `stdin`/`stdout` implementing `initialize`, `tools/list`, and `tools/call`.

### Key features
- Native dual-program **SPL Token + Token-2022** coverage (`USDG`, `PYUSD`, `USDC`, `USDT`, `EURC`, `USDS`, plus arbitrary mints)
- Forensic decomposition of **Base Fees**, **Priority Fees**, **Jito MEV Tips**, **Token-2022 Transfer Fees**, and **Failed Tx Fee Burns**
- Built-in **Xero**, **QuickBooks Online**, **Double-Entry CSV**, **JSON**, and **Markdown** accounting exports
- **SPL Memo** invoice tagging and **Solscan** audit trail hyperlinks on every journal line
- **Multi-wallet consolidated treasury mode** and **historical daily USD/SGD/EUR FX valuation hooks** (Beta M2 expansion)
- **Zero-dependency MCP server** for Claude Desktop, Cursor, and autonomous AI workflows

### Integration into existing developer workflows
- **CLI / Cron Pipelines**: `pip install sol-stable-ledger` → run `sol-stable-ledger reconcile <wallet> --since 2026-01-01 --format xero --out ledger.csv` inside GitHub Actions, Airflow, or local month-end close scripts.
- **Python SDK**: Import `SolanaReadOnlyClient`, `summarize_balances`, and `build_reconciliation_report` directly in FastAPI/Django/analytics backends.
- **AI Agent MCP Config**: Add `{"command": "sol-stable-ledger", "args": ["mcp"]}` to Claude Desktop or Cursor MCP configuration to audit any Solana treasury address conversationally.

### Technology stack
- **Language & Runtime**: Python 3.11+ (PEP 621 `pyproject.toml`, zero compiled C extensions, single lightweight runtime dependency `httpx`)
- **Protocols**: Solana JSON-RPC 2.0 (`maxSupportedTransactionVersion: 0`, `jsonParsed`), Model Context Protocol (MCP `2024-11-05`)
- **Testing & CI**: `pytest`, `httpx.MockTransport` deterministic unit/integration tests, live Solana Mainnet RPC verification, `flake8` linting, GitHub Actions CI, PyPI trusted publishing

### Proof-of-Concept (Live Now)
- **Public MIT GitHub Repository**: https://github.com/northstar-data-lab/sol-stable-ledger
- Already implements full dual SPL + Token-2022 balance lookup, forensic reconciler, all 5 exporters (Xero, QuickBooks, CSV, JSON, Markdown), stdio MCP server, and 5 passing automated unit/pipeline tests verified against live Solana Mainnet RPC (including live `USDG` Token-2022 verification).

---

## 4. Budget Breakdown (Milestones)

### 4a. Completed First Version (Beta) — per component (`$1,000` total)
- **Component 1 — Production Core Engine, Multi-Wallet Consolidation & FX Valuation (`$500`)**:
  - Finalize Beta release of the dual SPL + Token-2022 RPC/reconciler engine, add multi-wallet consolidated trial balance support, Helius/Triton RPC batch optimization, and optional historical daily USD/SGD/EUR FX valuation for SOL gas fee expense recognition and EURC entries.
  - *Testing Plan*: ≥90% unit test coverage via `pytest` with mocked SPL, Token-2022 (`USDG`/`PYUSD`), Jito tip, v0 ALT, and failed-tx fixtures + live Mainnet integration smoke test suite in GitHub Actions.
- **Component 2 — Packaging, MCP Production Hardening & ERP Templates (`$500`)**:
  - Publish `sol-stable-ledger` v1.0 to **PyPI** (`pip install sol-stable-ledger`), add NetSuite CSV export alongside verified Xero & QuickBooks templates, harden MCP server error/timeout handling with Claude Desktop & Cursor config templates, and ship a 2-minute walkthrough demo + builder docs.
  - *Testing Plan*: Automated end-to-end CLI & MCP JSON-RPC protocol tests across Linux, macOS, and Windows CI runners + sample CSV import validation against Xero/QuickBooks schemas.

### 4b. Maintenance — minimum 6 months (`$600` total = `$100 / month × 6 months`)
- **Scope**: Active maintenance for 6 full months following Beta completion (`$100/month` paid per completed monthly milestone):
  - Monitor Solana RPC / Token-2022 extension updates, new mainstream stablecoin mint additions, and Jito tip account changes;
  - Triage and resolve GitHub Issues and community PRs within 72 hours;
  - Run automated weekly Mainnet RPC health tests via GitHub Actions and publish patch releases to PyPI.

### 4c. User Adoption (`$400` total, paid in 25% milestone increments)
- **Metric 1 — Package Downloads & Developer Adoption (`$200`)**: Reach **1,000 non-mirror PyPI downloads** and **50+ GitHub Stars/Forks** within 6 months of v1.0 release.
  - *Tracking*: Publicly verifiable via `pypistats.org/packages/sol-stable-ledger` and GitHub Insights/API. Paid in 25% increments (every 250 downloads / proportional target progress).
- **Metric 2 — Ecosystem & AI Directory Integrations (`$200`)**: Get `sol-stable-ledger` listed and integrated across **4 public ecosystem channels** (e.g., official MCP Server registries such as Glama/Smithery/Awesome-MCP, Apify Store MCP wrapper, Solana developer cookbook/awesome-solana lists, and at least 2 published community tutorials/case studies for Superteam & Solana Pay teams).
  - *Tracking*: Public verifiable URLs, merged PR links, and usage metrics reported in monthly grant updates. Paid in 25% increments per verified integration.

### Milestone Summary Table

| # | Milestone / Deliverable | Success Criteria | Amount (USD) |
| :-: | :--- | :--- | :---: |
| 1 | Beta Component 1: Core Engine, Multi-Wallet Consolidation & FX Valuation | Merged public GitHub release with ≥90% `pytest` coverage + passing live Mainnet USDG/PYUSD/USDC integration tests | `$500` |
| 2 | Beta Component 2: PyPI v1.0 Package, Hardened MCP Server, NetSuite/Xero/QBO Exports & Demo | Live `pip install sol-stable-ledger` on PyPI, passing cross-OS CI (Win/Mac/Linux), published walkthrough docs & demo | `$500` |
| 3 | Active Maintenance (6 Monthly Milestones × `$100`/mo) | Monthly release/health reports, weekly Mainnet CI green, <72h GitHub issue triage across 6 consecutive months | `$600` |
| 4 | User Adoption Metric 1: PyPI & GitHub Developer Adoption (25% increments) | 1,000 PyPI downloads (`pypistats.org`) & 50+ GitHub stars/forks within 6 months | `$200` |
| 5 | User Adoption Metric 2: Ecosystem & MCP Registry Integrations (25% increments) | 4 verified public ecosystem listings/integrations (MCP registries, awesome-solana, tutorials/case studies) | `$200` |
| **Total** | **Full Production Release + 6-Month Maintenance + Quantified Adoption** | **All milestones verifiable publicly on GitHub & PyPI** | **`$2,000`** |

---

## 5. Acknowledgements

- [✔] **Yes** — The project will release a published production version by the end of the grant agreement.
- [✔] **Yes** — The project will be completely public and open-source (MIT License).
- [✔] **Yes** — The team agrees to at least 6 months of maintenance.
- [✔] **Yes** — The team agrees to meet quantifiable user-adoption metrics.
