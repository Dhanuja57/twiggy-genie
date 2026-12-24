import re

import asyncio
import json
import logging

from fastapi import APIRouter, Header, HTTPException
from fastapi.responses import StreamingResponse

from pydantic import BaseModel, Field

from .auth import get_user_by_token
from .agent import chat_with_genie


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api",
    tags=["Genie AI Chat"]
)


# --------------------------------------------------
# CHAT REQUEST MODEL
# --------------------------------------------------

class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=2000
    )


# --------------------------------------------------
# AUTHENTICATE CHAT REQUEST
# --------------------------------------------------

def authenticate_request(authorization):

    if not authorization:

        raise HTTPException(
            status_code=401,
            detail="Authorization required."
        )

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer" or not token.strip():

        raise HTTPException(
            status_code=401,
            detail="Invalid authorization format."
        )

    token = token.strip()

    user = get_user_by_token(token)

    if not user:

        raise HTTPException(
            status_code=401,
            detail="Invalid user token."
        )

    return token


# --------------------------------------------------
# ORIGINAL CHAT ENDPOINT
# --------------------------------------------------

@router.post("/chat")
async def chat(
    request: ChatRequest,
    authorization: str | None = Header(default=None)
):

    token = authenticate_request(authorization)

    try:

        result = await chat_with_genie(
            message=request.message,
            token=token
        )

        return result

    except Exception as error:
        log_error_details(error)

        logger.error(
            "Chat request failed: %s",
            type(error).__name__
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Genie is temporarily unavailable. "
                "Please try again."
            )
        )


# --------------------------------------------------
# ENCODE STREAMING EVENTS
# --------------------------------------------------

def encode_event(event):

    return json.dumps(
        event,
        ensure_ascii=False
    ) + "\n"


# --------------------------------------------------
# STREAMING CHAT ENDPOINT
# --------------------------------------------------

@router.post("/chat/stream")
async def stream_chat(
    request: ChatRequest,
    authorization: str | None = Header(default=None)
):

    token = authenticate_request(authorization)

    async def event_generator():

        queue = asyncio.Queue()

        # Receive real-time events from the AI agent.

        async def emit_event(event):

            await queue.put(event)

        # Run the AI agent in a separate async task.

        async def run_agent():

            try:

                result = await chat_with_genie(
                    message=request.message,
                    token=token,
                    event_callback=emit_event
                )

                await queue.put({
                    "type": "final",
                    "data": result
                })

            except asyncio.CancelledError:

                raise

            except Exception as error:
                log_error_details(error)

                logger.error(
                    "Streaming chat failed: %s",
                    type(error).__name__
                )

                await queue.put({
                    "type": "error",
                    "message": (
                        "Genie is temporarily unavailable. "
                        "Please try again."
                    )
                })

            finally:

                await queue.put(None)

        task = asyncio.create_task(run_agent())

        try:

            yield encode_event({
                "type": "start",
                "message": "Genie is processing your request."
            })

            while True:

                try:

                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15
                    )

                except asyncio.TimeoutError:

                    # Keep the connection active while
                    # waiting for Gemini or MCP.

                    yield encode_event({
                        "type": "heartbeat"
                    })

                    continue

                if event is None:

                    break

                yield encode_event(event)

        finally:

            if not task.done():

                task.cancel()

            await asyncio.gather(
                task,
                return_exceptions=True
            )

    return StreamingResponse(
        event_generator(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
            "X-Content-Type-Options": "nosniff"
        }
    )


def log_error_details(error):

    nested_errors = getattr(
        error,
        "exceptions",
        None
    )

    if nested_errors:

        for nested in nested_errors:
            log_error_details(nested)

        return

    logger.error(
        "Underlying error type: %s",
        type(error).__name__
    )

    for field in ("code", "status", "status_code"):

        value = getattr(error, field, None)

        if isinstance(value, int):

            logger.error(
                "Error %s: %s",
                field,
                value
            )

        elif isinstance(value, str):

            if re.fullmatch(
                r"[A-Z_0-9]{1,50}",
                value
            ):

                logger.error(
                    "Error %s: %s",
                    field,
                    value
                )

