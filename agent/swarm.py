
from dataclasses import dataclass
from groq import Groq

from agent.retry import retry_api_call

from agent.prompts import (
    EMPATH_SYSTEM,
    EMPATH_USER_TEMPLATE,
    RISK_SYSTEM,
    RISK_USER_TEMPLATE,
    POLICY_SYSTEM,
    POLICY_USER_TEMPLATE,
    ESCALATION_RESPONSE,
)


@dataclass
class SwarmResult:
    empath_draft: str
    risk_review: str
    policy_final: str
    final_response: str      # = policy_final (or best available)
    agents_used: int


NO_CONTEXT_RESPONSE = (
    "I don't have enough information in our support documentation to fully answer your question. "
    "Please contact our support team directly for further assistance."
)


def _call_agent(
    client: Groq,
    system: str,
    user_msg: str,
    max_tokens: int = 600,
) -> str:
    """Make a single Groq LLM call for one swarm agent with retry on rate limits."""
    @retry_api_call(max_retries=5, base_delay=2.0)
    def _api_call():
        return client.chat.completions.create(
            model="llama-3.1-8b-instant",
            max_tokens=max_tokens,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user_msg},
            ],
        )

    try:
        response = _api_call()
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"[AGENT ERROR] {str(e)[:120]}"


def run_swarm(
    client: Groq,
    issue: str,
    context_chunks: list[str],
) -> SwarmResult:
    """
    Run the 3-agent swarm pipeline.
    Returns SwarmResult with each agent's output and the final response.
    """
    if not issue or not issue.strip():
        return SwarmResult(
            empath_draft=NO_CONTEXT_RESPONSE,
            risk_review="No issue provided.",
            policy_final=NO_CONTEXT_RESPONSE,
            final_response=NO_CONTEXT_RESPONSE,
            agents_used=0,
        )

    if not context_chunks:
        return SwarmResult(
            empath_draft=NO_CONTEXT_RESPONSE,
            risk_review="No context available.",
            policy_final=NO_CONTEXT_RESPONSE,
            final_response=NO_CONTEXT_RESPONSE,
            agents_used=0,
        )

    context_str = "\n\n---\n\n".join(
        f"[DOC {i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks)
    )

    empath_msg = EMPATH_USER_TEMPLATE.format(
        context=context_str,
        issue=issue.strip(),
    )
    empath_draft = _call_agent(client, EMPATH_SYSTEM, empath_msg)

    risk_msg = RISK_USER_TEMPLATE.format(
        draft_response=empath_draft,
        context=context_str,
        issue=issue.strip(),
    )
    risk_review = _call_agent(client, RISK_SYSTEM, risk_msg)

    policy_msg = POLICY_USER_TEMPLATE.format(
        draft_response=empath_draft,
        risk_review=risk_review,
        context=context_str,
        issue=issue.strip(),
    )
    policy_final = _call_agent(client, POLICY_SYSTEM, policy_msg)

    final = policy_final if policy_final and "[AGENT ERROR]" not in policy_final else empath_draft

    return SwarmResult(
        empath_draft=empath_draft,
        risk_review=risk_review,
        policy_final=policy_final,
        final_response=final,
        agents_used=3,
    )
