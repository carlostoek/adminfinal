"""
Unit tests for services.
"""
import pytest
from datetime import datetime, timedelta

from admin_bot.services.rate_service import RateService, ServiceError
from admin_bot.services.token_service import TokenService
from admin_bot.services.channel_service import ChannelService
from admin_bot.data.models import Rate, Token, User, Membership


@pytest.mark.asyncio
async def test_rate_service(initialized_database):
    """Test the rate service functionality."""
    service = RateService()
    
    # Test creating a rate
    name = "Test Rate"
    duration_days = 30
    cost = 9.99
    
    rate = await service.create_rate(name, duration_days, cost)
    assert rate.name == name
    assert rate.duration_days == duration_days
    assert rate.cost == cost
    assert rate.active is True
    
    # Test validation errors
    with pytest.raises(ServiceError):
        await service.create_rate("", duration_days, cost)  # Empty name
    
    with pytest.raises(ServiceError):
        await service.create_rate(name, 0, cost)  # Zero duration
    
    with pytest.raises(ServiceError):
        await service.create_rate(name, -1, cost)  # Negative duration
    
    with pytest.raises(ServiceError):
        await service.create_rate(name, duration_days, -1)  # Negative cost
    
    # Test getting a rate
    retrieved_rate = await service.get_rate(rate.rate_id)
    assert retrieved_rate is not None
    assert retrieved_rate.name == name
    
    # Test getting non-existent rate
    non_existent = await service.get_rate(99999)
    assert non_existent is None
    
    # Test getting all active rates
    active_rates = await service.get_all_active_rates()
    assert len(active_rates) >= 1
    assert any(r.rate_id == rate.rate_id for r in active_rates)
    
    # Test updating a rate
    updated_rate = await service.update_rate(
        rate.rate_id,
        name="Updated Rate",
        duration_days=60,
        cost=19.99
    )
    assert updated_rate is not None
    assert updated_rate.name == "Updated Rate"
    assert updated_rate.duration_days == 60
    assert updated_rate.cost == 19.99
    
    # Test update validation
    with pytest.raises(ServiceError):
        await service.update_rate(rate.rate_id, name="")  # Empty name
    
    with pytest.raises(ServiceError):
        await service.update_rate(rate.rate_id, duration_days=0)  # Zero duration
    
    with pytest.raises(ServiceError):
        await service.update_rate(rate.rate_id, cost=-1)  # Negative cost
    
    # Test deactivating a rate
    success = await service.deactivate_rate(rate.rate_id)
    assert success is True
    
    deactivated_rate = await service.get_rate(rate.rate_id)
    assert deactivated_rate.active is False
    
    # Test deactivating non-existent rate
    non_existent_deactivate = await service.deactivate_rate(99999)
    assert non_existent_deactivate is False
    
    # Verify not in active rates
    active_rates = await service.get_all_active_rates()
    assert not any(r.rate_id == rate.rate_id for r in active_rates)


