"""
Monitoring tasks for the bot.
"""
import logging
from typing import List, Optional

from aiogram import Bot

from admin_bot.config.settings import ADMIN_USER_IDS
from admin_bot.data.models import Membership, User
from admin_bot.services.notification_service import NotificationService

logger = logging.getLogger(__name__)


async def send_daily_summary(bot: Bot) -> None:
    """
    Send a daily summary to admins.
    
    Args:
        bot: The bot instance
    """
    logger.info("Generating daily summary")
    
    try:
        # Get active memberships
        free_memberships = await Membership.get_all_by_type("free")
        vip_memberships = await Membership.get_all_by_type("vip")
        
        # Compose summary message
        message = (
            "📊 <b>Daily Summary</b>\n\n"
            f"🔹 Free channel members: {len(free_memberships)}\n"
            f"🔸 VIP channel members: {len(vip_memberships)}\n\n"
        )
        
        # Add expiring memberships
        notification_service = NotificationService(bot)
        expiring_soon = await notification_service.channel_service.get_expiring_memberships(7)
        
        if expiring_soon:
            message += f"⚠️ <b>Expiring in the next 7 days:</b> {len(expiring_soon)}\n\n"
            for membership in expiring_soon[:5]:  # Show first 5
                user = await User.get_by_id(membership.user_id)
                username = user.username or f"ID: {user.user_id}"
                message += (
                    f"- {username}: expires on "
                    f"{membership.expires_at.strftime('%Y-%m-%d')}\n"
                )
            
            if len(expiring_soon) > 5:
                message += f"... and {len(expiring_soon) - 5} more\n"
        
        # Send to all admins
        for admin_id in ADMIN_USER_IDS:
            try:
                await bot.send_message(chat_id=admin_id, text=message)
            except Exception as e:
                logger.error(f"Failed to send summary to admin {admin_id}: {str(e)}")
    
    except Exception as e:
        logger.error(f"Error generating daily summary: {str(e)}")