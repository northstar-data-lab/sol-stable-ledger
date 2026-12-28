"""Command-line interface for sol-stable-ledger."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path
from typing import Sequence

from .exporters import (
    export_generic_csv,
    export_json,
    export_markdown,
    export_quickbooks_csv,
    export_xero_csv,
)
from .mcp_server import run_stdio_mcp_server
from .reconciler import build_reconciliation_report, parse_transaction_entry, summarize_balances
from .registry import DEFAULT_MAINNET_RPC
from .rpc import SolanaReadOnlyClient


async def _cmd_balances(args: argparse.Namespace) -> int:
    async with SolanaReadOnlyClient(rpc_url=args.rpc_url) as client:
        sol_bal, tok_accts = await asyncio.gather(
            client.get_sol_balance(args.wallet),
            client.get_all_token_accounts(args.wallet),
        )
    snap = summarize_balances(
        args.wallet, sol_bal, tok_accts, stablecoins_only=not args.all_tokens
    )
    output = json.dumps(snap, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0


async def _cmd_reconcile(args: argparse.Namespace) -> int:
    async with SolanaReadOnlyClient(rpc_url=args.rpc_url, concurrency=args.concurrency) as client:
        sol_bal, tok_accts, sigs = await asyncio.gather(
            client.get_sol_balance(args.wallet),
            client.get_all_token_accounts(args.wallet),
            client.get_signatures(args.wallet, limit=args.limit),
        )
        snap = summarize_balances(
            args.wallet, sol_bal, tok_accts, stablecoins_only=not args.all_tokens
        )
        tx_pairs = await client.get_transactions_batch(
            [s["signature"] for s in sigs if s.get("signature")]
        )

    report = build_reconciliation_report(
        args.wallet,
        snap,
        tx_pairs,
        since_date=args.since,
        until_date=args.until,
        stablecoins_only=not args.all_tokens,
    )

    fmt = args.format
    if fmt == "json":
        rendered = export_json(report)
    elif fmt == "csv":
        rendered = export_generic_csv(report)
    elif fmt == "xero":
        rendered = export_xero_csv(report)
    elif fmt == "quickbooks":
        rendered = export_quickbooks_csv(report)
    else:
        rendered = export_markdown(report)

    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    return 0


async def _cmd_tx(args: argparse.Namespace) -> int:
    async with SolanaReadOnlyClient(rpc_url=args.rpc_url) as client:
        tx = await client.get_transaction(args.signature)
    if not tx:
        print(json.dumps({"error": f"Transaction not found: {args.signature}"}))
        return 1
    lines = parse_transaction_entry(
        args.signature, tx, wallet=args.wallet, stablecoins_only=False
    )
    print(json.dumps({"signature": args.signature, "entries": lines}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    default_rpc = os.getenv("SOLANA_RPC_URL", DEFAULT_MAINNET_RPC)
    parser = argparse.ArgumentParser(
        prog="sol-stable-ledger",
        description=(
            "Read-only Solana stablecoin (USDG/USDC/USDT/PYUSD/EURC), "
            "Token-2022 & fee reconciliation CLI + MCP server."
        ),
    )
    parser.add_argument("--rpc-url", default=default_rpc, help="Solana JSON-RPC URL")
    sub = parser.add_subparsers(dest="command", required=True)

    p_bal = sub.add_parser("balances", help="Inspect SOL + SPL/Token-2022 stablecoin balances")
    p_bal.add_argument("wallet", help="Solana base58 public wallet address")
    p_bal.add_argument("--all-tokens", action="store_true", help="Include non-stablecoin tokens")
    p_bal.add_argument("--out", help="Optional output file path")

    p_rec = sub.add_parser("reconcile", help="Generate audit-ready reconciliation ledger")
    p_rec.add_argument("wallet", help="Solana base58 public wallet address")
    p_rec.add_argument("--limit", type=int, default=30, help="Recent signatures to fetch (default 30)")
    p_rec.add_argument("--since", help="Filter entries on/after YYYY-MM-DD")
    p_rec.add_argument("--until", help="Filter entries on/before YYYY-MM-DD")
    p_rec.add_argument("--all-tokens", action="store_true", help="Include non-stablecoin tokens")
    p_rec.add_argument("--concurrency", type=int, default=3, help="RPC concurrency (default 3)")
    p_rec.add_argument(
        "--format",
        choices=["json", "csv", "xero", "quickbooks", "markdown"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    p_rec.add_argument("--out", help="Optional output file path")

    p_tx = sub.add_parser("tx", help="Forensically explain a single Solana transaction")
    p_tx.add_argument("signature", help="Solana transaction signature")
    p_tx.add_argument("--wallet", help="Optional wallet perspective for signed deltas")

    sub.add_parser("mcp", help="Start stdio Model Context Protocol (MCP) server for AI agents")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "balances":
        return asyncio.run(_cmd_balances(args))
    if args.command == "reconcile":
        return asyncio.run(_cmd_reconcile(args))
    if args.command == "tx":
        return asyncio.run(_cmd_tx(args))
    if args.command == "mcp":
        asyncio.run(run_stdio_mcp_server())
        return 0
    return 1
