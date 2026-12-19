
from datetime import datetime

from services.ai.memory_models import AIConversation, AIMessage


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
