
import json
import re
import time
from dataclasses import dataclass
from typing import Optional
from groq import Groq

from agent.prompts import CLASSIFIER_SYSTEM, CLASSIFIER_USER_TEMPLATE
from agent.retry import retry_api_call


@dataclass
class TicketClassification:
    company: str
    product_area: str
    request_type: str
    decision: str          # "reply" | "escalate"
    justification: str
    issue_summary: str


FALLBACK_CLASSIFICATION = TicketClassification(
    company="None",
    product_area="invalid",
    request_type="invalid",
    decision="escalate",
    justification="Classification failed due to a parsing error. Defaulting to escalation for safety.",
    issue_summary="Unable to parse ticket.",
)


def _extract_json(text: str) -> Optional[dict]:
    """Try to extract the first JSON object from a string."""
    try:
        return json.loads(text.strip())
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    return None


def classify_ticket(
    client: Groq,
    issue: str,
    subject: str,
    company: str,
    max_retries: int = 2,
) -> TicketClassification:
    """
    Send ticket to Groq LLM for classification.
    Returns a TicketClassification (always, falling back to escalation on error).
    """
    issue = (issue or "").strip()
    subject = (subject or "").strip()
    company = (company or "").strip()

    if not issue and not subject:
        return TicketClassification(
            company="None",
            product_area="invalid",
            request_type="invalid",
            decision="escalate",
            justification="Empty ticket — no issue or subject provided.",
            issue_summary="Empty ticket.",
        )

    user_msg = CLASSIFIER_USER_TEMPLATE.format(
        subject=subject or "(none)",
        company=company or "(none)",
        issue=issue or "(none)",
    )

    @retry_api_call(max_retries=5, base_delay=2.0)
    def _classify_call():
        return client.chat.completions.create(
            model="llama-3.1-8b-instant",
            max_tokens=512,
            messages=[
                {"role": "system", "content": CLASSIFIER_SYSTEM},
                {"role": "user", "content": user_msg},
            ],
        )

    for attempt in range(1, max_retries + 1):
        try:
            response = _classify_call()
            raw = response.choices[0].message.content.strip()
            parsed = _extract_json(raw)

            if parsed is None:
                if attempt < max_retries:
                    continue
                return FALLBACK_CLASSIFICATION

            return TicketClassification(
                company=parsed.get("company", "None"),
                product_area=parsed.get("product_area", "general"),
                request_type=parsed.get("request_type", "product_issue"),
                decision=parsed.get("decision", "escalate"),
                justification=parsed.get("justification", ""),
                issue_summary=parsed.get("issue_summary", ""),
            )

        except Exception as e:
            if attempt == max_retries:
                return TicketClassification(
                    company="None",
                    product_area="invalid",
                    request_type="invalid",
                    decision="escalate",
                    justification=f"API error during classification: {str(e)[:100]}",
                    issue_summary="Classification API error.",
                )

    return FALLBACK_CLASSIFICATION
