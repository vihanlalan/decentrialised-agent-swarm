
from groq import Groq

from agent.retry import retry_api_call

from agent.prompts import (
    GENERATOR_SYSTEM,
    GENERATOR_USER_TEMPLATE,
    ESCALATION_RESPONSE,
)


NO_CONTEXT_RESPONSE = (
    "I don't have enough information in our support documentation to fully answer your question. "
    "Please contact our support team directly for further assistance."
)


def generate_response(
    client: Groq,
    issue: str,
    context_chunks: list[str],
    max_tokens: int = 600,
) -> str:
    """
    Generate a grounded response given retrieved context chunks.
    Returns the response string.

    If context_chunks is empty, returns a polite refusal (no hallucination).
    """
    if not issue or not issue.strip():
        return NO_CONTEXT_RESPONSE

    if not context_chunks:
        return NO_CONTEXT_RESPONSE

    context_str = "\n\n---\n\n".join(
        f"[DOC {i+1}]\n{chunk}" for i, chunk in enumerate(context_chunks)
    )

    user_msg = GENERATOR_USER_TEMPLATE.format(
        context=context_str,
        issue=issue.strip(),
    )

    try:
        @retry_api_call(max_retries=5, base_delay=2.0)
        def _api_call():
            return client.chat.completions.create(
                model="llama-3.1-8b-instant",
                max_tokens=max_tokens,
                messages=[
                    {"role": "system", "content": GENERATOR_SYSTEM},
                    {"role": "user", "content": user_msg},
                ],
            )

        response = _api_call()
        answer = response.choices[0].message.content.strip()
        return answer if answer else NO_CONTEXT_RESPONSE

    except Exception as e:
        return f"An error occurred while generating the response. Please contact support. (Error: {str(e)[:80]})"
