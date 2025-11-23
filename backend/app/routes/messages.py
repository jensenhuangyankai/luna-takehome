"""Routes for messaging functionality."""
from uuid import UUID
from typing import List
from fastapi import APIRouter, Query

from app.models.message import SendMessageRequest, UpdateInvitationStatusRequest, Message, Conversation
from app.services.message_service import MessageService

router = APIRouter(prefix="/messages", tags=["messages"])
message_service = MessageService()


@router.get("/conversations")
async def get_conversations(user_id: UUID = Query(..., description="User ID")):
    """Get all conversations for a user."""
    conversations = await message_service.get_user_conversations(user_id)
    return {"conversations": conversations}


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(
    conversation_id: UUID,
    limit: int = Query(50, description="Maximum number of messages to return")
):
    """Get all messages in a conversation."""
    messages = await message_service.get_conversation_messages(conversation_id, limit)
    return {"messages": messages}


@router.post("", response_model=Message)
async def send_message(
    request: SendMessageRequest,
    user_id: UUID = Query(..., description="Sender user ID")
) -> Message:
    """Send a message."""
    message = await message_service.send_message(user_id, request)
    return message


@router.post("/{message_id}/invitation", response_model=Message)
async def update_invitation_status(
    message_id: UUID,
    request: UpdateInvitationStatusRequest,
    user_id: UUID = Query(..., description="User ID responding to invitation")
) -> Message:
    """Update invitation status (accept/decline)."""
    message = await message_service.update_invitation_status(message_id, user_id, request.status)
    return message

