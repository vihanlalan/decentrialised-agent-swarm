
import hashlib
import json
import os
import time
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Block:
    index: int
    timestamp: str
    ticket_hash: str
    decision: str
    context_hash: str
    reasoning_hash: str
    prev_hash: str
    nonce: int
    block_hash: str


class AgentBlockchain:
    """In-memory blockchain with JSON persistence."""

    DIFFICULTY = 2  # hash must start with this many zeros

    def __init__(self, ledger_path: str = "blockchain_ledger.json"):
        self.ledger_path = ledger_path
        self.chain: list[Block] = []
        self._load_or_genesis()


    def _load_or_genesis(self) -> None:
        """Load existing ledger or create genesis block."""
        if os.path.exists(self.ledger_path):
            try:
                with open(self.ledger_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.chain = [Block(**b) for b in data]
                if self.chain:
                    return
            except (json.JSONDecodeError, TypeError, KeyError):
                pass  # corrupted file — start fresh

        genesis = self._create_block(
            ticket_hash="0" * 64,
            decision="genesis",
            context_hash="0" * 64,
            reasoning_hash="0" * 64,
            prev_hash="0" * 64,
        )
        self.chain.append(genesis)
        self._save()

    def _save(self) -> None:
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            json.dump([asdict(b) for b in self.chain], f, indent=2)


    @staticmethod
    def _sha256(text: str) -> str:
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    def _create_block(
        self,
        ticket_hash: str,
        decision: str,
        context_hash: str,
        reasoning_hash: str,
        prev_hash: str,
    ) -> Block:
        prefix = "0" * self.DIFFICULTY
        nonce = 0
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

        while True:
            raw = f"{len(self.chain)}{ts}{ticket_hash}{decision}{context_hash}{reasoning_hash}{prev_hash}{nonce}"
            block_hash = self._sha256(raw)
            if block_hash.startswith(prefix):
                return Block(
                    index=len(self.chain),
                    timestamp=ts,
                    ticket_hash=ticket_hash,
                    decision=decision,
                    context_hash=context_hash,
                    reasoning_hash=reasoning_hash,
                    prev_hash=prev_hash,
                    nonce=nonce,
                    block_hash=block_hash,
                )
            nonce += 1


    def mine_block(
        self,
        ticket_data: str,
        decision: str,
        context: str,
        reasoning: str,
    ) -> Block:
        """Hash inputs, mine a new block, append to chain, persist."""
        ticket_hash = self._sha256(ticket_data)
        context_hash = self._sha256(context)
        reasoning_hash = self._sha256(reasoning)
        prev_hash = self.chain[-1].block_hash

        block = self._create_block(
            ticket_hash=ticket_hash,
            decision=decision,
            context_hash=context_hash,
            reasoning_hash=reasoning_hash,
            prev_hash=prev_hash,
        )
        self.chain.append(block)
        self._save()
        return block

    def verify_chain(self) -> tuple[bool, Optional[str]]:
        """
        Walk the chain and verify every hash link.
        Returns (is_valid, error_message | None).
        """
        prefix = "0" * self.DIFFICULTY

        for i in range(1, len(self.chain)):
            curr = self.chain[i]
            prev = self.chain[i - 1]

            if curr.prev_hash != prev.block_hash:
                return False, f"Block {i} prev_hash mismatch (expected {prev.block_hash[:16]}…)"

            raw = (
                f"{curr.index}{curr.timestamp}{curr.ticket_hash}"
                f"{curr.decision}{curr.context_hash}{curr.reasoning_hash}"
                f"{curr.prev_hash}{curr.nonce}"
            )
            recomputed = self._sha256(raw)
            if recomputed != curr.block_hash:
                return False, f"Block {i} hash tampered (got {recomputed[:16]}…, stored {curr.block_hash[:16]}…)"

            if not curr.block_hash.startswith(prefix):
                return False, f"Block {i} does not meet difficulty requirement"

        return True, None

    def get_receipt(self, block: Block) -> dict:
        """Return a human-friendly receipt dict for logging."""
        return {
            "block_index": block.index,
            "timestamp": block.timestamp,
            "ticket_hash": block.ticket_hash[:16] + "…",
            "decision": block.decision,
            "block_hash": block.block_hash[:16] + "…",
            "prev_hash": block.prev_hash[:16] + "…",
            "nonce": block.nonce,
            "chain_length": len(self.chain),
        }

    def export_ledger(self, path: Optional[str] = None) -> str:
        """Export the full chain to a JSON file. Returns the path."""
        target = path or self.ledger_path
        with open(target, "w", encoding="utf-8") as f:
            json.dump([asdict(b) for b in self.chain], f, indent=2)
        return target
