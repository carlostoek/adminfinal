"""
Utility for managing configurable delays.
"""
import asyncio
import logging
from typing import Dict, Optional

logger = logging.getLogger(__name__)


class DelayManager:
    """
    Utility class for managing configurable delays for operations.
    Prevents race conditions by tracking ongoing operations.
    """
    
    def __init__(self) -> None:
        """Initialize the delay manager."""
        self.ongoing_operations: Dict[str, asyncio.Task] = {}
    
    async def execute_with_delay(
        self, 
        operation_id: str,
        operation: callable,
        delay_seconds: int,
        *args,
        **kwargs
    ) -> None:
        """
        Execute an operation after a delay.
        
        Args:
            operation_id: Unique identifier for the operation
            operation: The async function to execute
            delay_seconds: Delay in seconds before execution
            *args: Arguments to pass to the operation
            **kwargs: Keyword arguments to pass to the operation
        """
        # Cancel existing operation with the same ID if exists
        if operation_id in self.ongoing_operations:
            if not self.ongoing_operations[operation_id].done():
                logger.info(f"Cancelling existing delayed operation: {operation_id}")
                self.ongoing_operations[operation_id].cancel()
        
        # Create new delayed task
        task = asyncio.create_task(self._delayed_execution(
            operation_id, operation, delay_seconds, *args, **kwargs
        ))
        self.ongoing_operations[operation_id] = task
    
    async def _delayed_execution(
        self, 
        operation_id: str,
        operation: callable,
        delay_seconds: int,
        *args,
        **kwargs
    ) -> None:
        """
        Internal method for delayed execution.
        
        Args:
            operation_id: Unique identifier for the operation
            operation: The async function to execute
            delay_seconds: Delay in seconds before execution
            *args: Arguments to pass to the operation
            **kwargs: Keyword arguments to pass to the operation
        """
        try:
            logger.info(f"Scheduling operation {operation_id} with {delay_seconds}s delay")
            await asyncio.sleep(delay_seconds)
            logger.info(f"Executing delayed operation: {operation_id}")
            await operation(*args, **kwargs)
        except asyncio.CancelledError:
            logger.info(f"Delayed operation cancelled: {operation_id}")
        except Exception as e:
            logger.error(f"Error in delayed operation {operation_id}: {str(e)}")
        finally:
            # Clean up
            if operation_id in self.ongoing_operations:
                del self.ongoing_operations[operation_id]
    
    def cancel_operation(self, operation_id: str) -> bool:
        """
        Cancel a scheduled operation.
        
        Args:
            operation_id: The operation ID to cancel
            
        Returns:
            True if operation was cancelled, False if not found
        """
        if operation_id in self.ongoing_operations:
            if not self.ongoing_operations[operation_id].done():
                self.ongoing_operations[operation_id].cancel()
                logger.info(f"Cancelled delayed operation: {operation_id}")
                return True
        return False
    
    def get_pending_operations(self) -> Dict[str, asyncio.Task]:
        """
        Get all pending operations.
        
        Returns:
            Dictionary of operation IDs to tasks
        """
        return {
            op_id: task for op_id, task in self.ongoing_operations.items() 
            if not task.done()
        }