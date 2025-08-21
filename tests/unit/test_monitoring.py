"""
Unit tests for the monitoring system.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from admin_bot.tasks.monitoring import send_daily_summary
from admin_bot.data.models import Membership, User


@pytest.mark.asyncio
async def test_send_daily_summary(initialized_database, mock_bot, test_user):
    """Test sending daily summary to admins."""
    # Create some test data
    user1 = await User.create(12345, "user1")
    user2 = await User.create(23456, "user2")
    user3 = await User.create(34567, "user3")
    
    # Create some memberships
    await Membership.create(user1.user_id, "free")
    await Membership.create(user2.user_id, "free")
    await Membership.create(user3.user_id, "vip", datetime.now() + timedelta(days=5))
    
    # Create an admin user
    admin_id = 99999
    admin = await User.create(admin_id, "admin")
    
    # Mock admin IDs
    with patch("admin_bot.tasks.monitoring.ADMIN_USER_IDS", [admin_id]):
        # Mock the bot's send_message method
        mock_bot.send_message = AsyncMock()
        
        # Run the daily summary task
        await send_daily_summary(mock_bot)
        
        # Assert the bot tried to send a message to the admin
        mock_bot.send_message.assert_called_once()
        args, kwargs = mock_bot.send_message.call_args
        assert kwargs["chat_id"] == admin_id
        assert "Daily Summary" in kwargs["text"]
        
        # Test error handling
        mock_bot.send_message.side_effect = Exception("Test exception")
        
        # Task should not raise exception even if sending fails
        await send_daily_summary(mock_bot)