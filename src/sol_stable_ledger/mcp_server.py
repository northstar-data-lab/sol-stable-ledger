"""Zero-dependency pure-Python JSON-RPC 2.0 stdio MCP Server for read-only Solana reconciliation."""

from __future__ import annotations

import asyncio
import json
import sys
from typing import Any

from . import __version__
from .exporters import export_markdown
from .reconciler import build_reconciliation_report, parse_transaction_entry, summarize_balances
from .registry import DEFAULT_MAINNET_RPC
from .rpc import SolanaReadOnlyClient

MCP_TOOLS: list[dict[str, Any]] = [
    {
        "name": "solana_stablecoin_balances",
        "description": (
            "Read-only lookup of SOL and SPL + Token-2022 stablecoin balances "
            "(USDC, USDT, USDG, PYUSD, EURC, USDS) for any Solana wallet address."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "wallet": {"type": "string", "description": "Solana base58 public wallet address"},
                "stablecoins_only": {
                    "type": "boolean",
                    "description": "Filter holdings strictly to verified stablecoins (default true).",
                    "default": True,
                },
                "rpc_url": {
                    "type": "string",
                    "description": "Optional custom Solana JSON-RPC endpoint URL.",
                },
            },
            "required": ["wallet"],
        },
    },
    {
        "name": "solana_reconcile_wallet",
        "description": (
            "Generate a read-only stablecoin & Token-2022 treasury reconciliation report "
            "separating inflows/outflows, base fees, priority fees, and Jito MEV tips."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "wallet": {"type": "string", "description": "Solana base58 public wallet address"},
                "limit": {
                    "type": "integer",
                    "description": "Max recent signatures to analyze (default 25, max 200).",
                    "default": 25,
                },
                "since_date": {
                    "type": "string",
                    "description": "Optional ISO start date filter (YYYY-MM-DD).",
                },
                "until_date": {
                    "type": "string",
                    "description": "Optional ISO end date filter (YYYY-MM-DD).",
                },
                "stablecoins_only": {
                    "type": "boolean",
                    "description": "Include only stablecoin + fee burn lines (default true).",
                    "default": True,
                },
                "format": {
                    "type": "string",
                    "enum": ["json", "markdown"],
                    "default": "json",
                },
                "rpc_url": {"type": "string", "description": "Optional custom Solana RPC URL."},
            },
            "required": ["wallet"],
        },
    },
    {
        "name": "solana_explain_transaction",
        "description": (
            "Forensic breakdown of any single Solana transaction signature: SPL & Token-2022 "
            "transfers, Token-2022 transfer fees, base fee vs priority fee, Jito tip, and SPL memos."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "signature": {"type": "string", "description": "Solana transaction signature"},
                "wallet": {
                    "type": "string",
                    "description": "Optional wallet perspective for signed inflow/outflow deltas.",
                },
                "rpc_url": {"type": "string", "description": "Optional custom Solana RPC URL."},
            },
            "required": ["signature"],
        },
    },
]


async def dispatch_mcp_tool(name: str, arguments: dict[str, Any]) -> str:
    rpc_url = str(arguments.get("rpc_url") or DEFAULT_MAINNET_RPC)
    async with SolanaReadOnlyClient(rpc_url=rpc_url) as client:
        if name == "solana_stablecoin_balances":
            wallet = str(arguments["wallet"]).strip()
            stable_only = bool(arguments.get("stablecoins_only", True))
            sol_bal, tok_accts = await asyncio.gather(
                client.get_sol_balance(wallet),
                client.get_all_token_accounts(wallet),
            )
            snap = summarize_balances(wallet, sol_bal, tok_accts, stablecoins_only=stable_only)
            return json.dumps(snap, ensure_ascii=False, indent=2)

        if name == "solana_reconcile_wallet":
            wallet = str(arguments["wallet"]).strip()
            limit = min(max(int(arguments.get("limit", 25)), 1), 200)
            stable_only = bool(arguments.get("stablecoins_only", True))
            sol_bal, tok_accts, sigs = await asyncio.gather(
                client.get_sol_balance(wallet),
                client.get_all_token_accounts(wallet),
                client.get_signatures(wallet, limit=limit),
            )
            snap = summarize_balances(wallet, sol_bal, tok_accts, stablecoins_only=stable_only)
            tx_pairs = await client.get_transactions_batch([s["signature"] for s in sigs if s.get("signature")])
            report = build_reconciliation_report(
                wallet,
                snap,
                tx_pairs,
                since_date=arguments.get("since_date"),
                until_date=arguments.get("until_date"),
                stablecoins_only=stable_only,
            )
            if arguments.get("format") == "markdown":
                return export_markdown(report)
            return json.dumps(report, ensure_ascii=False, indent=2)

        if name == "solana_explain_transaction":
            sig = str(arguments["signature"]).strip()
            wallet = arguments.get("wallet")
            tx = await client.get_transaction(sig)
            if not tx:
                return json.dumps({"error": f"Transaction not found: {sig}"})
            lines = parse_transaction_entry(sig, tx, wallet=wallet, stablecoins_only=False)
            return json.dumps({"signature": sig, "entries": lines}, ensure_ascii=False, indent=2)

    raise ValueError(f"Unknown MCP tool: {name}")


async def handle_jsonrpc_message(msg: dict[str, Any]) -> dict[str, Any] | None:
    """Process one JSON-RPC 2.0 MCP request; return response dict or None for notifications."""
    req_id = msg.get("id")
    method = msg.get("method")
    params = msg.get("params") or {}

    if method == "notifications/initialized":
        return None

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "sol-stable-ledger", "version": __version__},
            },
        }

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": MCP_TOOLS}}

    if method == "tools/call":
        tool_name = str(params.get("name") or "")
        arguments = params.get("arguments") or {}
        try:
            text_out = await dispatch_mcp_tool(tool_name, arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": text_out}], "isError": False},
            }
        except Exception as exc:  # noqa: BLE001
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": [{"type": "text", "text": f"Error: {exc}"}], "isError": True},
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


async def run_stdio_mcp_server() -> None:
    """Run line-delimited JSON-RPC 2.0 MCP server over stdin/stdout."""
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            continue
        response = await handle_jsonrpc_message(msg)
        if response is not None:
            sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
            sys.stdout.flush()
