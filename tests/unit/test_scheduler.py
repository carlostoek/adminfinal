"""
Unit tests for the scheduler.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from admin_bot.tasks.scheduler import (
    setup_scheduler,
    process_expiration_reminders,
    process_expired_memberships
)


@pytest.mark.asyncio
async def test_process_expiration_reminders(mock_bot):
    """Test processing expiration reminders."""
    with patch("admin_bot.tasks.scheduler.NotificationService") as mock_service_class:
        # Mock the notification service
        mock_service = MagicMock()
        mock_service.send_expiration_reminders = AsyncMock(return_value=5)
        mock_service_class.return_value = mock_service
        
        # Run the task
        await process_expiration_reminders(mock_bot)
        
        # Assert service was created and method was called
        mock_service_class.assert_called_once_with(mock_bot)
        mock_service.send_expiration_reminders.assert_called_once()


@pytest.mark.asyncio
async def test_process_expired_memberships(mock_bot):
    """Test processing expired memberships."""
    with patch("admin_bot.tasks.scheduler.NotificationService") as mock_service_class:
        # Mock the notification service
        mock_service = MagicMock()
        mock_service.process_expired_memberships = AsyncMock(return_value=3)
        mock_service_class.return_value = mock_service
        
        # Run the task
        await process_expired_memberships(mock_bot)
        
        # Assert service was created and method was called
        mock_service_class.assert_called_once_with(mock_bot)
        mock_service.process_expired_memberships.assert_called_once()


@pytest.mark.asyncio
async def test_setup_scheduler(mock_bot):
    """Test setting up the scheduler."""
    with patch("admin_bot.tasks.scheduler.AsyncIOScheduler") as mock_scheduler_class:
        # Mock the scheduler
        mock_scheduler = MagicMock()
        mock_scheduler.add_job = MagicMock()
        mock_scheduler.start = MagicMock()
        mock_scheduler_class.return_value = mock_scheduler
        
        # Set up the scheduler
        scheduler = await setup_scheduler(mock_bot)
        
        # Assert scheduler was created and configured
        mock_scheduler_class.assert_called_once()
        assert scheduler is not None
        assert mock_scheduler.add_job.call_count == 3  # Three jobs should be scheduled
        mock_scheduler.start.assert_called_once()
        
        # Test with exception
        mock_scheduler_class.side_effect = Exception("Test exception")
        
        # Set up should handle exceptions
        scheduler = await setup_scheduler(mock_bot)
        assert scheduler is None