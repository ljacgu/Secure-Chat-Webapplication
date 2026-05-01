from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.sanitization import normalize_user_text
from app.models.conversation import Conversation
from app.models.message import Message
from app.models.user import User


class ConversationService:
    @staticmethod
    async def create_conversation(db: AsyncSession, user: User, title: str) -> Conversation:
        conversation = Conversation(user_id=user.id, title=normalize_user_text(title))
        db.add(conversation)
        await db.flush()
        await db.refresh(conversation)
        return conversation

    @staticmethod
    async def get_user_conversation(
        db: AsyncSession, user: User, conversation_id: int
    ) -> Conversation | None:
        """Fetch conversation without loading messages — used by chat and rename/delete."""
        result = await db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_conversation_with_messages(
        db: AsyncSession, user: User, conversation_id: int
    ) -> Conversation | None:
        """Fetch conversation WITH eagerly loaded messages — used by the detail endpoint."""
        result = await db.execute(
            select(Conversation)
            .where(
                Conversation.id == conversation_id,
                Conversation.user_id == user.id,
            )
            .options(selectinload(Conversation.messages))
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def add_message(
        db: AsyncSession, conversation: Conversation, role: str, content: str
    ) -> Message:
        message = Message(
            conversation_id=conversation.id,
            role=role,
            content=normalize_user_text(content),
        )
        db.add(message)
        conversation.updated_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(message)
        return message
