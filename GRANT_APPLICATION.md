# Solana Foundation Grant Application Package — `sol-stable-ledger`

> **Submission Targets (Triple-Dip Strategy)**:
> 1. **Primary (OPEN NOW — Direct Global Application)**: **Solana Foundation Grants / Builder Program** → https://solana.org/grants
> 2. **Secondary (Singapore Instagrant — Note: Superteam Earn UI currently shows `isPaused: true` for year-end holidays; email POC directly with shipped GitHub Proof-of-Work & submit on Earn once unpaused)**:
>    - URL: https://earn.superteam.fun/grants/solana-foundation-sg-grants
>    - POC Email: `kimmi@sgbuidl.com`
> 3. **Optional Dual-Dip Bounty (Due 2027-01-19)**: **Build Station: Winter Challenge | Race Updates** (`$1,000 USDC` pool) → https://earn.superteam.fun/listing/build-station-winter-challenge-race-updates

---

## Copy-Paste Grant Application Fields

### 1. Project Name
`sol-stable-ledger` — Open-Source Read-Only Solana Stablecoin (USDG / PYUSD / USDC / Token-2022) & Fee Reconciliation CLI + MCP Server

### 2. Category / RFP Alignment
- **Developer Tooling** + **Payments & Stablecoin Infrastructure** (*Compliance & Onchain Accounting SDKs* + *Agentic Payments / MCP Tooling*)
- **License**: MIT (100% Open Source Public Good)
- **GitHub Repository (Live Proof of Work)**: `https://github.com/northstar-data-lab/sol-stable-ledger`

### 3. Requested Grant Amount & Payout Address
- **Requested Funding**: **`$2,000 USDG / USDC`** (Milestone-based; Milestone 1 MVP is already shipped and live on Mainnet RPC!)
- **Isolated Public Solana Wallet Address**: `H9xh6FcRpxiXk1kRBMrGPmMrCxbJMV8JeCrnUDCLo5XG`

### 4. Concise Executive Summary (150 words — Built for "Proof of Work > Credentials")
Businesses, DAOs, grant recipients, and AI agents using Solana for stablecoin payouts face a critical accounting gap: **legacy SPL-only Solana reconciliation tools ignore Token-2022 (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`)**, silently dropping holdings and transfers for **Paxos Global Dollar (`USDG`, MAS-regulated in Singapore)** and **PayPal USD (`PYUSD`)**. They also lump base gas fees, compute-budget priority fees, Jito MEV tips, and failed-tx fee burns into opaque lamport deltas.

**`sol-stable-ledger`** is a **100% read-only, MIT-licensed Python CLI and Model Context Protocol (MCP) server** that queries both SPL Token and Token-2022 accounts directly over standard Solana JSON-RPC, decomposes every transaction's stablecoin flow and exact network cost (`base fee`, `priority fee`, `Jito tip`, `Token-2022 transfer fee`, `SPL Memo`), and exports audit-ready **Xero**, **QuickBooks Online**, **Generic Double-Entry CSV**, **JSON**, and **Markdown** reconciliation reports — plus exposes 3 native read-only MCP tools for Claude/Cursor AI agents.

### 5. Why This Matters for the Solana & Singapore Stablecoin Ecosystem
1. **First-Class `USDG` & `Token-2022` Support**: Explicitly verifies and supports Singapore MAS-regulated `USDG` (`2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH`, Token-2022) and `PYUSD` alongside `USDC`, `USDT`, `EURC`, and `USDS`.
2. **Real Bookkeeping Interoperability**: Eliminates manual Solscan copy-pasting for Singapore/global SMEs, freelancers, and Superteam grant winners by exporting 1-click **Xero** & **QuickBooks** bank-statement CSVs with Solscan audit links and SPL Memo invoice tags.
3. **AI-Agent Native (Zero Custody Risk)**: Ships a zero-dependency stdio MCP server so autonomous finance/ops agents can audit any public treasury wallet without ever touching private keys.

### 6. Milestones & Budget (`$2,000` Total)

| Milestone | Scope & Deliverables | Status / Timeline | Budget |
| :--- | :--- | :--- | :---: |
| **M1 — Core Open-Source Engine & MCP Server (Proof of Work)** | MIT Python package `sol-stable-ledger`; dual SPL + Token-2022 JSON-RPC client; USDG/PYUSD/USDC/USDT/EURC/USDS registry; forensic base/priority/Jito-tip/failed-tx fee reconciler; Xero/QuickBooks/CSV/JSON/Markdown exporters; zero-dependency MCP server; automated unit & mainnet RPC verification suite live on GitHub. | **SHIPPED & VERIFIED TODAY** | **\$800** (40%) |
| **M2 — Production Packaging, FX Valuation & Ecosystem Guides** | Publish `sol-stable-ledger` to **PyPI** (`pip install sol-stable-ledger`); add historical daily USD/SGD/EUR FX valuation hooks for non-USD stablecoins (`EURC`) & SOL fee expense recognition; Helius/Triton enhanced batch RPC & multi-wallet consolidated treasury report; add TypeScript/Node CLI wrapper + 2-minute walkthrough demo video + community guide for Solana Pay / Superteam grant recipients. | **2 Weeks post-approval** | **\$1,200** (60%) |

### 7. Short Intro Email to Superteam Singapore POC (`kimmi@sgbuidl.com`) — Optional Direct Follow-Up

```text
Subject: Solana Foundation SG Instagrant Inquiry — sol-stable-ledger (Shipped Open-Source USDG/Token-2022 Accounting CLI + MCP)

Hi Kimmi,

I noticed the Solana Foundation Singapore Grants page on Superteam Earn is currently marked paused for the year-end period, so I wanted to reach out directly with a shipped Proof-of-Work public good built for the Singapore / Solana stablecoin ecosystem.

I've built and open-sourced `sol-stable-ledger` (MIT): https://github.com/northstar-data-lab/sol-stable-ledger

Problem solved: Legacy Solana accounting scripts only query classic SPL Token accounts and silently miss Token-2022 stablecoins — specifically Paxos USDG (2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH) and PYUSD — while failing to separate priority fees, Jito tips, and failed-tx burns for bookkeeping.

`sol-stable-ledger` is a 100% read-only CLI + MCP server that queries both SPL and Token-2022 natively over Solana JSON-RPC and exports Xero, QuickBooks, CSV, JSON, and Markdown reconciliation reports (with SPL Memo & Solscan audit trails).

I am seeking a modest $2,000 USDG Instagrant (M1 already shipped; M2 covers PyPI release, SGD/USD FX expense hooks for SOL gas fees, multi-wallet consolidation, and a short builder guide). Would love to know when SG Instagrants reopen on Earn or if we should route directly via solana.org/grants.

Best regards,
Northstar Data Lab
```
