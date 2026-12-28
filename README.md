# `sol-stable-ledger` — Read-Only Solana Stablecoin, Token-2022 & Fee Reconciliation CLI + MCP Server

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/)
[![Solana Token-2022 Ready](https://img.shields.io/badge/Solana-SPL%20%2B%20Token--2022-14F195.svg)](#why-token-2022-matters-for-usdg--pyusd)

An open-source, **100% read-only** Solana accounting, treasury reconciliation, and **Model Context Protocol (MCP)** toolkit purpose-built for teams, DAOs, grant recipients, and AI agents operating with Solana stablecoins (**USDG, USDC, USDT, PYUSD, EURC, USDS**).

---

## Why `sol-stable-ledger` Exists (The Token-2022 Gap)

Most legacy Solana wallet scripts and tax exporters only query the classic SPL Token program (`TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA`). On Solana Mainnet today, **both Paxos Global Dollar (`USDG`, MAS-regulated in Singapore) and PayPal USD (`PYUSD`) run on Token-2022 (`TokenzQdBNbLqP5VEhdkAS6EPFLC1PHnBqCXEpPxuEb`)** — meaning legacy accounting tools silently drop USDG & PYUSD holdings and transfers.

`sol-stable-ledger` fixes this with zero custody risk:
- **Dual-Program Coverage Out of the Box**: Queries **both** SPL Token and Token-2022 (`Token Extensions`) natively over standard Solana JSON-RPC (`getTokenAccountsByOwner` + `getTransaction` with `maxSupportedTransactionVersion: 0`).
- **Forensic Network Cost Decomposition**: Separates every transaction's **Base Fee** (`5,000 lamports/sig`), **Priority Fee** (compute budget surcharge), **Jito MEV Tips** (matched against official Jito Block Engine tip accounts), **Token-2022 Transfer Fees** (`transferCheckedWithFee`), and **Failed Tx Fee Burns**.
- **ERP / Bookkeeping-Ready Exports**: One command outputs **Xero Bank Statement CSV**, **QuickBooks Online CSV**, **Generic Double-Entry CSV**, **Canonical JSON**, or an **Executive Markdown Reconciliation Report** with Solscan audit links & SPL Memo invoice references.
- **Zero-Dependency AI Agent MCP Server**: Run `sol-stable-ledger mcp` to expose 3 read-only financial audit tools directly to Claude Desktop, Cursor, or any MCP-compatible agent.
- **Strictly Read-Only by Architecture**: Never accepts, loads, or touches private keys, seed phrases, or signing endpoints.

---

## Supported Verified Mainnet Stablecoins

| Symbol | Name | Issuer | Program | Mainnet Mint |
| :---: | :--- | :--- | :---: | :--- |
| **USDG** | Global Dollar (MAS-Regulated) | Paxos Digital Singapore | **Token-2022** | `2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH` |
| **PYUSD** | PayPal USD | Paxos / PayPal | **Token-2022** | `2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo` |
| **USDC** | USD Coin | Circle | SPL Token | `EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v` |
| **USDT** | Tether USD | Tether | SPL Token | `Es9vMFrzaCERmJfrF4H2FYD4KCoNkY11McCe8BenwNYB` |
| **EURC** | Euro Coin | Circle | SPL Token | `HzwqbKZw8HxMN6bF2yFZNrht3c2iXXzpKcFu7uBEDKtr` |
| **USDS** | Sky Dollar | Sky Ecosystem | SPL Token | `USDSwr9ApdHk5bvJKMjzff41FfuX8bSxdKcR81vTwcA` |

*(Pass `--all-tokens` to include all arbitrary SPL and Token-2022 assets alongside stablecoins.)*

---

## Quick Start

```bash
pip install -e .

# 1. Inspect live SOL + SPL + Token-2022 stablecoin balances
sol-stable-ledger balances <SOLANA_PUBLIC_WALLET>

# 2. Generate a Markdown executive reconciliation report
sol-stable-ledger reconcile <SOLANA_PUBLIC_WALLET> --limit 50 --format markdown

# 3. Export directly for Xero or QuickBooks Online import
sol-stable-ledger reconcile <SOLANA_PUBLIC_WALLET> --since 2026-01-01 --format xero --out xero_bank_import.csv
sol-stable-ledger reconcile <SOLANA_PUBLIC_WALLET> --since 2026-01-01 --format quickbooks --out qbo_import.csv

# 4. Forensically inspect a single transaction (base vs priority fee, Jito tip, Token-2022 fees, memo)
sol-stable-ledger tx <TX_SIGNATURE> --wallet <SOLANA_PUBLIC_WALLET>

# 5. Use custom Helius / QuickNode / Triton RPC for high-volume histories
export SOLANA_RPC_URL="https://mainnet.helius-rpc.com/?api-key=YOUR_KEY"
```

---

## AI Agent Integration (MCP Server)

Add `sol-stable-ledger` to Claude Desktop, Cursor, or any MCP client:

```json
{
  "mcpServers": {
    "sol-stable-ledger": {
      "command": "python",
      "args": ["-m", "sol_stable_ledger", "mcp"],
      "env": {
        "SOLANA_RPC_URL": "https://api.mainnet-beta.solana.com"
      }
    }
  }
}
```

Exposed read-only MCP tools:
1. `solana_stablecoin_balances` — Live SOL + SPL & Token-2022 stablecoin holdings
2. `solana_reconcile_wallet` — Period trial balance, fee decomposition & audit journal
3. `solana_explain_transaction` — Single-transaction forensic breakdown

---

## Testing & Verification

```bash
pytest -v
```

Built and maintained by **Northstar Data Lab** (MIT Licensed).
