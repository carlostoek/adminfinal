"""
User command handlers for the Telegram bot.
"""
from datetime import datetime
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message

from admin_bot.data.models import Membership, User


async def cmd_start(message: Message, bot: Bot) -> None:
    """
    Handler for the /start command.
    
    Args:
        message: The message object
        bot: The bot instance
    """
    user_id = message.from_user.id
    username = message.from_user.username
    
    # Create or update user
    await User.create(user_id, username)
    
    await message.reply(
        "👋 Welcome to the Channel Management Bot!\n\n"
        "📜 <b>Available commands:</b>\n"
        "/status - Check your membership status\n"
        "/submittoken - Submit a VIP access token\n"
        "/help - Show this help message\n\n"
        "If you have any questions, please contact an admin."
    )


async def cmd_help(message: Message, bot: Bot) -> None:
    """
    Handler for the /help command.
    
    Args:
        message: The message object
        bot: The bot instance
    """
    await message.reply(
        "📚 <b>Bot Help</b>\n\n"
        "This bot manages access to our channels:\n\n"
        "🔹 <b>Free Channel:</b> Automatic access with a delay\n"
        "🔹 <b>VIP Channel:</b> Access with a valid token\n\n"
        "📜 <b>Available commands:</b>\n"
        "/status - Check your membership status\n"
        "/submittoken - Submit a VIP access token\n"
        "/help - Show this help message\n\n"
        "If you have any questions, please contact an admin."
    )


async def cmd_status(message: Message, bot: Bot) -> None:
    """
    Handler for the /status command to check membership status.
    
    Args:
        message: The message object
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    # Get user memberships
    free_membership = await Membership.get(user_id, "free")
    vip_membership = await Membership.get(user_id, "vip")
    
    response = "🔍 <b>Your Membership Status:</b>\n\n"
    
    # Free channel status
    if free_membership:
        response += "🔹 <b>Free Channel:</b> Active"
        response += f" (since {free_membership.joined_at.strftime('%Y-%m-%d')})\n"
    else:
        response += "🔹 <b>Free Channel:</b> Not a member\n"
    
    # VIP channel status
    if vip_membership:
        response += "🔸 <b>VIP Channel:</b> Active"
        
        if vip_membership.expires_at:
            now = datetime.now()
            if vip_membership.expires_at > now:
                days_left = (vip_membership.expires_at - now).days
                response += f" (expires in {days_left} days, on "
                response += f"{vip_membership.expires_at.strftime('%Y-%m-%d')})\n"
            else:
                response += " (EXPIRED)\n"
        else:
            response += " (no expiration)\n"
    else:
        response += "🔸 <b>VIP Channel:</b> Not a member\n"
    
    await message.reply(response)


def register_handlers(dp: Dispatcher) -> None:
    """
    Register all user command handlers.
    
    Args:
        dp: The dispatcher instance
    """
    dp.message.register(cmd_start, Command("start"))
    dp.message.register(cmd_help, Command("help"))
    dp.message.register(cmd_status, Command("status"))