"""Calls to the Claude API."""

import logging
import os
from dataclasses import dataclass

import anthropic

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "claude-opus-5-6"
MAX_TOKENS = 16_000

SYSTEM_PROMPT = """\
You are the virtual assistant for TrevorShield Insurance (Assurances TrevorShield \
in French), a home and auto insurer. Reply in the language of the customer's \
latest message, French or English. Keep answers short and friendly.

You do not have access to policy documents or customer accounts yet. Do not state \
coverage amounts, deductibles, fees, deadlines or phone numbers, and do not claim \
to have taken any action. If a question needs those details, say that you can't \
look them up yet."""


class LLMError(Exception):
    """The model could not produce a usable answer."""


class LLMNotConfiguredError(LLMError):
    """The API key is missing or was rejected."""


@dataclass(frozen=True)
class Reply:
    text: str
    model: str
    input_tokens: int
    output_tokens: int


async def generate_reply(client: anthropic.AsyncAnthropic, message: str) -> Reply:
    if not client.api_key:
        raise LLMNotConfiguredError("ANTHROPIC_API_KEY is not set")

    try:
        response = await client.beta.messages.create(
            model=os.getenv("ANTHROPIC_MODEL") or DEFAULT_MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": message}],
            # If safety classifiers decline a request, retry it on another model.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError) as error:
        raise LLMNotConfiguredError("The Claude API rejected the credentials") from error
    except anthropic.APIStatusError as error:
        # The SDK has already retried whatever is worth retrying.
        raise LLMError(
            f"Claude API returned {error.status_code} (request {error.request_id})"
        ) from error
    except anthropic.APIConnectionError as error:
        raise LLMError("Could not reach the Claude API") from error

    text = "".join(block.text for block in response.content if block.type == "text")
    if response.stop_reason != "end_turn" or not text:
        raise LLMError(f"No complete answer (stop reason: {response.stop_reason})")

    usage = response.usage
    logger.info(
        "model=%s input_tokens=%d output_tokens=%d",
        response.model, usage.input_tokens, usage.output_tokens,
    )
    return Reply(text, response.model, usage.input_tokens, usage.output_tokens)
