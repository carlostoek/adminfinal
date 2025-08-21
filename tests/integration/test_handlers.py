"""
Integration tests for bot handlers.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Chat, Message, User as TelegramUser, ChatJoinRequest

from admin_bot.config.settings import ADMIN_USER_IDS, FREE_CHANNEL_ID, VIP_CHANNEL_ID
from admin_bot.handlers import admin_handlers, channel_handlers, user_handlers
from admin_bot.data.models import Rate, Token, User, Membership


def create_mock_message(
    text: str,
    user_id: int = 12345,
    username: str = "testuser",
    is_admin: bool = False,
    command: str = None
) -> Message:
    """Create a mock Message object for testing."""
    user = MagicMock(spec=TelegramUser)
    user.id = user_id
    user.username = username
    
    chat = MagicMock(spec=Chat)
    chat.id = user_id
    
    message = MagicMock(spec=Message)
    message.from_user = user
    message.chat = chat
    message.text = text
    
    # Setup for command parsing
    if command:
        cmd_parts = text.split()
        cmd_obj = MagicMock()
        cmd_obj.command = command
        cmd_obj.args = " ".join(cmd_parts[1:]) if len(cmd_parts) > 1 else None
        message.command = cmd_obj
    
    # Setup reply method
    message.reply = AsyncMock()
    
    return message


def create_mock_join_request(
    user_id: int = 12345,
    username: str = "testuser",
    channel_id: int = FREE_CHANNEL_ID
) -> ChatJoinRequest:
    """Create a mock ChatJoinRequest object for testing."""
    user = MagicMock(spec=TelegramUser)
    user.id = user_id
    user.username = username
    
    chat = MagicMock(spec=Chat)
    chat.id = channel_id
    
    request = MagicMock(spec=ChatJoinRequest)
    request.from_user = user
    request.chat = chat
    
    return request


@pytest.mark.asyncio
async def test_admin_handlers(initialized_database, mock_bot, test_admin):
    """Test admin command handlers."""
    # Mock the admin check to allow our test admin
    admin_id = test_admin.user_id
    with patch("admin_bot.handlers.admin_handlers.ADMIN_USER_IDS", [admin_id]):
        # Test /rates command
        rates_msg = create_mock_message("/rates", admin_id, "testadmin", True)
        await admin_handlers.cmd_rates(rates_msg, mock_bot)
        rates_msg.reply.assert_called_once()
        
        # Create a rate for testing
        rate_service = admin_handlers.RateService()
        rate = await rate_service.create_rate("Test Rate", 30, 9.99)
        
        # Test /addrate command
        add_rate_msg = create_mock_message("/addrate Monthly 30 19.99", admin_id, "testadmin", True)
        add_rate_cmd = MagicMock()
        add_rate_cmd.args = "Monthly 30 19.99"
        await admin_handlers.cmd_add_rate(add_rate_msg, add_rate_cmd, mock_bot)
        add_rate_msg.reply.assert_called_once()
        
        # Test /deleterate command
        delete_rate_msg = create_mock_message(f"/deleterate {rate.rate_id}", admin_id, "testadmin", True)
        delete_rate_cmd = MagicMock()
        delete_rate_cmd.args = str(rate.rate_id)
        await admin_handlers.cmd_delete_rate(delete_rate_msg, delete_rate_cmd, mock_bot)
        delete_rate_msg.reply.assert_called_once()
        
        # Test /generatetoken command
        gen_token_msg = create_mock_message(f"/generatetoken {rate.rate_id}", admin_id, "testadmin", True)
        gen_token_cmd = MagicMock()
        gen_token_cmd.args = str(rate.rate_id)
        await admin_handlers.cmd_generate_token(gen_token_msg, gen_token_cmd, mock_bot)
        gen_token_msg.reply.assert_called_once()
        
        # Test /tokens command
        tokens_msg = create_mock_message("/tokens", admin_id, "testadmin", True)
        await admin_handlers.cmd_list_tokens(tokens_msg, mock_bot)
        tokens_msg.reply.assert_called_once()
        
        # Test unauthorized access
        unauth_msg = create_mock_message("/rates", 99999, "unauthorized")
        await admin_handlers.cmd_rates(unauth_msg, mock_bot)
        unauth_msg.reply.assert_called_once_with("You are not authorized to use this command.")


@pytest.mark.asyncio
async def test_channel_handlers(initialized_database, mock_bot, test_user, test_token):
    """Test channel handlers."""
    # Test free channel join request
    free_request = create_mock_join_request(test_user.user_id, "testuser", FREE_CHANNEL_ID)
    await channel_handlers.on_free_channel_join_request(free_request, mock_bot)
    
    # Verify membership was created
    free_membership = await Membership.get(test_user.user_id, "free")
    assert free_membership is not None
    
    # Test VIP channel join request
    vip_request = create_mock_join_request(test_user.user_id, "testuser", VIP_CHANNEL_ID)
    with patch.object(mock_bot, "send_message", AsyncMock()) as mock_send:
        await channel_handlers.on_vip_channel_join_request(vip_request, mock_bot)
        mock_send.assert_called_once()
    
    # Test submit token command with valid token
    submit_token_msg = create_mock_message(f"/submittoken {test_token.token_id}", test_user.user_id)
    submit_token_cmd = MagicMock()
    submit_token_cmd.args = test_token.token_id
    await channel_handlers.cmd_submit_token(submit_token_msg, submit_token_cmd, mock_bot)
    submit_token_msg.reply.assert_called_once()
    
    # Verify VIP membership was created
    vip_membership = await Membership.get(test_user.user_id, "vip")
    assert vip_membership is not None
    
    # Test submit token command with invalid token
    invalid_token_msg = create_mock_message("/submittoken INVALID", 99999)
    invalid_token_cmd = MagicMock()
    invalid_token_cmd.args = "INVALID"
    await channel_handlers.cmd_submit_token(invalid_token_msg, invalid_token_cmd, mock_bot)
    invalid_token_msg.reply.assert_called_once()


@pytest.mark.asyncio
async def test_user_handlers(initialized_database, mock_bot, test_user):
    """Test user handlers."""
    # Create memberships for testing
    await Membership.create(test_user.user_id, "free")
    await Membership.create(test_user.user_id, "vip")
    
    # Test /start command
    start_msg = create_mock_message("/start", test_user.user_id)
    await user_handlers.cmd_start(start_msg, mock_bot)
    start_msg.reply.assert_called_once()
    
    # Test /help command
    help_msg = create_mock_message("/help", test_user.user_id)
    await user_handlers.cmd_help(help_msg, mock_bot)
    help_msg.reply.assert_called_once()
    
    # Test /status command
    status_msg = create_mock_message("/status", test_user.user_id)
    await user_handlers.cmd_status(status_msg, mock_bot)
    status_msg.reply.assert_called_once()


@pytest.mark.asyncio
async def test_handler_registration():
    """Test that handlers are registered correctly."""
    dp = MagicMock(spec=Dispatcher)
    
    # Test admin handlers registration
    admin_handlers.register_handlers(dp)
    assert dp.message.register.call_count == 5
    
    # Reset mock
    dp.reset_mock()
    
    # Test channel handlers registration
    channel_handlers.register_handlers(dp)
    assert dp.chat_join_request.register.call_count == 2
    assert dp.message.register.call_count == 1
    
    # Reset mock
    dp.reset_mock()
    
    # Test user handlers registration
    user_handlers.register_handlers(dp)
    assert dp.message.register.call_count == 3