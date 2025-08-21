"""
Unit tests for data models.
"""
import time
from datetime import datetime, timedelta

import pytest

from admin_bot.data.models import Membership, Rate, Token, User


@pytest.mark.asyncio
async def test_user_creation(initialized_database):
    """Test user creation and retrieval."""
    # Create a user
    user_id = 12345
    username = "testuser"
    user = await User.create(user_id, username)
    
    # Check properties
    assert user.user_id == user_id
    assert user.username == username
    assert user.status == "active"
    assert user.join_date is not None
    
    # Retrieve the user
    retrieved_user = await User.get_by_id(user_id)
    assert retrieved_user is not None
    assert retrieved_user.user_id == user_id
    assert retrieved_user.username == username
    
    # Update existing user
    new_username = "updateduser"
    updated_user = await User.create(user_id, new_username)
    assert updated_user.username == new_username
    
    # Get all users
    users = await User.get_all()
    assert len(users) >= 1
    assert any(u.user_id == user_id for u in users)
    
    # Update status
    await user.update_status("banned")
    assert user.status == "banned"
    
    # Verify status persisted
    retrieved_user = await User.get_by_id(user_id)
    assert retrieved_user.status == "banned"


@pytest.mark.asyncio
async def test_rate_creation(initialized_database):
    """Test rate creation and management."""
    # Create a rate
    name = "Test Rate"
    duration_days = 30
    cost = 9.99
    rate = await Rate.create(name, duration_days, cost)
    
    # Check properties
    assert rate.name == name
    assert rate.duration_days == duration_days
    assert rate.cost == cost
    assert rate.active is True
    assert rate.rate_id is not None
    assert rate.created_at is not None
    
    # Retrieve the rate
    retrieved_rate = await Rate.get_by_id(rate.rate_id)
    assert retrieved_rate is not None
    assert retrieved_rate.name == name
    assert retrieved_rate.duration_days == duration_days
    assert retrieved_rate.cost == cost
    
    # Update rate
    rate.name = "Updated Rate"
    rate.duration_days = 60
    rate.cost = 19.99
    await rate.update()
    
    # Verify updates persisted
    updated_rate = await Rate.get_by_id(rate.rate_id)
    assert updated_rate.name == "Updated Rate"
    assert updated_rate.duration_days == 60
    assert updated_rate.cost == 19.99
    
    # Get all active rates
    rates = await Rate.get_all_active()
    assert len(rates) >= 1
    assert any(r.rate_id == rate.rate_id for r in rates)
    
    # Deactivate rate
    await rate.deactivate()
    assert rate.active is False
    
    # Verify deactivation persisted
    deactivated_rate = await Rate.get_by_id(rate.rate_id)
    assert deactivated_rate.active is False
    
    # Check not included in active rates
    active_rates = await Rate.get_all_active()
    assert not any(r.rate_id == rate.rate_id for r in active_rates)


@pytest.mark.asyncio
async def test_token_creation(initialized_database, test_rate, test_user):
    """Test token creation and usage."""
    # Create a token
    token_id = "TESTTOKEN123"
    expires_at = datetime.now() + timedelta(days=30)
    token = await Token.create(token_id, test_rate.rate_id, test_user.user_id, expires_at)
    
    # Check properties
    assert token.token_id == token_id
    assert token.rate_id == test_rate.rate_id
    assert token.created_by == test_user.user_id
    assert token.expires_at is not None
    assert token.used_by is None
    assert token.used_at is None
    
    # Retrieve the token
    retrieved_token = await Token.get_by_id(token_id)
    assert retrieved_token is not None
    assert retrieved_token.token_id == token_id
    
    # Get unused tokens
    unused_tokens = await Token.get_unused_tokens()
    assert len(unused_tokens) >= 1
    assert any(t.token_id == token_id for t in unused_tokens)
    
    # Mark token as used
    another_user_id = 54321
    await token.mark_as_used(another_user_id)
    assert token.used_by == another_user_id
    assert token.used_at is not None
    
    # Verify usage persisted
    used_token = await Token.get_by_id(token_id)
    assert used_token.used_by == another_user_id
    assert used_token.used_at is not None
    
    # Check not included in unused tokens
    new_unused_tokens = await Token.get_unused_tokens()
    assert not any(t.token_id == token_id for t in new_unused_tokens)


@pytest.mark.asyncio
async def test_membership_creation(initialized_database, test_user):
    """Test membership creation and management."""
    # Create a membership
    channel_type = "vip"
    expires_at = datetime.now() + timedelta(days=30)
    membership = await Membership.create(test_user.user_id, channel_type, expires_at)
    
    # Check properties
    assert membership.user_id == test_user.user_id
    assert membership.channel_type == channel_type
    assert membership.expires_at is not None
    assert membership.reminder_sent is False
    
    # Retrieve the membership
    retrieved_membership = await Membership.get(test_user.user_id, channel_type)
    assert retrieved_membership is not None
    assert retrieved_membership.user_id == test_user.user_id
    assert retrieved_membership.channel_type == channel_type
    
    # Create a second membership of different type
    free_membership = await Membership.create(test_user.user_id, "free")
    assert free_membership.channel_type == "free"
    assert free_membership.expires_at is None
    
    # Test get memberships by type
    vip_memberships = await Membership.get_all_by_type("vip")
    assert len(vip_memberships) >= 1
    assert any(m.user_id == test_user.user_id for m in vip_memberships)
    
    free_memberships = await Membership.get_all_by_type("free")
    assert len(free_memberships) >= 1
    assert any(m.user_id == test_user.user_id for m in free_memberships)
    
    # Mark reminder as sent
    await membership.mark_reminder_sent()
    assert membership.reminder_sent is True
    
    # Verify reminder status persisted
    updated_membership = await Membership.get(test_user.user_id, channel_type)
    assert updated_membership.reminder_sent is True
    
    # Get expiring memberships
    # Need to create a membership expiring exactly in N days
    specific_expiry = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    specific_expiry = specific_expiry + timedelta(days=3)
    await Membership.create(54321, "vip", specific_expiry)
    
    expiring_memberships = await Membership.get_expiring_memberships(3)
    assert len(expiring_memberships) >= 1
    assert any(m.user_id == 54321 for m in expiring_memberships)
    
    # Get expired memberships
    # Create an expired membership
    expired_date = datetime.now() - timedelta(days=1)
    await Membership.create(98765, "vip", expired_date)
    
    expired_memberships = await Membership.get_expired_memberships()
    assert len(expired_memberships) >= 1
    assert any(m.user_id == 98765 for m in expired_memberships)
    
    # Remove a membership
    await membership.remove()
    
    # Verify removal
    removed_membership = await Membership.get(test_user.user_id, channel_type)
    assert removed_membership is None