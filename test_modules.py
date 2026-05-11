import os
import sys
import shutil

from agent.blockchain import AgentBlockchain

LEDGER = "test_ledger.json"
if os.path.exists(LEDGER):
    os.remove(LEDGER)

bc = AgentBlockchain(ledger_path=LEDGER)
print(f"Genesis block: {bc.chain[0].block_hash[:20]}...")

for i in range(3):
    block = bc.mine_block(
        ticket_data=f"Test ticket {i}",
        decision="reply",
        context=f"Some context {i}",
        reasoning=f"Because {i}",
    )
    receipt = bc.get_receipt(block)
    print(f"  Block {receipt['block_index']}: {receipt['block_hash']} nonce={receipt['nonce']}")

valid, err = bc.verify_chain()
assert valid, f"Chain invalid: {err}"
print(f"Chain valid: {valid}")

bc2 = AgentBlockchain(ledger_path=LEDGER)
assert len(bc2.chain) == 4, f"Expected 4 blocks, got {len(bc2.chain)}"
valid2, _ = bc2.verify_chain()
assert valid2, "Reloaded chain invalid"
print(f"Persistence OK — reloaded {len(bc2.chain)} blocks")

os.remove(LEDGER)
print("[PASS] Blockchain tests PASSED\n")

from agent.security import ZKProofEngine

MANIFEST_DIR = "test_zkp_manifests"
zkp = ZKProofEngine(manifest_dir=MANIFEST_DIR)

test_text = (
    "My email is john.doe@example.com and my card number is "
    "4111 1111 1111 1111. My SSN is 123-45-6789. "
    "Order ID: cs_live_abc123xyz"
)

redacted, manifest = zkp.redact_and_prove(test_text, ticket_id="test_001")

print(f"Original: {test_text[:80]}...")
print(f"Redacted: {redacted[:80]}...")
print(f"PII items found: {manifest.redaction_count}")
print(f"Types: {[p.pii_type for p in manifest.proofs]}")

assert "john.doe@example.com" not in redacted, "Email leaked!"
assert "4111" not in redacted, "Credit card leaked!"
assert "123-45-6789" not in redacted, "SSN leaked!"
assert "cs_live_abc123xyz" not in redacted, "Order ID leaked!"

for proof in manifest.proofs:
    assert proof.token in redacted, f"Token {proof.token} not in redacted text"

assert zkp.verify_proof(manifest), "Proof manifest integrity check failed"

receipt = ZKProofEngine.generate_zkp_receipt(manifest)
print(f"Receipt: {receipt}")

shutil.rmtree(MANIFEST_DIR, ignore_errors=True)
print("[PASS] ZK-Proof tests PASSED\n")

from agent.retriever import CorpusRetriever

retriever = CorpusRetriever()
print(f"Corpus chunks loaded: {len(retriever.chunks)}")
assert len(retriever.chunks) > 0, "No corpus chunks loaded"

results = retriever.retrieve("how to delete my account", company="HackerRank", top_k=2)
print(f"Retrieval for 'delete account': {len(results)} chunk(s)")
assert len(results) > 0, "No retrieval results"
print(f"  Top chunk: {results[0][:80]}...")

print("[PASS] Retriever tests PASSED\n")

print("=" * 60)
print("ALL UNIT TESTS PASSED")
print("=" * 60)
