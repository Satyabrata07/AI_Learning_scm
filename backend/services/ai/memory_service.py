
import re
from datetime import datetime

from services.ai.memory_models import AIConversation, AIMessage


def generate_conversation_title(message):
    """
    Generate a concise title from the first user message.
    This is deterministic title generation, not an additional LLM call.
    """

    title = re.sub(r"\s+", " ", message).strip()
    title = title.strip(" .!?")

    if not title:
        return "New Conversation"

    if len(title) > 55:
        title = title[:52].rsplit(" ", 1)[0] + "..."

    return title


def create_conversation(db, provider="nvidia", title="New Conversation"):
    conversation = AIConversation(
        title=title,
        provider=provider
    )

    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    return conversation


def save_message(db, conversation_id, role, content):
    message = AIMessage(
        conversation_id=conversation_id,
        role=role,
        content=content
    )

    db.add(message)

    conversation = db.query(AIConversation).filter(
        AIConversation.id == conversation_id
    ).first()

    if conversation:
        conversation.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(message)

    return message


def get_conversation_messages(db, conversation_id):
    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conversation_id)
        .order_by(AIMessage.created_at, AIMessage.id)
        .all()
    )

    return [
        {
            "role": message.role,
            "content": message.content
        }
        for message in messages
    ]


def get_conversation(db, conversation_id):
    return (
        db.query(AIConversation)
        .filter(AIConversation.id == conversation_id)
        .first()
    )


def get_all_conversations(db):
    conversations = (
        db.query(AIConversation)
        .order_by(AIConversation.updated_at.desc())
        .all()
    )

    return [
        {
            "conversation_id": conversation.id,
            "title": conversation.title,
            "provider": conversation.provider,
            "created_at": (
                conversation.created_at.isoformat()
                if conversation.created_at else None
            ),
            "updated_at": (
                conversation.updated_at.isoformat()
                if conversation.updated_at else None
            )
        }
        for conversation in conversations
    ]


def rename_conversation(db, conversation_id, new_title):
    conversation = get_conversation(db, conversation_id)

    if not conversation:
        return None

    conversation.title = new_title.strip()
    conversation.updated_at = datetime.utcnow()

    db.commit()
    db.refresh(conversation)

    return conversation


def delete_conversation(db, conversation_id):
    conversation = get_conversation(db, conversation_id)

    if not conversation:
        return False

    db.query(AIMessage).filter(
        AIMessage.conversation_id == conversation_id
    ).delete(synchronize_session=False)

    db.delete(conversation)
    db.commit()

    return True


def clear_all_conversations(db):
    db.query(AIMessage).delete(synchronize_session=False)

    deleted_count = db.query(AIConversation).delete(
        synchronize_session=False
    )

    db.commit()

    return deleted_count
