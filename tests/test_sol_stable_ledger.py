"""Comprehensive unit, reconciler, exporter, RPC mock, and MCP tests for sol-stable-ledger."""

from __future__ import annotations

import asyncio
import json

import httpx

from sol_stable_ledger.exporters import (
    export_generic_csv,
    export_markdown,
    export_quickbooks_csv,
    export_xero_csv,
)
from sol_stable_ledger.mcp_server import handle_jsonrpc_message
from sol_stable_ledger.reconciler import (
    build_reconciliation_report,
    parse_transaction_entry,
    summarize_balances,
)
from sol_stable_ledger.registry import (
    JITO_TIP_ACCOUNTS,
    SPL_TOKEN_PROGRAM_ID,
    TOKEN_2022_PROGRAM_ID,
)
from sol_stable_ledger.rpc import SolanaReadOnlyClient

WALLET = "H9xh6FcRpxiXk1kRBMrGPmMrCxbJMV8JeCrnUDCLo5XG"
USDG_MINT = "2u1tszSeqZ3qBWF3uNGPFc8TzMk2tdiwknnRMWGWjGWH"
USDC_MINT = "EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"
PYUSD_MINT = "2b1kV6DkPAnxd5ixfnxCpjxmKwqjjaYmCZfHsFu24GXo"
EURC_MINT = "HzwqbKZw8HxMN6bF2yFZNrht3c2iXXzpKcFu7uBEDKtr"


def test_summarize_balances_merges_spl_and_token2022() -> None:
    token_accts = [
        {"mint": USDG_MINT, "programId": TOKEN_2022_PROGRAM_ID, "uiAmount": 1500.25},
        {"mint": USDC_MINT, "programId": SPL_TOKEN_PROGRAM_ID, "uiAmount": 500.75},
        {"mint": PYUSD_MINT, "programId": TOKEN_2022_PROGRAM_ID, "uiAmount": 250.0},
        {"mint": EURC_MINT, "programId": SPL_TOKEN_PROGRAM_ID, "uiAmount": 100.0},
        {
            "mint": "UnknownMint11111111111111111111111111111111",
            "programId": SPL_TOKEN_PROGRAM_ID,
            "uiAmount": 999.0,
        },
    ]
    snap = summarize_balances(WALLET, 1.25, token_accts, stablecoins_only=True)
    assert snap["solBalance"] == 1.25
    assert snap["totalUsdStablecoins"] == 2251.0
    assert snap["totalEurStablecoins"] == 100.0
    assert len(snap["holdings"]) == 4
    usdg_row = [h for h in snap["holdings"] if h["symbol"] == "USDG"][0]
    assert usdg_row["tokenProgram"] == "Token-2022"


