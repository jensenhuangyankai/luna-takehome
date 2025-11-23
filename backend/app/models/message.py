from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel


class Message(BaseModel):
    """Message model for conversations between users."""
    id: UUID
    conversation_id: UUID
    sender_id: UUID
    sender_name: str
    content: str
    message_type: str  # 'text', 'invitation', 'system'
    related_place_id: Optional[UUID] = None
    related_place_name: Optional[str] = None
    invitation_status: Optional[str] = None  # 'pending', 'accepted', 'declined'
    created_at: datetime


class Conversation(BaseModel):
    """Conversation model representing a thread between users."""
    id: UUID
    participants: list[dict]  # List of participant info (id, display_name, avatar_url)
    last_message: Optional[Message] = None
    related_place_id: Optional[UUID] = None
    related_place_name: Optional[str] = None
    related_place_image_url: Optional[str] = None
    unread_count: int = 0
    created_at: datetime
    updated_at: datetime


class SendMessageRequest(BaseModel):
    """Request to send a message."""
    conversation_id: Optional[UUID] = None
    recipient_ids: list[UUID]
    content: str
    message_type: str = "text"
    related_place_id: Optional[UUID] = None


class UpdateInvitationStatusRequest(BaseModel):
    """Request to update invitation status."""
    status: str  # 'accepted' or 'declined'

