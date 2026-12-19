
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from database import get_db

from services.ai.provider_manager import AIProviderManager
from services.ai.ai_orchestrator import AIOrchestrator

from services.ai.memory_service import (
    create_conversation,
    generate_conversation_title,
    save_message,
    get_conversation_messages,
    get_conversation,
    get_all_conversations,
    rename_conversation,
    delete_conversation,
    clear_all_conversations
)


router = APIRouter(
    prefix="/ai",
    tags=["AI Assistant"]
)


class ChatRequest(BaseModel):
    message: str
    conversation_id: Optional[int] = None
    provider: Optional[str] = None


class RenameConversationRequest(BaseModel):
    title: str = Field(min_length=1, max_length=255)


# ==========================================
# LIST CONVERSATIONS
# ==========================================

@router.get("/conversations")
def list_conversations(db: Session = Depends(get_db)):
    return {
        "conversations": get_all_conversations(db)
    }


# ==========================================
# CLEAR ALL CONVERSATIONS
# ==========================================

@router.delete("/conversations")
def clear_chat_history(db: Session = Depends(get_db)):
    deleted_count = clear_all_conversations(db)

    return {
        "message": "All conversations deleted successfully",
        "deleted_count": deleted_count
    }


# ==========================================
# RENAME CONVERSATION
# ==========================================

@router.put("/conversations/{conversation_id}")
def update_conversation_title(
    conversation_id: int,
    request: RenameConversationRequest,
    db: Session = Depends(get_db)
):
    conversation = rename_conversation(
        db,
        conversation_id,
        request.title
    )

    if not conversation:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation renamed successfully",
        "conversation_id": conversation.id,
        "title": conversation.title
    }


# ==========================================
# DELETE ONE CONVERSATION
# ==========================================

@router.delete("/conversations/{conversation_id}")
def delete_chat(
    conversation_id: int,
    db: Session = Depends(get_db)
):
    deleted = delete_conversation(db, conversation_id)

    if not deleted:
        raise HTTPException(
            status_code=404,
            detail="Conversation not found"
        )

    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id
    }


# ==========================================
# AI CHAT
# ==========================================

@router.post("/chat")
def chat_with_ai(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    provider_name = (request.provider or "nvidia").lower()

    try:

        manager = AIProviderManager()
        orchestrator = AIOrchestrator()

        # 1. Select AI provider
        provider = manager.get_provider(provider_name)

        # 2. Get or create conversation

        if request.conversation_id:

            conversation = get_conversation(
                db,
                request.conversation_id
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
                title=generate_conversation_title(request.message)
            )

        # 3. Save user message

        save_message(
            db,
            conversation.id,
            "user",
            request.message
        )

        # 4. Load conversation history

        messages = get_conversation_messages(
            db,
            conversation.id
        )

        messages.insert(
            0,
            {
                "role": "system",
                "content": (
                    "You are SupplyIQ, an expert supply chain management AI assistant."
                    " Give clear, accurate and practical answers."
                    " Use available business tools when needed."
                    " Base business conclusions on retrieved data."
                    " Distinguish verified facts from assumptions."

                    " IMPORTANT KPI RULES:"
                    " Never calculate on-time delivery performance using shipment status alone."
                    " A shipment with status 'Delayed' is not the same as a shipment delivered late."
                    " Use delivery_performance returned by supplier performance tools."
                    " Delivered on time means actual delivery date is on or before expected date."
                    " Delivered late means actual delivery date is after expected date."
                    " Overdue not delivered means the expected date has passed and actual delivery is missing."
                    " Calculate on-time delivery rate using completed deliveries with valid expected and actual dates only."
                    " Always state the denominator when reporting an on-time delivery rate."
                    " Never claim 100% on-time delivery merely because delayed_status_shipments is zero."
                    " Do not present assumptions as verified supplier facts."
                )
            }
        )

        # 5. Run AI orchestrator

        ai_response = orchestrator.run(
            provider=provider,
            db=db,
            messages=messages
        )

        # 6. Save AI response

        save_message(
            db,
            conversation.id,
            "assistant",
            ai_response
        )

        # 7. Return response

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


# ==========================================
# GET ONE CONVERSATION
# ==========================================

@router.get("/conversations/{conversation_id}")
def get_chat_history(
    conversation_id: int,
    db: Session = Depends(get_db)
):

    conversation = get_conversation(
        db,
        conversation_id
    )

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
        "created_at": (
            conversation.created_at.isoformat()
            if conversation.created_at else None
        ),
        "messages": messages
    }