def test_parse_tx_usdg_token2022_priority_fee_jito_tip_and_memo() -> None:
    jito_tip_acct = next(iter(JITO_TIP_ACCOUNTS))
    tx = {
        "slot": 320000001,
        "blockTime": 1798470000,
        "transaction": {
            "signatures": ["5abcSigTest111111111111111111111111111111111111111111"],
            "message": {
                "accountKeys": [
                    {"pubkey": WALLET, "signer": True, "writable": True},
                    {"pubkey": jito_tip_acct, "signer": False, "writable": True},
                ],
                "instructions": [
                    {
                        "program": "spl-token",
                        "programId": TOKEN_2022_PROGRAM_ID,
                        "parsed": {
                            "type": "transferCheckedWithFee",
                            "info": {
                                "mint": USDG_MINT,
                                "authority": "GrantTreasury111111111111111111111111111111",
                                "source": "SrcATA111",
                                "destination": "DstATA111",
                                "feeAmount": {"uiAmountString": "0.00"},
                            },
                        },
                    },
                    {
                        "program": "system",
                        "parsed": {
                            "type": "transfer",
                            "info": {
                                "source": WALLET,
                                "destination": jito_tip_acct,
                                "lamports": 100000,
                            },
                        },
                    },
                    {
                        "program": "spl-memo",
                        "programId": "MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr",
                        "parsed": "INV-2026-001 Solana Foundation Grant M1",
                    },
                ],
            },
        },
        "meta": {
            "err": None,
            "fee": 25000,  # 5000 base + 20000 priority
            "preBalances": [1_000_000_000, 0],
            "postBalances": [999_875_000, 100_000],
            "preTokenBalances": [
                {
                    "owner": WALLET,
                    "mint": USDG_MINT,
                    "programId": TOKEN_2022_PROGRAM_ID,
                    "uiTokenAmount": {"uiAmountString": "0"},
                }
            ],
            "postTokenBalances": [
                {
                    "owner": WALLET,
                    "mint": USDG_MINT,
                    "programId": TOKEN_2022_PROGRAM_ID,
                    "uiTokenAmount": {"uiAmountString": "2000.00"},
                }
            ],
        },
    }

    lines = parse_transaction_entry("5abcSigTest111111111111111111111111111111111111111111", tx, wallet=WALLET)
    assert len(lines) == 1
    row = lines[0]
    assert row["asset"] == "USDG"
    assert row["tokenProgram"] == "Token-2022"
    assert row["direction"] == "INFLOW"
    assert row["amount"] == 2000.0
    assert row["solBaseFee"] == 0.000005
    assert row["solPriorityFee"] == 0.00002
    assert row["jitoTipSol"] == 0.0001
    assert row["memo"] == "INV-2026-001 Solana Foundation Grant M1"
    assert row["counterparty"] == "GrantTreasury111111111111111111111111111111"

    bal_snap = summarize_balances(
        WALLET, 0.999875, [{"mint": USDG_MINT, "programId": TOKEN_2022_PROGRAM_ID, "uiAmount": 2000.0}]
    )
    report = build_reconciliation_report(
        WALLET, bal_snap, [("5abcSigTest111111111111111111111111111111111111111111", tx)]
    )
    assert report["periodSummary"]["feesSol"]["baseFees"] == 0.000005
    assert report["periodSummary"]["feesSol"]["priorityFees"] == 0.00002
    assert report["periodSummary"]["feesSol"]["jitoTips"] == 0.0001
    assert report["periodSummary"]["flowsByAsset"][0]["netFlow"] == 2000.0

    # Verify all 4 exporters render cleanly
    assert "USDG" in export_generic_csv(report)
    assert "*Date,*Amount,Payee,Description,Reference,Check Number" in export_xero_csv(report)
    assert "Date,Description,Amount" in export_quickbooks_csv(report)
    md = export_markdown(report)
    assert "Solana Stablecoin Treasury Reconciliation Report" in md
    assert "Token-2022" in md


def test_failed_tx_fee_burn_captured() -> None:
    failed_tx = {
        "slot": 320000099,
        "blockTime": 1798471000,
        "transaction": {
            "signatures": ["FailedSig999"],
            "message": {"accountKeys": [WALLET], "instructions": []},
        },
        "meta": {
            "err": {"InstructionError": [0, "InsufficientFunds"]},
            "fee": 55000,
            "preBalances": [1_000_000_000],
            "postBalances": [999_945_000],
            "preTokenBalances": [],
            "postTokenBalances": [],
        },
    }
    lines = parse_transaction_entry("FailedSig999", failed_tx, wallet=WALLET, stablecoins_only=True)
    assert len(lines) == 1
    assert lines[0]["status"] == "FAILED"
    assert lines[0]["direction"] == "FEE_BURN"
    assert lines[0]["solBaseFee"] == 0.000005
    assert lines[0]["solPriorityFee"] == 0.00005


