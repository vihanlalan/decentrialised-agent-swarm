
import argparse
import os
import sys
import time
import pandas as pd
from dotenv import load_dotenv
from groq import Groq

from agent.logger import (
    init_log,
    log_ticket_start,
    log_step,
    log_retrieval,
    log_decision,
    log_response_preview,
    log_ticket_end,
    log_summary,
    log_error,
    log_blockchain_receipt,
    log_swarm_debate,
    log_zkp_redaction,
)
from agent.classifier import classify_ticket
from agent.retriever import CorpusRetriever
from agent.generator import generate_response
from agent.swarm import run_swarm
from agent.blockchain import AgentBlockchain
from agent.security import ZKProofEngine
from agent.prompts import ESCALATION_RESPONSE



DEFAULT_INPUT = "support_tickets.csv"
DEFAULT_OUTPUT = "output.csv"

OUTPUT_COLUMNS = [
    "issue",
    "subject",
    "company",
    "response",
    "product_area",
    "status",
    "request_type",
    "justification",
]



def safe_str(val) -> str:
    """Return stripped string or empty string for NaN/None."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return ""
    return str(val).strip()


def load_tickets(path: str) -> pd.DataFrame:
    """Load the CSV, normalise column names to lowercase."""
    df = pd.read_csv(path)
    df.columns = [c.strip().lower() for c in df.columns]
    return df



def process_ticket(
    row: pd.Series,
    client: Groq,
    retriever: CorpusRetriever,
    blockchain: AgentBlockchain,
    zkp_engine: ZKProofEngine,
    ticket_num: int,
) -> dict:
    """
    Process a single ticket row through the full upgraded pipeline.
    Returns a dict matching OUTPUT_COLUMNS.
    """
    issue   = safe_str(row.get("issue"))
    subject = safe_str(row.get("subject"))
    company = safe_str(row.get("company"))
    ticket_id = f"ticket_{ticket_num:03d}"

    log_step("redact", "Scanning ticket for PII…")
    redacted_issue, proof_manifest = zkp_engine.redact_and_prove(issue, ticket_id=ticket_id)
    redacted_subject, _ = zkp_engine.redact_and_prove(subject, ticket_id=f"{ticket_id}_subj")
    zkp_receipt = ZKProofEngine.generate_zkp_receipt(proof_manifest)
    log_zkp_redaction(zkp_receipt)

    log_step("classify", f"Sending redacted ticket to classifier. Declared company: '{company}'")
    clf = classify_ticket(client, redacted_issue, redacted_subject, company)

    log_step(
        "route",
        f"Company={clf.company} | Area={clf.product_area} | "
        f"RequestType={clf.request_type} | Summary: {clf.issue_summary}",
    )
    log_decision(clf.decision, clf.justification)

    log_step("blockchain", "Mining classification block…")
    block = blockchain.mine_block(
        ticket_data=f"{redacted_subject}|{redacted_issue}",
        decision=clf.decision,
        context="classification",
        reasoning=clf.justification,
    )
    log_blockchain_receipt(blockchain.get_receipt(block))

    if clf.decision == "escalate":
        status   = "Escalated"
        response = ESCALATION_RESPONSE
        log_ticket_end(status)
        return {
            "issue":        issue,
            "subject":      subject,
            "company":      clf.company,
            "response":     response,
            "product_area": clf.product_area,
            "status":       status,
            "request_type": clf.request_type,
            "justification": clf.justification,
        }

    query = f"{redacted_subject} {redacted_issue}".strip()
    log_step("retrieve", f"Querying corpus for company='{clf.company}', query length={len(query)}")
    chunks = retriever.retrieve(query=query, company=clf.company, top_k=4)
    log_retrieval(chunks)

    log_step("swarm", "Initiating 3-agent debate: Empath → Risk → Policy…")
    swarm_result = run_swarm(client, redacted_issue, chunks)
    log_swarm_debate(swarm_result)
    response = swarm_result.final_response
    log_response_preview(response)

    log_step("blockchain", "Mining response block…")
    block = blockchain.mine_block(
        ticket_data=f"{redacted_subject}|{redacted_issue}",
        decision="reply",
        context=str(chunks[:2])[:500],
        reasoning=response[:300],
    )
    log_blockchain_receipt(blockchain.get_receipt(block))

    status = "Replied"
    log_ticket_end(status)

    return {
        "issue":        issue,
        "subject":      subject,
        "company":      clf.company,
        "response":     response,
        "product_area": clf.product_area,
        "status":       status,
        "request_type": clf.request_type,
        "justification": clf.justification,
    }



def main():
    parser = argparse.ArgumentParser(description="Support Triage Agent — Orchestrate Hackathon")
    parser.add_argument("--input",  default=DEFAULT_INPUT,  help="Path to input tickets CSV")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="Path to output CSV")
    args = parser.parse_args()

    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    load_dotenv()
    init_log()

    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        print("[ERROR] GROQ_API_KEY environment variable not set.")
        sys.exit(1)

    client = Groq(api_key=api_key)

    blockchain = AgentBlockchain(ledger_path="blockchain_ledger.json")
    log_step("blockchain", f"Blockchain initialized — {len(blockchain.chain)} block(s) in ledger")

    zkp_engine = ZKProofEngine(manifest_dir="zkp_manifests")
    log_step("redact", "ZK-Proof PII redaction engine initialized")

    log_step("retrieve", "Loading local support corpus…")
    try:
        retriever = CorpusRetriever()
        log_step("retrieve", f"Corpus loaded: {len(retriever.chunks)} chunks indexed")
    except Exception as e:
        log_error(f"Failed to load corpus: {e}")
        sys.exit(1)

    if not os.path.exists(args.input):
        log_error(f"Input file not found: {args.input}")
        sys.exit(1)

    log_step("classify", f"Loading tickets from: {args.input}")
    df = load_tickets(args.input)
    total = len(df)
    log_step("classify", f"{total} ticket(s) to process")

    results = []
    replied_count   = 0
    escalated_count = 0

    for idx, row in df.iterrows():
        ticket_num = idx + 1
        log_ticket_start(
            ticket_num,
            total,
            subject=safe_str(row.get("subject")),
            company=safe_str(row.get("company")),
        )
        try:
            result = process_ticket(
                row, client, retriever, blockchain, zkp_engine, ticket_num
            )
        except Exception as e:
            log_error(f"Unhandled error on ticket {ticket_num}: {e}")
            result = {
                "issue":        safe_str(row.get("issue")),
                "subject":      safe_str(row.get("subject")),
                "company":      safe_str(row.get("company")),
                "response":     ESCALATION_RESPONSE,
                "product_area": "error",
                "status":       "Escalated",
                "request_type": "error",
                "justification": f"Unhandled processing error: {str(e)[:100]}",
            }

        results.append(result)
        if result["status"] == "Replied":
            replied_count += 1
        else:
            escalated_count += 1

        if ticket_num < total:
            time.sleep(5)

    out_df = pd.DataFrame(results, columns=OUTPUT_COLUMNS)
    out_df.to_csv(args.output, index=False)

    chain_valid, chain_error = blockchain.verify_chain()
    if chain_error:
        log_error(f"Blockchain verification failed: {chain_error}")
    blockchain.export_ledger("blockchain_ledger.json")

    log_summary(
        total,
        replied_count,
        escalated_count,
        chain_valid=chain_valid,
        chain_length=len(blockchain.chain),
    )

    log_step("blockchain", f"Ledger exported to: blockchain_ledger.json")
    log_step("redact", f"ZKP manifests saved to: zkp_manifests/")
    log_step("classify", f"Output written to: {args.output}")
    log_step("classify", f"Log written to: {LOG_FILE}")


LOG_FILE = "log.txt"

if __name__ == "__main__":
    main()
