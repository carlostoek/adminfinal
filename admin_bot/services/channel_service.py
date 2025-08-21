"""
Service for managing channel access and memberships.
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from admin_bot.config.settings import FREE_CHANNEL_ID, JOIN_DELAY_SECONDS, VIP_CHANNEL_ID
from admin_bot.data.models import Membership, Rate, Token, User
from admin_bot.services.base_service import BaseService, ServiceError
from admin_bot.services.token_service import TokenService


class ChannelService(BaseService):
    """Service for managing channel access and memberships."""
    
    def __init__(self, bot: Bot, token_service: Optional[TokenService] = None) -> None:
        """
        Initialize the channel service.
        
        Args:
            bot: The Telegram bot instance
            token_service: Optional token service instance
        """
        super().__init__()
        self.bot = bot
        self.token_service = token_service or TokenService()
    
    async def process_free_channel_join(self, user_id: int, username: Optional[str] = None) -> None:
        """
        Process a free channel join request.
        
        Args:
            user_id: The user's Telegram ID
            username: The user's Telegram username
            
        Raises:
            ServiceError: If the operation fails
        """
        # Create or update the user
        await self.safe_execute(User.create, user_id, username)
        
        # Add delay for free channel
        if JOIN_DELAY_SECONDS > 0:
            self.logger.info(f"Delaying free channel approval for user {user_id} by {JOIN_DELAY_SECONDS} seconds")
            await asyncio.sleep(JOIN_DELAY_SECONDS)
        
        # Approve the join request
        try:
            await self.bot.approve_chat_join_request(
                chat_id=FREE_CHANNEL_ID,
                user_id=user_id
            )
            self.logger.info(f"Approved free channel join for user {user_id}")
            
            # Create membership record
            await self.safe_execute(
                Membership.create,
                user_id=user_id,
                channel_type="free"
            )
        except TelegramAPIError as e:
            error_msg = f"Failed to approve free channel join for user {user_id}: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e
    
    async def process_vip_channel_join(
        self, 
        user_id: int, 
        token_id: str,
        username: Optional[str] = None
    ) -> Tuple[bool, Optional[str]]:
        """
        Process a VIP channel join request.
        
        Args:
            user_id: The user's Telegram ID
            token_id: The VIP access token
            username: The user's Telegram username
            
        Returns:
            A tuple of (success, error_message)
            
        Raises:
            ServiceError: If the operation fails
        """
        # Create or update the user
        await self.safe_execute(User.create, user_id, username)
        
        # Validate and use the token
        token = await self.token_service.validate_token(token_id)
        
        if not token:
            return False, "Invalid or expired token"
        
        # Use the token
        used_token = await self.token_service.use_token(token_id, user_id)
        if not used_token:
            return False, "Failed to use token"
        
        # Get the rate to determine expiration
        rate = await self.safe_execute(
            lambda: token.rate_id and Rate.get_by_id(token.rate_id),
            token.rate_id
        )
        
        if not rate:
            return False, "Invalid rate associated with token"
        
        # Calculate expiration date
        expires_at = datetime.now() + timedelta(days=rate.duration_days)
        
        # Approve the join request
        try:
            await self.bot.approve_chat_join_request(
                chat_id=VIP_CHANNEL_ID,
                user_id=user_id
            )
            self.logger.info(f"Approved VIP channel join for user {user_id} with token {token_id}")
            
            # Create membership record
            await self.safe_execute(
                Membership.create,
                user_id=user_id,
                channel_type="vip",
                expires_at=expires_at
            )
            
            return True, None
        except TelegramAPIError as e:
            error_msg = f"Failed to approve VIP channel join for user {user_id}: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e
    
    async def get_expiring_memberships(self, days_before: int) -> List[Membership]:
        """
        Get memberships expiring in the given number of days.
        
        Args:
            days_before: The number of days before expiration
            
        Returns:
            List of expiring Membership objects
            
        Raises:
            ServiceError: If the operation fails
        """
        return await self.safe_execute(Membership.get_expiring_memberships, days_before)
    
    async def get_expired_memberships(self) -> List[Membership]:
        """
        Get expired memberships.
        
        Returns:
            List of expired Membership objects
            
        Raises:
            ServiceError: If the operation fails
        """
        return await self.safe_execute(Membership.get_expired_memberships)
    
    async def ban_user_from_channel(self, user_id: int, channel_id: int) -> bool:
        """
        Ban a user from a channel.
        
        Args:
            user_id: The user's Telegram ID
            channel_id: The channel ID
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            ServiceError: If the operation fails
        """
        try:
            await self.bot.ban_chat_member(
                chat_id=channel_id,
                user_id=user_id
            )
            self.logger.info(f"Banned user {user_id} from channel {channel_id}")
            return True
        except TelegramAPIError as e:
            error_msg = f"Failed to ban user {user_id} from channel {channel_id}: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e
    
    async def remove_expired_membership(self, membership: Membership) -> None:
        """
        Remove an expired membership and ban the user from the channel.
        
        Args:
            membership: The expired Membership object
            
        Raises:
            ServiceError: If the operation fails
        """
        # Ban the user from the appropriate channel
        channel_id = VIP_CHANNEL_ID if membership.channel_type == "vip" else FREE_CHANNEL_ID
        await self.ban_user_from_channel(membership.user_id, channel_id)
        
        # Remove the membership record
        await self.safe_execute(membership.remove)
    
    async def send_expiration_reminder(self, membership: Membership) -> None:
        """
        Send an expiration reminder to a user.
        
        Args:
            membership: The Membership object
            
        Raises:
            ServiceError: If the operation fails
        """
        try:
            message = (
                f"Your {membership.channel_type.upper()} channel membership will expire on "
                f"{membership.expires_at.strftime('%Y-%m-%d')}. "
                f"Please contact an admin to extend your membership."
            )
            
            await self.bot.send_message(
                chat_id=membership.user_id,
                text=message
            )
            
            # Mark reminder as sent
            await self.safe_execute(membership.mark_reminder_sent)
            
            self.logger.info(f"Sent expiration reminder to user {membership.user_id}")
        except TelegramAPIError as e:
            error_msg = f"Failed to send expiration reminder to user {membership.user_id}: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e