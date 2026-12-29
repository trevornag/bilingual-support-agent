"""FastAPI entry point."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated, Literal

import anthropic
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from pydantic import BaseModel, StringConstraints

from app.demo import demo_reply
from app.knowledge_base import LANGUAGES, Language, load_knowledge_base
from app.llm import LLMError, LLMNotConfiguredError, generate_reply
from app.retrieval import Retriever

logger = logging.getLogger(__name__)

Mode = Literal["demo", "live"]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    load_dotenv()
    app.state.documents = load_knowledge_base()
    app.state.retriever = Retriever(app.state.documents)
    async with anthropic.AsyncAnthropic(timeout=60.0) as client:
        app.state.anthropic = client
        yield


app = FastAPI(title="Bilingual support agent", lifespan=lifespan)


def get_anthropic(request: Request) -> anthropic.AsyncAnthropic:
    return request.app.state.anthropic


def get_mode(client: Annotated[anthropic.AsyncAnthropic, Depends(get_anthropic)]) -> Mode:
    """Without an API key, answer from the knowledge base and never call Claude."""
    return "live" if client.api_key else "demo"


class ChatRequest(BaseModel):
    message: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)
    ]


class Source(BaseModel):
    document: str
    title: str
    section: str


class ChatResponse(BaseModel):
    reply: str
    mode: Mode
    language: Language
    sources: list[Source]  # sections found by the search, best match first


@app.get("/health")
async def health(request: Request, mode: Annotated[Mode, Depends(get_mode)]) -> dict:
    documents = request.app.state.documents
    return {
        "status": "ok",
        "mode": mode,
        "documents": {
            language: sum(d.language == language for d in documents)
            for language in LANGUAGES
        },
    }


@app.post("/chat")
async def chat(
    body: ChatRequest,
    request: Request,
    client: Annotated[anthropic.AsyncAnthropic, Depends(get_anthropic)],
    mode: Annotated[Mode, Depends(get_mode)],
) -> ChatResponse:
    retriever: Retriever = request.app.state.retriever
    language = retriever.detect_language(body.message)
    passages = retriever.search(body.message, language)
    try:
        if mode == "demo":
            text = demo_reply(passages, language)
        else:
            text = (await generate_reply(client, body.message, passages)).text
    except LLMNotConfiguredError as error:
        logger.error("%s", error)
        raise HTTPException(503, "The assistant is not configured.") from error
    except LLMError as error:
        logger.warning("%s", error)
        raise HTTPException(502, "The assistant is unavailable right now.") from error
    return ChatResponse(
        reply=text,
        mode=mode,
        language=language,
        sources=[
            Source(document=p.document_id, title=p.title, section=p.section)
            for p in passages
        ],
    )
