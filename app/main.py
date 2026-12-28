"""FastAPI entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

import anthropic
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.knowledge_base import LANGUAGES, load_knowledge_base
from app.llm import LLMError, LLMNotConfiguredError, generate_reply

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    load_dotenv()
    app.state.documents = load_knowledge_base()
    async with anthropic.AsyncAnthropic(timeout=60.0) as client:
        app.state.anthropic = client
        yield


app = FastAPI(title="Bilingual support agent", lifespan=lifespan)


def get_anthropic(request: Request) -> anthropic.AsyncAnthropic:
    return request.app.state.anthropic


class ChatRequest(BaseModel):
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
    ]


class ChatResponse(BaseModel):
    reply: str


@app.get("/health")
async def health(request: Request) -> dict:
    documents = request.app.state.documents
    return {
        "status": "ok",
        "documents": {
            language: sum(d.language == language for d in documents)
            for language in LANGUAGES
        },
    }


@app.post("/chat")
async def chat(
    body: ChatRequest,
    client: Annotated[anthropic.AsyncAnthropic, Depends(get_anthropic)],
) -> ChatResponse:
    try:
        reply = await generate_reply(client, body.message)
    except LLMNotConfiguredError as error:
        logger.error("%s", error)
        raise HTTPException(503, "The assistant is not configured.") from error
    except LLMError as error:
        logger.warning("%s", error)
        raise HTTPException(502, "The assistant is unavailable right now.") from error
    return ChatResponse(reply=reply.text)