@pytest.mark.asyncio
async def test_token_service(initialized_database, test_rate, test_admin, test_user):
    """Test the token service functionality."""
    service = TokenService()
    
    # Test generating a token
    token = await service.generate_token(test_rate.rate_id, test_admin.user_id)
    assert token.token_id is not None
    assert token.rate_id == test_rate.rate_id
    assert token.created_by == test_admin.user_id
    assert token.expires_at is not None
    assert token.used_by is None
    
    # Test custom duration
    custom_duration = 60
    custom_token = await service.generate_token(
        test_rate.rate_id, 
        test_admin.user_id,
        custom_duration
    )
    expected_expiry = datetime.now() + timedelta(days=custom_duration)
    assert custom_token.expires_at.date() == expected_expiry.date()
    
    # Test validation errors
    with pytest.raises(ServiceError):
        await service.generate_token(99999, test_admin.user_id)  # Non-existent rate
    
    with pytest.raises(ServiceError):
        await service.generate_token(test_rate.rate_id, test_admin.user_id, -1)  # Negative duration
    
    # Test validating a token
    valid_token = await service.validate_token(token.token_id)
    assert valid_token is not None
    assert valid_token.token_id == token.token_id
    
    # Test validating non-existent token
    non_existent_token = await service.validate_token("NONEXISTENT")
    assert non_existent_token is None
    
    # Test using a token
    used_token = await service.use_token(token.token_id, test_user.user_id)
    assert used_token is not None
    assert used_token.used_by == test_user.user_id
    assert used_token.used_at is not None
    
    # Test validating used token
    used_token_validation = await service.validate_token(token.token_id)
    assert used_token_validation is None
    
    # Test using already used token
    reused_token = await service.use_token(token.token_id, 99999)
    assert reused_token is None
    
    # Test using non-existent token
    non_existent_use = await service.use_token("NONEXISTENT", test_user.user_id)
    assert non_existent_use is None
    
    # Test expired token
    # Create token that's already expired
    expired_date = datetime.now() - timedelta(days=1)
    expired_token = await Token.create(
        "EXPIREDTOKEN", 
        test_rate.rate_id, 
        test_admin.user_id,
        expired_date
    )
    
    expired_token_validation = await service.validate_token(expired_token.token_id)
    assert expired_token_validation is None
    
    # Test get unused tokens
    unused_tokens = await service.get_unused_tokens()
    assert any(t.token_id == custom_token.token_id for t in unused_tokens)
    assert not any(t.token_id == token.token_id for t in unused_tokens)


@pytest.mark.asyncio
async def test_channel_service(initialized_database, mock_bot, test_user, test_token):
    """Test the channel service functionality."""
    service = ChannelService(mock_bot)
    token_service = TokenService()
    
    # Test processing free channel join
    await service.process_free_channel_join(test_user.user_id, "testuser")
    
    # Verify membership was created
    free_membership = await Membership.get(test_user.user_id, "free")
    assert free_membership is not None
    assert free_membership.channel_type == "free"
    
    # Test processing VIP channel join with valid token
    success, error = await service.process_vip_channel_join(
        test_user.user_id,
        test_token.token_id,
        "testuser"
    )
    assert success is True
    assert error is None
    
    # Verify membership was created
    vip_membership = await Membership.get(test_user.user_id, "vip")
    assert vip_membership is not None
    assert vip_membership.channel_type == "vip"
    assert vip_membership.expires_at is not None
    
    # Verify token was used
    used_token = await Token.get_by_id(test_token.token_id)
    assert used_token.used_by == test_user.user_id
    assert used_token.used_at is not None
    
    # Test processing VIP channel join with invalid token
    success, error = await service.process_vip_channel_join(
        99999,
        "INVALIDTOKEN",
        "anotheruser"
    )
    assert success is False
    assert error is not None
    
    # Test expiring memberships
    # Create a membership expiring in exactly N days
    specific_expiry = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    specific_expiry = specific_expiry + timedelta(days=3)
    await Membership.create(54321, "vip", specific_expiry)
    
    expiring_memberships = await service.get_expiring_memberships(3)
    assert len(expiring_memberships) >= 1
    assert any(m.user_id == 54321 for m in expiring_memberships)
    
    # Test expired memberships
    # Create an expired membership
    expired_date = datetime.now() - timedelta(days=1)
    await Membership.create(98765, "vip", expired_date)
    
    expired_memberships = await service.get_expired_memberships()
    assert len(expired_memberships) >= 1
    assert any(m.user_id == 98765 for m in expired_memberships)
    
    # Test sending expiration reminder
    expiring = await Membership.get(54321, "vip")
    await service.send_expiration_reminder(expiring)
    
    # Verify reminder was marked as sent
    updated_expiring = await Membership.get(54321, "vip")
    assert updated_expiring.reminder_sent is True
    
    # Test removing expired membership
    expired = await Membership.get(98765, "vip")
    await service.remove_expired_membership(expired)
    
    # Verify membership was removed
    removed = await Membership.get(98765, "vip")
    assert removed is None