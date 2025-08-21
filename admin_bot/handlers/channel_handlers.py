"""
Channel join request handlers for the Telegram bot.
"""
import logging
from typing import Dict, Optional

from aiogram import Bot, Dispatcher
from aiogram.filters import Command, CommandObject
from aiogram.types import ChatJoinRequest, Message

from admin_bot.config.settings import FREE_CHANNEL_ID, VIP_CHANNEL_ID
from admin_bot.services.channel_service import ChannelService

logger = logging.getLogger(__name__)


async def on_free_channel_join_request(request: ChatJoinRequest, bot: Bot) -> None:
    """
    Handler for free channel join requests.
    
    Args:
        request: The join request
        bot: The bot instance
    """
    user_id = request.from_user.id
    username = request.from_user.username
    
    logger.info(f"Free channel join request from user {user_id} (@{username})")
    
    channel_service = ChannelService(bot)
    
    try:
        # Process join request with configured delay
        await channel_service.process_free_channel_join(user_id, username)
    except Exception as e:
        logger.error(f"Error processing free channel join: {str(e)}")


async def on_vip_channel_join_request(request: ChatJoinRequest, bot: Bot) -> None:
    """
    Handler for VIP channel join requests.
    
    Args:
        request: The join request
        bot: The bot instance
    """
    user_id = request.from_user.id
    username = request.from_user.username
    
    logger.info(f"VIP channel join request from user {user_id} (@{username})")
    
    # Notify user to submit token
    try:
        await bot.send_message(
            chat_id=user_id,
            text=(
                "👋 Welcome! To join the VIP channel, you need to provide a valid access token.\n\n"
                "Please use the /submittoken command followed by your token:\n"
                "Example: /submittoken ABC123XYZ"
            )
        )
    except Exception as e:
        logger.error(f"Error sending token request message to user {user_id}: {str(e)}")


async def cmd_submit_token(message: Message, command: CommandObject, bot: Bot) -> None:
    """
    Handler for the /submittoken command to submit a VIP access token.
    
    Args:
        message: The message object
        command: The command object with arguments
        bot: The bot instance
    """
    user_id = message.from_user.id
    username = message.from_user.username
    
    args = command.args
    if not args:
        await message.reply(
            "Please provide your VIP access token.\n"
            "Example: /submittoken ABC123XYZ"
        )
        return
    
    token_id = args.strip()
    channel_service = ChannelService(bot)
    
    try:
        success, error_message = await channel_service.process_vip_channel_join(
            user_id, token_id, username
        )
        
        if success:
            await message.reply(
                "✅ Your token has been validated! Welcome to the VIP channel.\n\n"
                "You will receive a reminder before your membership expires."
            )
        else:
            await message.reply(
                f"❌ Token validation failed: {error_message}\n\n"
                "Please check your token and try again, or contact an admin for assistance."
            )
    except Exception as e:
        logger.error(f"Error processing token submission from user {user_id}: {str(e)}")
        await message.reply(
            "⚠️ An error occurred while processing your token. Please try again later or contact an admin."
        )


def register_handlers(dp: Dispatcher) -> None:
    """
    Register all channel event handlers.
    
    Args:
        dp: The dispatcher instance
    """
    # Channel join handlers
    dp.chat_join_request.register(
        on_free_channel_join_request,
        lambda request: request.chat.id == FREE_CHANNEL_ID
    )
    dp.chat_join_request.register(
        on_vip_channel_join_request,
        lambda request: request.chat.id == VIP_CHANNEL_ID
    )
    
    # Token submission command
    dp.message.register(cmd_submit_token, Command("submittoken"))