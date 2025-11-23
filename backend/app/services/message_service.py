"""Message service for handling conversations and messages."""
from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from app.models.message import Message, Conversation, SendMessageRequest
from app.utils.supabase_client import get_supabase_client
from app.utils.logging import get_logger

logger = get_logger(__name__)


class MessageService:
    """Service for managing messages and conversations."""
    
    def __init__(self):
        self.supabase = get_supabase_client()
    
    async def get_user_conversations(self, user_id: UUID) -> list[Conversation]:
        """Get all conversations for a user."""
        try:
            # Query conversations where user is a participant
            response = self.supabase.table("conversations") \
                .select("*, messages(*)") \
                .contains("participant_ids", [str(user_id)]) \
                .order("updated_at", desc=True) \
                .execute()
            
            conversations = []
            for conv_data in response.data:
                # Get participant details (excluding current user)
                participant_ids = conv_data.get("participant_ids", [])
                participants = await self._get_participants_info(participant_ids, exclude_user_id=user_id)
                
                # Get last message
                messages = conv_data.get("messages", [])
                last_message = None
                if messages:
                    last_msg = messages[0]
                    last_message = Message(
                        id=last_msg["id"],
                        conversation_id=last_msg["conversation_id"],
                        sender_id=last_msg["sender_id"],
                        sender_name=last_msg.get("sender_name", ""),
                        content=last_msg["content"],
                        message_type=last_msg.get("message_type", "text"),
                        related_place_id=last_msg.get("related_place_id"),
                        related_place_name=last_msg.get("related_place_name"),
                        invitation_status=last_msg.get("invitation_status"),
                        created_at=datetime.fromisoformat(last_msg["created_at"].replace('Z', '+00:00'))
                    )
                
                # Get related place info if exists
                related_place_id = conv_data.get("related_place_id")
                related_place_name = None
                related_place_image_url = None
                if related_place_id:
                    place_info = await self._get_place_info(UUID(related_place_id))
                    related_place_name = place_info.get("name")
                    related_place_image_url = place_info.get("hero_image_url")
                
                conversation = Conversation(
                    id=conv_data["id"],
                    participants=participants,
                    last_message=last_message,
                    related_place_id=UUID(related_place_id) if related_place_id else None,
                    related_place_name=related_place_name,
                    related_place_image_url=related_place_image_url,
                    unread_count=conv_data.get("unread_count", 0),
                    created_at=datetime.fromisoformat(conv_data["created_at"].replace('Z', '+00:00')),
                    updated_at=datetime.fromisoformat(conv_data["updated_at"].replace('Z', '+00:00'))
                )
                conversations.append(conversation)
            
            return conversations
        except Exception as e:
            logger.error(f"Error fetching conversations: {e}")
            return []
    
    async def get_conversation_messages(self, conversation_id: UUID, limit: int = 50) -> list[Message]:
        """Get all messages in a conversation."""
        try:
            response = self.supabase.table("messages") \
                .select("*") \
                .eq("conversation_id", str(conversation_id)) \
                .order("created_at", desc=True) \
                .limit(limit) \
                .execute()
            
            messages = []
            for msg_data in response.data:
                message = Message(
                    id=msg_data["id"],
                    conversation_id=msg_data["conversation_id"],
                    sender_id=msg_data["sender_id"],
                    sender_name=msg_data.get("sender_name", ""),
                    content=msg_data["content"],
                    message_type=msg_data.get("message_type", "text"),
                    related_place_id=msg_data.get("related_place_id"),
                    related_place_name=msg_data.get("related_place_name"),
                    invitation_status=msg_data.get("invitation_status"),
                    created_at=datetime.fromisoformat(msg_data["created_at"].replace('Z', '+00:00'))
                )
                messages.append(message)
            
            return list(reversed(messages))  # Return chronological order
        except Exception as e:
            logger.error(f"Error fetching messages: {e}")
            return []
    
    async def send_message(self, sender_id: UUID, request: SendMessageRequest) -> Message:
        """Send a message in a conversation."""
        try:
            # For invitation messages with multiple recipients, create separate conversations
            if request.message_type == "invitation" and not request.conversation_id and len(request.recipient_ids) > 1:
                # Create separate 1-on-1 conversation and message for each recipient
                sender_info = await self._get_user_info(sender_id)
                sender_name = sender_info.get("display_name", "Unknown")
                
                # Get related place info if exists
                related_place_name = None
                if request.related_place_id:
                    place_info = await self._get_place_info(request.related_place_id)
                    related_place_name = place_info.get("name")
                
                created_messages = []
                for recipient_id in request.recipient_ids:
                    # Create a 1-on-1 conversation for this recipient
                    conv_id = await self._create_conversation(
                        participants=[sender_id, recipient_id],
                        related_place_id=request.related_place_id
                    )
                    
                    # Create invitation message in this conversation
                    message_id = uuid4()
                    message_data = {
                        "id": str(message_id),
                        "conversation_id": str(conv_id),
                        "sender_id": str(sender_id),
                        "sender_name": sender_name,
                        "content": request.content,
                        "message_type": request.message_type,
                        "related_place_id": str(request.related_place_id) if request.related_place_id else None,
                        "related_place_name": related_place_name,
                        "invitation_status": "pending",
                        "created_at": datetime.utcnow().isoformat()
                    }
                    
                    self.supabase.table("messages").insert(message_data).execute()
                    
                    # Update conversation updated_at
                    self.supabase.table("conversations") \
                        .update({"updated_at": datetime.utcnow().isoformat()}) \
                        .eq("id", str(conv_id)) \
                        .execute()
                    
                    created_messages.append(Message(
                        id=message_id,
                        conversation_id=conv_id,
                        sender_id=sender_id,
                        sender_name=sender_name,
                        content=request.content,
                        message_type=request.message_type,
                        related_place_id=request.related_place_id,
                        related_place_name=related_place_name,
                        invitation_status="pending",
                        created_at=datetime.utcnow()
                    ))
                
                # Return the first message (for API response)
                return created_messages[0] if created_messages else None
            
            # For single recipient or existing conversation, use original logic
            # Get or create conversation
            conversation_id = request.conversation_id
            if not conversation_id:
                conversation_id = await self._create_conversation(
                    participants=[sender_id] + request.recipient_ids,
                    related_place_id=request.related_place_id
                )
            
            # Get sender info
            sender_info = await self._get_user_info(sender_id)
            sender_name = sender_info.get("display_name", "Unknown")
            
            # Get related place info if exists
            related_place_name = None
            if request.related_place_id:
                place_info = await self._get_place_info(request.related_place_id)
                related_place_name = place_info.get("name")
            
            # Create message
            message_id = uuid4()
            message_data = {
                "id": str(message_id),
                "conversation_id": str(conversation_id),
                "sender_id": str(sender_id),
                "sender_name": sender_name,
                "content": request.content,
                "message_type": request.message_type,
                "related_place_id": str(request.related_place_id) if request.related_place_id else None,
                "related_place_name": related_place_name,
                "invitation_status": "pending" if request.message_type == "invitation" else None,
                "created_at": datetime.utcnow().isoformat()
            }
            
            response = self.supabase.table("messages").insert(message_data).execute()
            
            # Update conversation updated_at
            self.supabase.table("conversations") \
                .update({"updated_at": datetime.utcnow().isoformat()}) \
                .eq("id", str(conversation_id)) \
                .execute()
            
            return Message(
                id=message_id,
                conversation_id=conversation_id,
                sender_id=sender_id,
                sender_name=sender_name,
                content=request.content,
                message_type=request.message_type,
                related_place_id=request.related_place_id,
                related_place_name=related_place_name,
                invitation_status="pending" if request.message_type == "invitation" else None,
                created_at=datetime.utcnow()
            )
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            raise
    
    async def update_invitation_status(self, message_id: UUID, user_id: UUID, status: str) -> Message:
        """Update the status of an invitation message."""
        try:
            # Update message
            update_data = {
                "invitation_status": status,
                "updated_at": datetime.utcnow().isoformat()
            }
            
            response = self.supabase.table("messages") \
                .update(update_data) \
                .eq("id", str(message_id)) \
                .execute()
            
            msg_data = response.data[0]
            
            # Send system message
            conversation_id = UUID(msg_data["conversation_id"])
            user_info = await self._get_user_info(user_id)
            user_name = user_info.get("display_name", "Someone")
            
            status_text = "accepted" if status == "accepted" else "declined"
            system_message = f"{user_name} has {status_text} the invitation"
            
            system_msg_data = {
                "id": str(uuid4()),
                "conversation_id": str(conversation_id),
                "sender_id": str(user_id),
                "sender_name": "System",
                "content": system_message,
                "message_type": "system",
                "created_at": datetime.utcnow().isoformat()
            }
            
            self.supabase.table("messages").insert(system_msg_data).execute()
            
            return Message(
                id=msg_data["id"],
                conversation_id=msg_data["conversation_id"],
                sender_id=msg_data["sender_id"],
                sender_name=msg_data.get("sender_name", ""),
                content=msg_data["content"],
                message_type=msg_data.get("message_type", "text"),
                related_place_id=msg_data.get("related_place_id"),
                related_place_name=msg_data.get("related_place_name"),
                invitation_status=status,
                created_at=datetime.fromisoformat(msg_data["created_at"].replace('Z', '+00:00'))
            )
        except Exception as e:
            logger.error(f"Error updating invitation status: {e}")
            raise
    
    async def _create_conversation(self, participants: list[UUID], related_place_id: Optional[UUID] = None) -> UUID:
        """Create a new conversation."""
        conversation_id = uuid4()
        conversation_data = {
            "id": str(conversation_id),
            "participant_ids": [str(p) for p in participants],
            "related_place_id": str(related_place_id) if related_place_id else None,
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat()
        }
        
        self.supabase.table("conversations").insert(conversation_data).execute()
        return conversation_id
    
    async def _get_participants_info(self, participant_ids: list[str], exclude_user_id: Optional[UUID] = None) -> list[dict]:
        """Get participant information, optionally excluding a specific user."""
        participants = []
        for pid in participant_ids:
            # Skip the excluded user (typically the current user)
            if exclude_user_id and str(exclude_user_id) == pid:
                continue
            
            user_info = await self._get_user_info(UUID(pid))
            participants.append({
                "id": str(pid),  # Ensure UUID string format
                "display_name": user_info.get("display_name", "Unknown"),
                "avatar_url": user_info.get("avatar_url")
            })
        return participants
    
    async def _get_user_info(self, user_id: UUID) -> dict:
        """Get user information."""
        try:
            response = self.supabase.table("profiles") \
                .select("id, display_name, avatar_url") \
                .eq("id", str(user_id)) \
                .single() \
                .execute()
            return response.data
        except:
            return {"id": str(user_id), "display_name": "Unknown", "avatar_url": None}
    
    async def _get_place_info(self, place_id: UUID) -> dict:
        """Get place information."""
        try:
            response = self.supabase.table("places") \
                .select("id, name, hero_image_url") \
                .eq("id", str(place_id)) \
                .single() \
                .execute()
            return response.data
        except:
            return {"id": str(place_id), "name": "Unknown Place", "hero_image_url": None}

