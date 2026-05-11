
import os
import sys
from datetime import datetime
from io import TextIOWrapper

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.columns import Columns
from rich import box

if sys.platform == "win32":
    sys.stdout = TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

LOG_FILE = "log.txt"
console = Console(force_terminal=True)


def _ts() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _write_file(line: str) -> None:
    """Append line to log.txt (plain text)."""
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def init_log() -> None:
    """Clear/create log file and write header."""
    if os.path.exists(LOG_FILE):
        os.remove(LOG_FILE)

    header = (
        "=" * 80 + "\n"
        "  HACKATHON ORCHESTRATE — Decentralized Multi-Agent Support Swarm\n"
        f"  Started: {_ts()}\n"
        "=" * 80 + "\n"
    )
    _write_file(header)

    console.print()
    console.print(
        Panel(
            "[bold bright_cyan]⚡ HACKATHON ORCHESTRATE[/]\n"
            "[dim]Decentralized Multi-Agent Support Swarm[/]\n\n"
            f"[bright_green]▶ Started:[/] {_ts()}",
            border_style="bright_cyan",
            box=box.DOUBLE_EDGE,
            padding=(1, 4),
        )
    )
    console.print()


def log_ticket_start(idx: int, total: int, subject: str, company: str) -> None:
    _write_file(f"\n{'─' * 80}")
    _write_file(f"[{_ts()}] TICKET {idx}/{total}")
    _write_file(f"  Subject : {subject or '(none)'}")
    _write_file(f"  Company : {company or '(none)'}")
    _write_file(f"{'─' * 80}")

    console.print()
    console.print(
        Panel(
            f"[bold white]TICKET {idx}/{total}[/]\n"
            f"[bright_yellow]Subject:[/] {subject or '(none)'}\n"
            f"[bright_yellow]Company:[/] {company or '(none)'}",
            title=f"[bold bright_magenta]📋 Ticket {idx}[/]",
            border_style="bright_magenta",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def log_step(step: str, detail: str) -> None:
    _write_file(f"[{_ts()}] [{step.upper()}] {detail}")

    step_colors = {
        "classify":  "bright_cyan",
        "route":     "bright_blue",
        "retrieve":  "bright_yellow",
        "generate":  "bright_green",
        "redact":    "bright_red",
        "blockchain": "bright_green",
        "swarm":     "bright_magenta",
    }
    color = step_colors.get(step.lower(), "white")
    console.print(f"  [{color}]⬤ [{step.upper()}][/{color}] {detail}")


def log_retrieval(chunks: list[str]) -> None:
    _write_file(f"[{_ts()}] [RETRIEVAL] Found {len(chunks)} relevant chunk(s):")
    for i, c in enumerate(chunks, 1):
        preview = c[:120].replace("\n", " ").strip()
        _write_file(f"  [{i}] {preview}...")

    console.print(f"  [bright_yellow]⬤ [RETRIEVAL][/bright_yellow] Found {len(chunks)} chunk(s)")
    for i, c in enumerate(chunks, 1):
        preview = c[:100].replace("\n", " ").strip()
        console.print(f"    [dim]┃ [{i}] {preview}…[/dim]")


def log_decision(decision: str, justification: str) -> None:
    _write_file(f"[{_ts()}] [DECISION] ► {decision.upper()}")
    _write_file(f"  Reason: {justification}")

    if decision.lower() == "escalate":
        style = "bold bright_red"
        icon = "🚨"
    else:
        style = "bold bright_green"
        icon = "✅"

    console.print(
        Panel(
            f"[{style}]{icon} {decision.upper()}[/{style}]\n"
            f"[dim]{justification}[/dim]",
            title="[bold]Decision[/]",
            border_style="bright_yellow",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def log_response_preview(response: str) -> None:
    preview = response[:200].replace("\n", " ").strip()
    _write_file(f"[{_ts()}] [RESPONSE] {preview}{'...' if len(response) > 200 else ''}")

    console.print(
        Panel(
            f"[white]{preview}{'…' if len(response) > 200 else ''}[/white]",
            title="[bold bright_green]💬 Response Preview[/]",
            border_style="green",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )


def log_ticket_end(status: str) -> None:
    _write_file(f"[{_ts()}] [DONE] Status → {status}")

    if status == "Escalated":
        console.print(f"  [bold bright_red]◼ Status → {status}[/]")
    else:
        console.print(f"  [bold bright_green]◼ Status → {status}[/]")



def log_blockchain_receipt(receipt: dict) -> None:
    """Display a blockchain transaction receipt in a cyberpunk panel."""
    _write_file(f"[{_ts()}] [BLOCKCHAIN] Block #{receipt['block_index']} mined")
    _write_file(f"  Hash   : {receipt['block_hash']}")
    _write_file(f"  Nonce  : {receipt['nonce']}")
    _write_file(f"  Chain  : {receipt['chain_length']} blocks")

    table = Table(
        show_header=False,
        box=box.SIMPLE,
        padding=(0, 1),
        show_edge=False,
    )
    table.add_column("Key", style="bright_cyan", width=14)
    table.add_column("Value", style="bright_green")

    table.add_row("Block #", str(receipt["block_index"]))
    table.add_row("Timestamp", receipt["timestamp"])
    table.add_row("Decision", receipt["decision"])
    table.add_row("Block Hash", receipt["block_hash"])
    table.add_row("Prev Hash", receipt["prev_hash"])
    table.add_row("Nonce", str(receipt["nonce"]))
    table.add_row("Chain Len", str(receipt["chain_length"]))

    console.print(
        Panel(
            table,
            title="[bold bright_green]⛓️  Blockchain Receipt[/]",
            border_style="bright_green",
            box=box.DOUBLE_EDGE,
            padding=(0, 1),
        )
    )



def log_swarm_debate(swarm_result) -> None:
    """Display the multi-agent debate in labeled panels."""
    _write_file(f"[{_ts()}] [SWARM] Multi-Agent Debate ({swarm_result.agents_used} agents)")
    _write_file(f"  [EMPATH]  {swarm_result.empath_draft[:150]}...")
    _write_file(f"  [RISK]    {swarm_result.risk_review[:150]}...")
    _write_file(f"  [POLICY]  {swarm_result.policy_final[:150]}...")

    empath_preview = swarm_result.empath_draft[:250]
    console.print(
        Panel(
            f"[white]{empath_preview}{'…' if len(swarm_result.empath_draft) > 250 else ''}[/]",
            title="[bold green]💚 Empath Agent[/]",
            border_style="green",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )

    risk_preview = swarm_result.risk_review[:250]
    console.print(
        Panel(
            f"[white]{risk_preview}{'…' if len(swarm_result.risk_review) > 250 else ''}[/]",
            title="[bold yellow]🟡 Risk Assessor[/]",
            border_style="yellow",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )

    policy_preview = swarm_result.policy_final[:250]
    console.print(
        Panel(
            f"[white]{policy_preview}{'…' if len(swarm_result.policy_final) > 250 else ''}[/]",
            title="[bold bright_blue]🔵 Policy Enforcer (FINAL)[/]",
            border_style="bright_blue",
            box=box.ROUNDED,
            padding=(0, 2),
        )
    )



def log_zkp_redaction(receipt: dict) -> None:
    """Display ZK-Proof PII redaction results."""
    _write_file(f"[{_ts()}] [ZK-PROOF] PII Scan: {receipt['pii_detected']} item(s) detected")
    _write_file(f"  Types : {receipt['types_found']}")
    _write_file(f"  Verified: {receipt['all_verified']}")
    _write_file(f"  Integrity: {receipt['integrity_hash']}")

    if receipt["pii_detected"] == 0:
        console.print(f"  [bright_green]🔒 [ZK-PROOF][/] No PII detected — ticket is clean")
        return

    table = Table(
        show_header=False,
        box=box.SIMPLE,
        padding=(0, 1),
        show_edge=False,
    )
    table.add_column("Key", style="bright_red", width=14)
    table.add_column("Value", style="white")

    table.add_row("PII Found", str(receipt["pii_detected"]))
    table.add_row("Types", ", ".join(receipt["types_found"]))
    table.add_row("All Verified", "✅ YES" if receipt["all_verified"] else "❌ NO")
    table.add_row("Integrity", receipt["integrity_hash"])

    console.print(
        Panel(
            table,
            title="[bold bright_red]🔒 ZK-Proof PII Redaction[/]",
            border_style="bright_red",
            box=box.DOUBLE_EDGE,
            padding=(0, 1),
        )
    )



def log_summary(
    total: int,
    replied: int,
    escalated: int,
    chain_valid: bool = True,
    chain_length: int = 0,
) -> None:
    summary = (
        f"\n{'=' * 80}\n"
        f"  RUN COMPLETE — {_ts()}\n"
        f"  Total Tickets : {total}\n"
        f"  Replied       : {replied}\n"
        f"  Escalated     : {escalated}\n"
        f"  Blockchain    : {'✓ VALID' if chain_valid else '✗ TAMPERED'} ({chain_length} blocks)\n"
        f"{'=' * 80}\n"
    )
    _write_file(summary)

    table = Table(
        title="Run Summary",
        box=box.DOUBLE_EDGE,
        border_style="bright_cyan",
        show_lines=True,
        padding=(0, 2),
    )
    table.add_column("Metric", style="bright_cyan", justify="right")
    table.add_column("Value", style="bold white", justify="center")

    table.add_row("Total Tickets", str(total))
    table.add_row("Replied", f"[bright_green]{replied}[/]")
    table.add_row("Escalated", f"[bright_red]{escalated}[/]")
    table.add_row(
        "Blockchain",
        f"[bright_green]✓ VALID ({chain_length} blocks)[/]"
        if chain_valid
        else f"[bold bright_red]✗ TAMPERED[/]",
    )

    console.print()
    console.print(table)
    console.print()


def log_error(msg: str) -> None:
    _write_file(f"[{_ts()}] [ERROR] {msg}")
    console.print(f"  [bold bright_red]✗ [ERROR][/] {msg}")
