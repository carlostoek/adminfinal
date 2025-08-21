"""
Main entry point for the Telegram bot.
"""
import asyncio
import logging
from typing import Optional

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from admin_bot.config.settings import BOT_TOKEN
from admin_bot.data.database import Database
from admin_bot.handlers import admin_handlers, channel_handlers, user_handlers
from admin_bot.tasks.scheduler import setup_scheduler


async def main() -> None:
    """
    Main function to initialize and run the bot.
    """
    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    logger = logging.getLogger(__name__)
    
    # Initialize database
    try:
        await Database.initialize()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        return
    
    # Initialize bot and dispatcher
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher()
    
    # Register handlers
    admin_handlers.register_handlers(dp)
    channel_handlers.register_handlers(dp)
    user_handlers.register_handlers(dp)
    
    # Setup background tasks
    scheduler = await setup_scheduler(bot)
    
    # Start polling
    try:
        logger.info("Starting bot...")
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"Bot polling error: {e}")
    finally:
        if scheduler and scheduler.running:
            scheduler.shutdown()
        await bot.session.close()
        logger.info("Bot stopped")


if __name__ == "__main__":
    asyncio.run(main())