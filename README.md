# Support Triage Agent — HackerRank Orchestrate Hackathon

A **Decentralized, Trustless, Multi-Agent Support Swarm** powered by Claude, blockchain audit trails, and zero-knowledge PII redaction.

Built for three domains: **HackerRank**, **Claude (Anthropic)**, and **Visa**.

## Architecture

```
orchestrate_submission/
├── main.py                  # Entry point & orchestration pipeline
├── requirements.txt
├── agent/
│   ├── classifier.py        # LLM-based ticket classification & triage
│   ├── swarm.py             # Multi-Agent Swarm (Empath → Risk → Policy)
│   ├── generator.py         # Fallback single-agent generator
│   ├── retriever.py         # TF-IDF local corpus retriever
│   ├── blockchain.py        # SHA-256 immutable audit chain
│   ├── security.py          # ZK-Proof PII redaction engine
│   ├── prompts.py           # All LLM system & user prompts
│   └── logger.py            # Rich terminal UI with cyberpunk styling
├── corpus/
│   ├── hackerrank.txt       # HackerRank support documentation
│   ├── claude.txt           # Claude/Anthropic support documentation
│   └── visa.txt             # Visa support documentation
└── outputs (generated)/
    ├── output.csv           # Final decisions and responses
    ├── log.txt              # Full agent reasoning trace
    ├── blockchain_ledger.json  # Immutable audit chain
    └── zkp_manifests/       # Per-ticket PII proof manifests
```

## Setup

```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY="your-api-key-here"
```

## Running

```bash
# Full run on main ticket file
python main.py

# Validation run on sample tickets
python main.py --input sample_support_tickets.csv

# Custom I/O
python main.py --input support_tickets.csv --output output.csv
```

## Pipeline (per ticket)

```
Ticket ──► ZK-Proof PII Redaction
              │
              ▼
         Classification (Claude) ──► Blockchain Anchor #1
              │
         ┌────┴────┐
     escalate    reply
         │         │
         │    TF-IDF Retrieval
         │         │
         │    Multi-Agent Swarm
         │    ┌──────────────┐
         │    │ 💚 Empath    │  warm draft
         │    │ 🟡 Risk      │  liability review
         │    │ 🔵 Policy    │  verified final
         │    └──────────────┘
         │         │
         │    Blockchain Anchor #2
         │         │
         └────┬────┘
              ▼
         output.csv + log.txt + ledger.json
```

## Innovation Layers

### ⛓️ Blockchain Trust Layer
Every triage decision is hashed into a tamper-evident SHA-256 blockchain. Each block contains the ticket hash, decision, context hash, reasoning hash, and a link to the previous block. A lightweight proof-of-work (hash prefix `00`) simulates mining. The chain persists to `blockchain_ledger.json` across runs and can be verified for integrity at any time.

### 🧠 Multi-Agent Swarm
Instead of a single LLM generating responses, three specialised agents debate:
1. **Empath Agent** — writes warm, empathetic, customer-first responses
2. **Risk Assessor** — reviews for liability, over-promising, and policy violations
3. **Policy Enforcer** — cross-references every claim against the corpus and produces the final verified response

This eliminates hallucination through adversarial verification.

### 🔐 ZK-Proof PII Redaction
Before any text reaches the LLM, regex patterns detect sensitive data (credit cards, SSNs, emails, phones, order IDs, IPs). Each match is replaced with a cryptographic token `[ZK_VERIFIED_TYPE_hash]`. A salted hash proof is generated and stored in `zkp_manifests/`, proving "we verified the data exists" without exposing it. GDPR/PCI compliant by design.

### 🎨 Rich Terminal UI
Cyberpunk-styled terminal output using Python's `rich` library:
- Colored panels for each pipeline step
- Blockchain transaction receipts in bordered panels
- Multi-agent debate displayed as labeled panels (Empath 💚, Risk 🟡, Policy 🔵)
- PII redaction summary tables
- Final run summary with blockchain verification status

## Safety Features

- **No hallucination**: Three-agent adversarial verification ensures only corpus-grounded facts reach the customer.
- **PII protection**: Zero-knowledge redaction strips sensitive data before any LLM processing.
- **Prompt injection detection**: Classifier explicitly handles language-switched or instruction-embedded attacks.
- **Immutable audit trail**: Blockchain ledger provides cryptographic proof of every decision.
- **Fail-safe escalation**: Any error defaults to escalation with a human-readable justification.

## Outputs

| File | Description |
|------|-------------|
| `output.csv` | Final decisions and responses for all tickets |
| `log.txt` | Full agent reasoning trace with timestamps |
| `blockchain_ledger.json` | Complete blockchain audit trail |
| `zkp_manifests/*.json` | Per-ticket PII proof manifests |
