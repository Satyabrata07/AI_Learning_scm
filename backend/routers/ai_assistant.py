
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db

from services.ai.provider_manager import AIProviderManager
from services.ai.ai_orchestrator import AIOrchestrator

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
def chat_with_ai(
    request: ChatRequest,
    db: Session = Depends(get_db)
):

    provider_name = (request.provider or "nvidia").lower()

    try:

        manager = AIProviderManager()
        orchestrator = AIOrchestrator()

        # -----------------------------------------
        # 1. SELECT AI PROVIDER
        # -----------------------------------------

        provider = manager.get_provider(provider_name)

        # -----------------------------------------
        # 2. GET OR CREATE CONVERSATION
        # -----------------------------------------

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

            # Existing conversations retain their provider.
            provider_name = conversation.provider
            provider = manager.get_provider(provider_name)

        else:

            conversation = create_conversation(
                db,
                provider=provider_name,
                title=request.message[:60]
            )

        # -----------------------------------------
        # 3. SAVE USER MESSAGE
        # -----------------------------------------

        save_message(
            db,
            conversation.id,
            "user",
            request.message
        )

        # -----------------------------------------
        # 4. LOAD CONVERSATION HISTORY
        # -----------------------------------------

        messages = get_conversation_messages(
            db,
            conversation.id
        )

        messages.insert(
            0,
            {
                "role": "system",
                "content": (
                    " You are SupplyIQ, an expert supply chain management AI assistant."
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

        # -----------------------------------------
        # 5. RUN AI ORCHESTRATOR
        # -----------------------------------------

        ai_response = orchestrator.run(
            provider=provider,
            db=db,
            messages=messages
        )

        # -----------------------------------------
        # 6. SAVE AI RESPONSE
        # -----------------------------------------

        save_message(
            db,
            conversation.id,
            "assistant",
            ai_response
        )

        # -----------------------------------------
        # 7. RETURN RESPONSE
        # -----------------------------------------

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
        "messages": messages
    }
