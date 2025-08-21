"""
Background task scheduler for the bot.
"""
import logging
from typing import Optional

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

from admin_bot.services.notification_service import NotificationService
from admin_bot.tasks.monitoring import send_daily_summary

logger = logging.getLogger(__name__)


async def process_expiration_reminders(bot: Bot) -> None:
    """
    Task to process expiration reminders.
    
    Args:
        bot: The bot instance
    """
    logger.info("Running scheduled task: process_expiration_reminders")
    service = NotificationService(bot)
    
    try:
        count = await service.send_expiration_reminders()
        logger.info(f"Sent {count} expiration reminders")
    except Exception as e:
        logger.error(f"Error processing expiration reminders: {str(e)}")


async def process_expired_memberships(bot: Bot) -> None:
    """
    Task to process expired memberships.
    
    Args:
        bot: The bot instance
    """
    logger.info("Running scheduled task: process_expired_memberships")
    service = NotificationService(bot)
    
    try:
        count = await service.process_expired_memberships()
        logger.info(f"Processed {count} expired memberships")
    except Exception as e:
        logger.error(f"Error processing expired memberships: {str(e)}")


async def setup_scheduler(bot: Bot) -> Optional[AsyncIOScheduler]:
    """
    Set up the background task scheduler.
    
    Args:
        bot: The bot instance
        
    Returns:
        The scheduler instance
    """
    try:
        scheduler = AsyncIOScheduler()
        
        # Add jobs
        
        # Check for expiring memberships daily at 10:00 AM
        scheduler.add_job(
            process_expiration_reminders,
            CronTrigger(hour=10, minute=0),
            args=[bot],
            id="expiration_reminders",
            replace_existing=True
        )
        
        # Check for expired memberships every hour
        scheduler.add_job(
            process_expired_memberships,
            IntervalTrigger(hours=1),
            args=[bot],
            id="expired_memberships",
            replace_existing=True
        )
        
        # Send daily summary to admins at 9:00 AM
        scheduler.add_job(
            send_daily_summary,
            CronTrigger(hour=9, minute=0),
            args=[bot],
            id="daily_summary",
            replace_existing=True
        )
        
        # Start the scheduler
        scheduler.start()
        logger.info("Background task scheduler started")
        
        return scheduler
    except Exception as e:
        logger.error(f"Error setting up scheduler: {str(e)}")
        return None