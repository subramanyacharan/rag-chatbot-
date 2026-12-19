from collections import defaultdict, deque
from contextlib import asynccontextmanager
from typing import Optional
import logging
import os
import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator
import uvicorn

logging.basicConfig(level=logging.INFO)

USER_UNAVAILABLE_MSG = (
    "The assistant is temporarily unavailable. Please try again in a few minutes."
)
MAX_QUERY_LENGTH = 500
MAX_CONTEXT_FUND_LENGTH = 200
RATE_LIMIT_REQUESTS = 40
RATE_LIMIT_WINDOW_SECONDS = 60

_generator = None
_request_hits: dict[str, deque] = defaultdict(deque)


def get_generator():
    global _generator
    if _generator is None:
        from src.phase3_rag_engine.generator import RAGGenerator

        logging.info("Initializing RAG pipeline (first request may load models)...")
        _generator = RAGGenerator()
    return _generator


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip() or "unknown"
    if request.client and request.client.host:
        return request.client.host
    return "unknown"


def allow_request(ip: str, now: float | None = None) -> bool:
    current = time.time() if now is None else now
    hits = _request_hits[ip]
    while hits and current - hits[0] > RATE_LIMIT_WINDOW_SECONDS:
        hits.popleft()
    if len(hits) >= RATE_LIMIT_REQUESTS:
        return False
    hits.append(current)
    return True


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title="FundQuest AI API", lifespan=lifespan)

_cors_origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _cors_origins if o.strip()],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=MAX_QUERY_LENGTH)
    context_fund: Optional[str] = Field(None, max_length=MAX_CONTEXT_FUND_LENGTH)

    @field_validator("query")
    @classmethod
    def query_must_have_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Query cannot be empty.")
        return cleaned

    @field_validator("context_fund")
    @classmethod
    def clean_context_fund(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


@app.get("/")
async def root():
    return {"message": "FundQuest AI API is running", "status": "online"}


@app.post("/chat")
async def chat(payload: QueryRequest, request: Request):
    if not allow_request(client_ip(request)):
        raise HTTPException(
            status_code=429,
            detail="Too many questions right now. Please wait a minute and try again.",
        )
    try:
        response_data = get_generator().generate_structured_response(
            payload.query, context_fund=payload.context_fund
        )
        if response_data.get("status") in ("error", "config_error", "rate_limited"):
            raise HTTPException(status_code=503, detail=USER_UNAVAILABLE_MSG)
        return response_data
    except HTTPException:
        raise
    except Exception:
        logging.exception("Chat request failed")
        raise HTTPException(status_code=500, detail=USER_UNAVAILABLE_MSG)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(app, host="0.0.0.0", port=port)
