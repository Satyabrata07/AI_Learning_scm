
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from services.ai.provider_manager import AIProviderManager
from services.ai.memory_service import (
    create_conversation,
    save_message,
    get_conversation_messages,
    get_conversation
)

router = APIRouter(
    prefix="/ai",
    tags=["AI Assistant"]
)


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    provider: Optional[str] = None


@router.post("/chat")
def chat_with_ai(request: ChatRequest, db: Session = Depends(get_db)):

    provider_name = (request.provider or "nvidia").lower()

    try:
        manager = AIProviderManager()

        # Select the requested AI provider
        provider = manager.get_provider(provider_name)

        # Find an existing conversation or create a new one
        if request.conversation_id:
            conversation = get_conversation(
                db, request.conversation_id
            )

            if not conversation:
                raise HTTPException(
                    status_code=404,
                    detail="Conversation not found"
                )

            provider_name = conversation.provider
            provider = manager.get_provider(provider_name)

        else:
            conversation = create_conversation(
                db,
                provider=provider_name,
                title=request.message[:60]
            )

        # Save the user's message
        save_message(
            db,
            conversation.id,
            "user",
            request.message
        )

        # Retrieve conversation history
        messages = get_conversation_messages(
            db,
            conversation.id
        )

        # Generate AI response
        messages.insert(
            0,
            {
                "role": "system",
                "content": (
                    "You are SupplyIQ, an expert supply chain "
                    "management AI assistant. Give clear, "
                    "accurate and practical answers."
                )
            }
        )

        ai_response = provider.generate_response(messages)

        # Save the AI response
        save_message(
            db,
            conversation.id,
            "assistant",
            ai_response
        )

        return {
            "conversation_id": conversation.id,
            "provider": provider_name,
            "user_message": request.message,
            "ai_response": ai_response
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"AI Assistant error: {str(error)}"
        )


@router.get("/conversations/{conversation_id}")
def get_chat_history(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    conversation = get_conversation(db, conversation_id)

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    messages = get_conversation_messages(
        db,
        conversation_id
    )

    return {
        "conversation_id": conversation.id,
        "title": conversation.title,
        "provider": conversation.provider,
        "messages": messages
    }
