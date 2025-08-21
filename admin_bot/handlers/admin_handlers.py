"""
Admin command handlers for the Telegram bot.
"""
from typing import List, Optional

from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from admin_bot.config.settings import ADMIN_USER_IDS
from admin_bot.data.models import Rate
from admin_bot.services.rate_service import RateService
from admin_bot.services.token_service import TokenService


def is_admin(user_id: int) -> bool:
    """
    Check if a user is an admin.
    
    Args:
        user_id: The user's Telegram ID
        
    Returns:
        True if the user is an admin, False otherwise
    """
    return user_id in ADMIN_USER_IDS


async def cmd_rates(message: Message, bot: Bot) -> None:
    """
    Handler for the /rates command to list all VIP rates.
    
    Args:
        message: The message object
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.reply("You are not authorized to use this command.")
        return
    
    service = RateService()
    
    try:
        rates = await service.get_all_active_rates()
        
        if not rates:
            await message.reply("No active rates found.")
            return
        
        response = "Available VIP rates:\n\n"
        for rate in rates:
            response += (
                f"🏷 <b>{rate.name}</b>\n"
                f"ID: <code>{rate.rate_id}</code>\n"
                f"Duration: {rate.duration_days} days\n"
                f"Cost: {rate.cost}\n\n"
            )
        
        await message.reply(response)
    except Exception as e:
        await message.reply(f"Error listing rates: {str(e)}")


async def cmd_add_rate(message: Message, command: CommandObject, bot: Bot) -> None:
    """
    Handler for the /addrate command to add a new VIP rate.
    
    Args:
        message: The message object
        command: The command object with arguments
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.reply("You are not authorized to use this command.")
        return
    
    args = command.args
    if not args:
        await message.reply(
            "Usage: /addrate <name> <duration_days> <cost>\n"
            "Example: /addrate 'Monthly VIP' 30 9.99"
        )
        return
    
    # Parse arguments
    try:
        # Split by space but respect quotes
        parts = []
        current = ""
        in_quotes = False
        
        for char in args:
            if char == '"' or char == "'":
                in_quotes = not in_quotes
            elif char == " " and not in_quotes:
                if current:
                    parts.append(current)
                    current = ""
            else:
                current += char
        
        if current:
            parts.append(current)
        
        if len(parts) != 3:
            await message.reply(
                "Invalid arguments. Usage: /addrate <name> <duration_days> <cost>\n"
                "Example: /addrate 'Monthly VIP' 30 9.99"
            )
            return
        
        name = parts[0].strip("'\"")
        duration_days = int(parts[1])
        cost = float(parts[2])
        
        service = RateService()
        rate = await service.create_rate(name, duration_days, cost)
        
        await message.reply(
            f"✅ Rate added successfully!\n\n"
            f"🏷 <b>{rate.name}</b>\n"
            f"ID: <code>{rate.rate_id}</code>\n"
            f"Duration: {rate.duration_days} days\n"
            f"Cost: {rate.cost}"
        )
    except ValueError:
        await message.reply(
            "Invalid number format. Usage: /addrate <name> <duration_days> <cost>\n"
            "Example: /addrate 'Monthly VIP' 30 9.99"
        )
    except Exception as e:
        await message.reply(f"Error adding rate: {str(e)}")


async def cmd_delete_rate(message: Message, command: CommandObject, bot: Bot) -> None:
    """
    Handler for the /deleterate command to delete a VIP rate.
    
    Args:
        message: The message object
        command: The command object with arguments
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.reply("You are not authorized to use this command.")
        return
    
    args = command.args
    if not args:
        await message.reply(
            "Usage: /deleterate <rate_id>\n"
            "Example: /deleterate 1"
        )
        return
    
    try:
        rate_id = int(args)
        
        service = RateService()
        success = await service.deactivate_rate(rate_id)
        
        if success:
            await message.reply(f"✅ Rate with ID {rate_id} has been deactivated.")
        else:
            await message.reply(f"❌ Rate with ID {rate_id} not found.")
    except ValueError:
        await message.reply(
            "Invalid rate ID. Usage: /deleterate <rate_id>\n"
            "Example: /deleterate 1"
        )
    except Exception as e:
        await message.reply(f"Error deleting rate: {str(e)}")


async def cmd_generate_token(message: Message, command: CommandObject, bot: Bot) -> None:
    """
    Handler for the /generatetoken command to generate a VIP access token.
    
    Args:
        message: The message object
        command: The command object with arguments
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.reply("You are not authorized to use this command.")
        return
    
    args = command.args
    if not args:
        await message.reply(
            "Usage: /generatetoken <rate_id> [custom_duration_days]\n"
            "Example: /generatetoken 1\n"
            "Example with custom duration: /generatetoken 1 60"
        )
        return
    
    try:
        parts = args.split()
        rate_id = int(parts[0])
        
        custom_duration = None
        if len(parts) > 1:
            custom_duration = int(parts[1])
        
        # Verify rate exists
        rate = await Rate.get_by_id(rate_id)
        if not rate:
            await message.reply(f"❌ Rate with ID {rate_id} not found.")
            return
        
        # Generate token
        service = TokenService()
        token = await service.generate_token(rate_id, user_id, custom_duration)
        
        # Calculate expiration info
        duration = custom_duration if custom_duration is not None else rate.duration_days
        
        await message.reply(
            f"✅ Token generated successfully!\n\n"
            f"🏷 Rate: <b>{rate.name}</b>\n"
            f"Token: <code>{token.token_id}</code>\n"
            f"Duration: {duration} days\n"
            f"Expires: {token.expires_at.strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"Share this token with the user to join the VIP channel."
        )
    except ValueError:
        await message.reply(
            "Invalid number format. Usage: /generatetoken <rate_id> [custom_duration_days]\n"
            "Example: /generatetoken 1\n"
            "Example with custom duration: /generatetoken 1 60"
        )
    except Exception as e:
        await message.reply(f"Error generating token: {str(e)}")


async def cmd_list_tokens(message: Message, bot: Bot) -> None:
    """
    Handler for the /tokens command to list unused VIP tokens.
    
    Args:
        message: The message object
        bot: The bot instance
    """
    user_id = message.from_user.id
    
    if not is_admin(user_id):
        await message.reply("You are not authorized to use this command.")
        return
    
    try:
        service = TokenService()
        tokens = await service.get_unused_tokens()
        
        if not tokens:
            await message.reply("No unused tokens found.")
            return
        
        response = "Unused VIP tokens:\n\n"
        for token in tokens:
            rate = await Rate.get_by_id(token.rate_id)
            rate_name = rate.name if rate else "Unknown"
            
            response += (
                f"Token: <code>{token.token_id}</code>\n"
                f"Rate: {rate_name}\n"
                f"Created: {token.created_at.strftime('%Y-%m-%d')}\n"
                f"Expires: {token.expires_at.strftime('%Y-%m-%d')}\n\n"
            )
        
        await message.reply(response)
    except Exception as e:
        await message.reply(f"Error listing tokens: {str(e)}")


def register_handlers(dp: Dispatcher) -> None:
    """
    Register all admin command handlers.
    
    Args:
        dp: The dispatcher instance
    """
    dp.message.register(cmd_rates, Command("rates"))
    dp.message.register(cmd_add_rate, Command("addrate"))
    dp.message.register(cmd_delete_rate, Command("deleterate"))
    dp.message.register(cmd_generate_token, Command("generatetoken"))
    dp.message.register(cmd_list_tokens, Command("tokens"))