"""Read-only async Solana JSON-RPC client supporting SPL Token & Token-2022."""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from .registry import (
    DEFAULT_MAINNET_RPC,
    LAMPORTS_PER_SOL,
    SPL_TOKEN_PROGRAM_ID,
    TOKEN_2022_PROGRAM_ID,
)

logger = logging.getLogger(__name__)


class SolanaRpcError(RuntimeError):
    """Raised when a Solana JSON-RPC call fails after retries."""


class SolanaReadOnlyClient:
    """Strictly read-only Solana JSON-RPC 2.0 client (never holds or accepts private keys)."""

    def __init__(
        self,
        rpc_url: str = DEFAULT_MAINNET_RPC,
        *,
        timeout: float = 25.0,
        max_retries: int = 4,
        concurrency: int = 3,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.rpc_url = rpc_url or DEFAULT_MAINNET_RPC
        self.timeout = timeout
        self.max_retries = max_retries
        self.concurrency = max(1, concurrency)
        self._transport = transport
        self._req_id = 0
        self._client: httpx.AsyncClient | None = None

    async def __aenter__(self) -> "SolanaReadOnlyClient":
        self._client = httpx.AsyncClient(
            timeout=httpx.Timeout(self.timeout),
            headers={"Content-Type": "application/json", "User-Agent": "sol-stable-ledger/0.1.0"},
            transport=self._transport,
        )
        return self

    async def __aexit__(self, *_args: Any) -> None:
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def call(self, method: str, params: list[Any] | None = None) -> Any:
        if self._client is None:
            raise RuntimeError("Client must be used within an 'async with' context")
        self._req_id += 1
        payload = {"jsonrpc": "2.0", "id": self._req_id, "method": method, "params": params or []}

        last_err: Exception | None = None
        for attempt in range(1, self.max_retries + 1):
            try:
                resp = await self._client.post(self.rpc_url, json=payload)
                if resp.status_code == 429:
                    wait = min(8.0, 0.8 * (2 ** (attempt - 1)))
                    logger.warning("RPC 429 rate-limited on %s; retrying in %.1fs", method, wait)
                    await asyncio.sleep(wait)
                    continue
                resp.raise_for_status()
                body = resp.json()
                if "error" in body and body["error"] is not None:
                    raise SolanaRpcError(f"RPC error in {method}: {body['error']}")
                return body.get("result")
            except (httpx.HTTPError, ValueError, SolanaRpcError) as exc:
                last_err = exc
                if attempt < self.max_retries:
                    await asyncio.sleep(0.5 * attempt)
        raise SolanaRpcError(f"RPC call {method} failed after {self.max_retries} attempts: {last_err}")

    async def get_sol_balance(self, wallet: str) -> float:
        res = await self.call("getBalance", [wallet, {"commitment": "finalized"}])
        lamports = int((res or {}).get("value", 0))
        return round(lamports / LAMPORTS_PER_SOL, 9)

    async def get_all_token_accounts(self, wallet: str) -> list[dict[str, Any]]:
        """Fetch parsed token accounts from BOTH SPL Token and Token-2022 programs."""
        spl_res, t22_res = await asyncio.gather(
            self.call(
                "getTokenAccountsByOwner",
                [wallet, {"programId": SPL_TOKEN_PROGRAM_ID}, {"encoding": "jsonParsed"}],
            ),
            self.call(
                "getTokenAccountsByOwner",
                [wallet, {"programId": TOKEN_2022_PROGRAM_ID}, {"encoding": "jsonParsed"}],
            ),
        )

        accounts: list[dict[str, Any]] = []
        for prog_id, res in ((SPL_TOKEN_PROGRAM_ID, spl_res), (TOKEN_2022_PROGRAM_ID, t22_res)):
            for entry in (res or {}).get("value", []):
                info = (
                    entry.get("account", {})
                    .get("data", {})
                    .get("parsed", {})
                    .get("info", {})
                )
                tok_amt = info.get("tokenAmount") or {}
                ui_amt = tok_amt.get("uiAmount")
                if ui_amt is None and tok_amt.get("uiAmountString") is not None:
                    try:
                        ui_amt = float(tok_amt["uiAmountString"])
                    except ValueError:
                        ui_amt = 0.0
                accounts.append(
                    {
                        "tokenAccount": entry.get("pubkey"),
                        "mint": info.get("mint"),
                        "owner": info.get("owner"),
                        "programId": prog_id,
                        "uiAmount": float(ui_amt or 0.0),
                        "rawAmount": str(tok_amt.get("amount") or "0"),
                        "decimals": int(tok_amt.get("decimals") or 0),
                        "state": info.get("state"),
                    }
                )
        return accounts

    async def get_signatures(
        self,
        wallet: str,
        *,
        limit: int = 50,
        before: str | None = None,
    ) -> list[dict[str, Any]]:
        """Paginate getSignaturesForAddress up to requested limit."""
        collected: list[dict[str, Any]] = []
        cursor = before
        remaining = max(1, limit)
        while remaining > 0:
            batch_size = min(remaining, 1000)
            opts: dict[str, Any] = {"limit": batch_size, "commitment": "finalized"}
            if cursor:
                opts["before"] = cursor
            batch = await self.call("getSignaturesForAddress", [wallet, opts]) or []
            if not batch:
                break
            collected.extend(batch)
            remaining -= len(batch)
            if len(batch) < batch_size:
                break
            cursor = batch[-1].get("signature")
        return collected[:limit]

    async def get_transaction(self, signature: str) -> dict[str, Any] | None:
        return await self.call(
            "getTransaction",
            [
                signature,
                {
                    "encoding": "jsonParsed",
                    "maxSupportedTransactionVersion": 0,
                    "commitment": "finalized",
                },
            ],
        )

    async def get_transactions_batch(self, signatures: list[str]) -> list[tuple[str, dict[str, Any] | None]]:
        sem = asyncio.Semaphore(self.concurrency)

        async def _fetch(sig: str) -> tuple[str, dict[str, Any] | None]:
            async with sem:
                tx = await self.get_transaction(sig)
                return sig, tx

        return list(await asyncio.gather(*(_fetch(s) for s in signatures)))
