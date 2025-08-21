"""
Unit tests for utility classes.
"""
import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from admin_bot.utils.delay_manager import DelayManager


@pytest.mark.asyncio
async def test_delay_manager():
    """Test the delay manager utility."""
    manager = DelayManager()
    
    # Create a mock operation
    mock_operation = AsyncMock()
    
    # Execute with delay
    operation_id = "test_operation"
    delay_seconds = 0.1  # Use a short delay for testing
    args = ("arg1", "arg2")
    kwargs = {"kwarg1": "value1"}
    
    # Start the operation
    await manager.execute_with_delay(
        operation_id,
        mock_operation,
        delay_seconds,
        *args,
        **kwargs
    )
    
    # Verify operation is pending
    pending_ops = manager.get_pending_operations()
    assert operation_id in pending_ops
    
    # Wait for the operation to complete
    await asyncio.sleep(delay_seconds + 0.1)
    
    # Verify operation was called with correct arguments
    mock_operation.assert_called_once_with(*args, **kwargs)
    
    # Verify operation is no longer pending
    pending_ops = manager.get_pending_operations()
    assert operation_id not in pending_ops
    
    # Test cancelling an operation
    mock_operation.reset_mock()
    
    # Start a new operation with longer delay
    await manager.execute_with_delay(
        operation_id,
        mock_operation,
        0.5,  # Longer delay
        *args,
        **kwargs
    )
    
    # Verify operation is pending
    pending_ops = manager.get_pending_operations()
    assert operation_id in pending_ops
    
    # Cancel the operation
    success = manager.cancel_operation(operation_id)
    assert success is True
    
    # Wait to ensure operation doesn't run
    await asyncio.sleep(0.6)
    
    # Verify operation was not called
    mock_operation.assert_not_called()
    
    # Test replacing an existing operation
    mock_operation.reset_mock()
    
    # Start an operation
    await manager.execute_with_delay(
        operation_id,
        mock_operation,
        0.3,
        *args,
        **kwargs
    )
    
    # Immediately replace it with another operation
    new_mock_operation = AsyncMock()
    await manager.execute_with_delay(
        operation_id,
        new_mock_operation,
        0.1,
        *args,
        **kwargs
    )
    
    # Wait for both delays to complete
    await asyncio.sleep(0.4)
    
    # Verify only the new operation was called
    mock_operation.assert_not_called()
    new_mock_operation.assert_called_once_with(*args, **kwargs)
    
    # Test operation with exception
    error_operation = AsyncMock(side_effect=Exception("Test exception"))
    
    # The DelayManager should handle the exception without propagating it
    await manager.execute_with_delay(
        "error_operation",
        error_operation,
        0.1
    )
    
    # Wait for the operation to complete
    await asyncio.sleep(0.2)
    
    # Verify operation was called
    error_operation.assert_called_once()
    
    # Test cancelling non-existent operation
    success = manager.cancel_operation("non_existent")
    assert success is False