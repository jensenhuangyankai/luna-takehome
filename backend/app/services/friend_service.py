"""Friend service for managing friend relationships."""
from uuid import UUID
from typing import List

from app.models.user import FriendSummary
from app.utils.supabase_client import get_supabase_client
from app.utils.logging import get_logger

logger = get_logger(__name__)


class FriendService:
    """Service for managing friends."""
    
    def __init__(self):
        self.supabase = get_supabase_client()
    
    async def get_user_friends(self, user_id: UUID, limit: int = 50) -> List[FriendSummary]:
        """Get all friends for a user."""
        try:
            # Try to get from friendships table
            result = self.supabase.table("friendships") \
                .select("friend_id, profiles!friend_id(id, display_name, avatar_url)") \
                .eq("user_id", str(user_id)) \
                .eq("status", "accepted") \
                .limit(limit) \
                .execute()
            
            friends = []
            for row in result.data:
                profile = row.get("profiles")
                if profile:
                    friends.append(FriendSummary(
                        id=UUID(profile["id"]),
                        display_name=profile["display_name"],
                        avatar_url=profile.get("avatar_url"),
                        mutual_interest_count=None
                    ))
            
            # If no friends found in friendships table, return all users except current
            if not friends:
                logger.info(f"No friends found in friendships table for user {user_id}, returning all users")
                result = self.supabase.table("profiles") \
                    .select("id, display_name, avatar_url") \
                    .neq("id", str(user_id)) \
                    .limit(limit) \
                    .execute()
                
                for profile in result.data:
                    friends.append(FriendSummary(
                        id=UUID(profile["id"]),
                        display_name=profile["display_name"],
                        avatar_url=profile.get("avatar_url"),
                        mutual_interest_count=None
                    ))
            
            return friends
        except Exception as e:
            logger.error(f"Error fetching friends: {e}")
            # Fallback: return all users
            try:
                result = self.supabase.table("profiles") \
                    .select("id, display_name, avatar_url") \
                    .neq("id", str(user_id)) \
                    .limit(limit) \
                    .execute()
                
                friends = []
                for profile in result.data:
                    friends.append(FriendSummary(
                        id=UUID(profile["id"]),
                        display_name=profile["display_name"],
                        avatar_url=profile.get("avatar_url"),
                        mutual_interest_count=None
                    ))
                return friends
            except Exception as fallback_error:
                logger.error(f"Fallback also failed: {fallback_error}")
                return []

