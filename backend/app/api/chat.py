import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.bot_detection import inspect_bot_request

from app.config import get_settings
from app.core.logging import log_security_event
from app.core.prompt_defense import inspect_prompt_injection
from app.core.rate_limit import RateLimitResult, rate_limiter
from app.core.sanitization import normalize_user_text
from app.db import get_db
from app.dependencies import get_client_ip, get_current_user
from app.models.message import Message as MessageModel
from app.models.user import User
from app.schemas.chat import ChatStreamRequest
from app.services.conversation_service import ConversationService
from app.services.llm_service import llm_service

router = APIRouter(tags=['chat'])
settings = get_settings()

# In-process counter for concurrent streams per user.
# This is intentionally simple (single process) — replace with Redis for multi-worker.
active_streams_by_user: dict[int, int] = {}


def sse_event(data: dict) -> str:
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"


def _check_rate_limit(key: str) -> RateLimitResult:
    return rate_limiter.check(
        key=key,
        limit=settings.rate_limit_chat_requests,
        window_seconds=settings.rate_limit_window_seconds,
    )


@router.post('/stream')
async def stream_chat(
    payload: ChatStreamRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    client_ip: str = Depends(get_client_ip),
):
    bot_result = inspect_bot_request(request)
    if bot_result.is_suspicious:
        log_security_event(
            'bot_detected',
            severity='warning',
            user_id=current_user.id,
            ip=client_ip,
            score=bot_result.score,
            reasons=bot_result.reasons,
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail='Suspicious automated traffic detected',
        )

    user_key = f'user:{current_user.id}:chat'
    ip_key = f'ip:{client_ip}:chat'

    rl_results: list[RateLimitResult] = []
    for key in [user_key, ip_key]:
        result = _check_rate_limit(key)
        if not result.allowed:
            log_security_event(
                'rate_limit_exceeded',
                severity='warning',
                user_id=current_user.id,
                ip=client_ip,
                key=key,
            )
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f'Rate limit exceeded. Retry in {result.reset_in_seconds}s',
                headers={'Retry-After': str(result.reset_in_seconds)},
            )
        rl_results.append(result)

    # Most restrictive remaining count across both keys
    rl_remaining = min(r.remaining for r in rl_results)
    rl_reset = max(r.reset_in_seconds for r in rl_results)

    if active_streams_by_user.get(current_user.id, 0) >= settings.max_concurrent_streams_per_user:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail='Too many concurrent streams. Please wait for the current one to finish.',
        )

    defense_result = inspect_prompt_injection(payload.message)
    if defense_result.blocked:
        log_security_event(
            'prompt_injection_detected',
            severity='warning',
            user_id=current_user.id,
            ip=client_ip,
            reason=defense_result.reason,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail='Message contains a pattern that is not allowed.',
        )

    user_message = normalize_user_text(payload.message)
    if len(user_message) > settings.max_message_length:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Message too long')
    if not user_message:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail='Message is empty after sanitization')

    # Resolve or create the conversation
    if payload.conversation_id is not None:
        conversation = await ConversationService.get_user_conversation(db, current_user, payload.conversation_id)
        if not conversation:
            log_security_event(
                'conversation_access_denied',
                severity='warning',
                user_id=current_user.id,
                conversation_id=payload.conversation_id,
            )
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Conversation not found')
    else:
        title = user_message[:60] or 'New conversation'
        conversation = await ConversationService.create_conversation(db, current_user, title)

    # Persist user message and commit immediately so the transaction is closed
    # before streaming begins — prevents SQLite write-lock blocking the next request.
    await ConversationService.add_message(db, conversation, 'user', user_message)
    await db.commit()

    # Build the full message history to send to the LLM (ordered by creation time)
    history_result = await db.execute(
        select(MessageModel)
        .where(MessageModel.conversation_id == conversation.id)
        .order_by(MessageModel.created_at)
    )
    history = [
        {'role': m.role, 'content': m.content}
        for m in history_result.scalars().all()
    ]

    active_streams_by_user[current_user.id] = active_streams_by_user.get(current_user.id, 0) + 1

    async def event_generator() -> AsyncIterator[str]:
        assistant_text = ''
        try:
            yield sse_event({'type': 'start', 'conversation_id': conversation.id})
            async for chunk in llm_service.stream_response(history):
                if await request.is_disconnected():
                    log_security_event(
                        'client_disconnected_during_stream',
                        user_id=current_user.id,
                        conversation_id=conversation.id,
                    )
                    break
                assistant_text += chunk
                yield sse_event({'type': 'token', 'content': chunk})
            if assistant_text:
                await ConversationService.add_message(db, conversation, 'assistant', assistant_text)
                await db.commit()
            yield sse_event({'type': 'done', 'conversation_id': conversation.id})
        except Exception as exc:
            log_security_event('stream_error', severity='error', user_id=current_user.id, error=str(exc))
            yield sse_event({'type': 'error', 'message': 'Streaming failed. Please try again.'})
        finally:
            active_streams_by_user[current_user.id] = max(0, active_streams_by_user.get(current_user.id, 1) - 1)

    return StreamingResponse(
        event_generator(),
        media_type='text/event-stream',
        headers={
            'X-RateLimit-Limit': str(settings.rate_limit_chat_requests),
            'X-RateLimit-Remaining': str(rl_remaining),
            'X-RateLimit-Reset': str(rl_reset),
            'Cache-Control': 'no-cache',
            'X-Accel-Buffering': 'no',  # Disable Nginx buffering for SSE
        },
    )
