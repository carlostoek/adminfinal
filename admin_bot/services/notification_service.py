"""
Service for handling notifications and reminders.
"""
from typing import List

from aiogram import Bot

from admin_bot.config.settings import REMINDER_DAYS_BEFORE
from admin_bot.data.models import Membership
from admin_bot.services.base_service import BaseService, ServiceError
from admin_bot.services.channel_service import ChannelService


class NotificationService(BaseService):
    """Service for handling notifications and reminders."""
    
    def __init__(self, bot: Bot) -> None:
        """
        Initialize the notification service.
        
        Args:
            bot: The Telegram bot instance
        """
        super().__init__()
        self.bot = bot
        self.channel_service = ChannelService(bot)
    
    async def send_expiration_reminders(self) -> int:
        """
        Send reminders to users with expiring memberships.
        
        Returns:
            The number of reminders sent
            
        Raises:
            ServiceError: If the operation fails
        """
        try:
            # Get memberships expiring soon
            expiring_memberships = await self.channel_service.get_expiring_memberships(REMINDER_DAYS_BEFORE)
            
            # Send reminders
            count = 0
            for membership in expiring_memberships:
                try:
                    await self.channel_service.send_expiration_reminder(membership)
                    count += 1
                except ServiceError as e:
                    # Log but continue with other reminders
                    self.logger.error(f"Failed to send reminder for user {membership.user_id}: {e}")
            
            self.logger.info(f"Sent {count} expiration reminders")
            return count
        except Exception as e:
            error_msg = f"Error sending expiration reminders: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e
    
    async def process_expired_memberships(self) -> int:
        """
        Process expired memberships by removing them and banning users.
        
        Returns:
            The number of expired memberships processed
            
        Raises:
            ServiceError: If the operation fails
        """
        try:
            # Get expired memberships
            expired_memberships = await self.channel_service.get_expired_memberships()
            
            # Process each expired membership
            count = 0
            for membership in expired_memberships:
                try:
                    await self.channel_service.remove_expired_membership(membership)
                    count += 1
                except ServiceError as e:
                    # Log but continue with other memberships
                    self.logger.error(f"Failed to process expired membership for user {membership.user_id}: {e}")
            
            self.logger.info(f"Processed {count} expired memberships")
            return count
        except Exception as e:
            error_msg = f"Error processing expired memberships: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e
    
    async def notify_admin(self, admin_id: int, message: str) -> bool:
        """
        Send a notification to an admin.
        
        Args:
            admin_id: The admin's Telegram ID
            message: The message to send
            
        Returns:
            True if successful, False otherwise
            
        Raises:
            ServiceError: If the operation fails
        """
        try:
            await self.bot.send_message(chat_id=admin_id, text=message)
            return True
        except Exception as e:
            error_msg = f"Failed to notify admin {admin_id}: {str(e)}"
            self.logger.error(error_msg)
            return False