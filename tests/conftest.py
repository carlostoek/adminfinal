"""
Pytest configuration for the admin bot tests.
"""
import asyncio
import os
import sqlite3
from pathlib import Path
from typing import AsyncGenerator, Generator

import aiosqlite
import pytest
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.telegram import TelegramAPIServer

from admin_bot.config.settings import ADMIN_USER_IDS, FREE_CHANNEL_ID, VIP_CHANNEL_ID
from admin_bot.data.database import Database
from admin_bot.data.models import Rate, Token, User
from admin_bot.services.rate_service import RateService
from admin_bot.services.token_service import TokenService


# Use in-memory database for tests
@pytest.fixture(scope="function", autouse=True)
def setup_test_database(monkeypatch) -> Generator[None, None, None]:
    """Set up an in-memory database for testing."""
    # Create a unique in-memory database URL for each test
    test_db_url = ":memory:"
    monkeypatch.setattr("admin_bot.config.settings.DATABASE_URL", test_db_url)
    monkeypatch.setattr("admin_bot.data.database.DATABASE_URL", test_db_url)
    
    # Mock database initialization
    old_initialize = Database.initialize
    
    async def mock_initialize() -> None:
        """Mock database initialization."""
        await old_initialize()
    
    monkeypatch.setattr(Database, "initialize", mock_initialize)
    
    yield
    
    # No cleanup needed for in-memory database


@pytest.fixture
async def initialized_database() -> AsyncGenerator[None, None]:
    """Initialize the database for testing."""
    await Database.initialize()
    yield


@pytest.fixture
def mock_bot(monkeypatch) -> Generator[Bot, None, None]:
    """Create a mock bot for testing."""
    # Create a bot instance with a dummy token
    bot = Bot(token="1234567890:ABCDEFGHIJKLMNOPQRSTUVWXYZ123456789")
    
    # Mock the send_message method
    original_send_message = bot.send_message
    
    async def mock_send_message(*args, **kwargs):
        """Mock send_message to avoid actual API calls."""
        return {"message_id": 1, "chat": {"id": kwargs.get("chat_id")}}
    
    monkeypatch.setattr(bot, "send_message", mock_send_message)
    
    # Mock the approve_chat_join_request method
    async def mock_approve_chat_join_request(*args, **kwargs):
        """Mock approve_chat_join_request to avoid actual API calls."""
        return True
    
    monkeypatch.setattr(bot, "approve_chat_join_request", mock_approve_chat_join_request)
    
    # Mock the ban_chat_member method
    async def mock_ban_chat_member(*args, **kwargs):
        """Mock ban_chat_member to avoid actual API calls."""
        return True
    
    monkeypatch.setattr(bot, "ban_chat_member", mock_ban_chat_member)
    
    yield bot


@pytest.fixture
async def test_user(initialized_database) -> AsyncGenerator[User, None]:
    """Create a test user for testing."""
    user = await User.create(12345, "testuser")
    yield user


@pytest.fixture
async def test_admin(initialized_database) -> AsyncGenerator[User, None]:
    """Create a test admin user for testing."""
    # Use the first admin ID from settings
    admin_id = ADMIN_USER_IDS[0] if ADMIN_USER_IDS else 999999
    admin = await User.create(admin_id, "testadmin")
    yield admin


@pytest.fixture
async def test_rate(initialized_database) -> AsyncGenerator[Rate, None]:
    """Create a test rate for testing."""
    service = RateService()
    rate = await service.create_rate("Test Rate", 30, 9.99)
    yield rate


@pytest.fixture
async def test_token(initialized_database, test_rate, test_admin) -> AsyncGenerator[Token, None]:
    """Create a test token for testing."""
    service = TokenService()
    token = await service.generate_token(test_rate.rate_id, test_admin.user_id)
    yield token