def test_async_rpc_client_queries_both_spl_and_token2022() -> None:
    calls: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        calls.append(body)
        method = body["method"]
        if method == "getBalance":
            return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": {"value": 500_000_000}})
        if method == "getTokenAccountsByOwner":
            prog = body["params"][1]["programId"]
            mint = USDG_MINT if prog == TOKEN_2022_PROGRAM_ID else USDC_MINT
            return httpx.Response(
                200,
                json={
                    "jsonrpc": "2.0",
                    "id": body["id"],
                    "result": {
                        "value": [
                            {
                                "pubkey": f"ATA_{mint[:4]}",
                                "account": {
                                    "data": {
                                        "parsed": {
                                            "info": {
                                                "mint": mint,
                                                "owner": WALLET,
                                                "tokenAmount": {
                                                    "uiAmount": 100.0,
                                                    "amount": "100000000",
                                                    "decimals": 6,
                                                },
                                            }
                                        }
                                    }
                                },
                            }
                        ]
                    },
                },
            )
        return httpx.Response(200, json={"jsonrpc": "2.0", "id": body["id"], "result": []})

    async def _run() -> tuple[float, list[dict]]:
        async with SolanaReadOnlyClient(transport=httpx.MockTransport(handler)) as client:
            bal = await client.get_sol_balance(WALLET)
            accts = await client.get_all_token_accounts(WALLET)
            return bal, accts

    sol, accts = asyncio.run(_run())
    assert sol == 0.5
    assert len(accts) == 2
    assert {a["programId"] for a in accts} == {SPL_TOKEN_PROGRAM_ID, TOKEN_2022_PROGRAM_ID}


def test_mcp_protocol_initialize_and_list_tools() -> None:
    init_res = asyncio.run(handle_jsonrpc_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"}))
    assert init_res is not None
    assert init_res["result"]["serverInfo"]["name"] == "sol-stable-ledger"

    list_res = asyncio.run(handle_jsonrpc_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}))
    assert list_res is not None
    tool_names = [t["name"] for t in list_res["result"]["tools"]]
    assert "solana_stablecoin_balances" in tool_names
    assert "solana_reconcile_wallet" in tool_names
    assert "solana_explain_transaction" in tool_names


def test_outgoing_payee_in_xero() -> None:
    import csv
    import io

    def balance(index: int, owner: str, amount: str) -> dict:
        return {"accountIndex": index, "owner": owner, "mint": USDC_MINT, "uiTokenAmount": {"uiAmountString": amount}}

    def send(dst: str) -> dict:
        info = {"authority": WALLET, "source": "SourceATA", "destination": dst, "mint": USDC_MINT}
        return {"programId": SPL_TOKEN_PROGRAM_ID, "parsed": {"type": "transferChecked", "info": info}}

    # A sponsor paid the network fee. The source token account belongs to the sender.
    msg = {"accountKeys": ["Sponsor", WALLET, "SourceATA", "DestATA", "OtherATA"], "instructions": [send("DestATA")]}
    meta = {
        "err": None,
        "fee": 10001,
        "preTokenBalances": [balance(2, WALLET, "0.05"), balance(3, "Shop", "0.696512")],
        "postTokenBalances": [balance(2, WALLET, "0"), balance(3, "Shop", "0.746512")],
    }
    tx = {"transaction": {"message": msg, "signatures": ["sponsorSig", "buyerSig"]}, "meta": meta}
    row, = parse_transaction_entry("sponsorSig", tx, wallet=WALLET)
    assert (row["amount"], row["solBaseFee"], row["solPriorityFee"]) == (-0.05, 0, 0)
    assert row["counterparty"] == "Shop"
    assert list(csv.reader(io.StringIO(export_xero_csv({"journal": [row]}))))[1][2] == "Shop"

    # An unknown or split destination cannot be attributed to a single payee.
    msg["instructions"].append(send("OtherATA"))
    assert parse_transaction_entry("sponsorSig", tx, wallet=WALLET)[0]["counterparty"] is None
    meta["postTokenBalances"] = [balance(2, WALLET, "0"), balance(3, "Shop", "0.72"), balance(4, "Other", "0.026512")]
    assert parse_transaction_entry("sponsorSig", tx, wallet=WALLET)[0]["counterparty"] is None
