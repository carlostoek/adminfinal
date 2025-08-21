"""
Service for managing VIP rates.
"""
from typing import List, Optional

from admin_bot.data.models import Rate
from admin_bot.services.base_service import BaseService, ServiceError


class RateService(BaseService):
    """Service for managing VIP rate configurations."""
    
    async def create_rate(self, name: str, duration_days: int, cost: float) -> Rate:
        """
        Create a new VIP rate.
        
        Args:
            name: The name of the rate
            duration_days: Duration in days
            cost: Cost of the rate
            
        Returns:
            The created Rate object
            
        Raises:
            ServiceError: If the rate creation fails
        """
        # Validate inputs
        if not name:
            raise ServiceError("Rate name cannot be empty")
        
        if duration_days <= 0:
            raise ServiceError("Duration must be positive")
        
        if cost < 0:
            raise ServiceError("Cost cannot be negative")
        
        return await self.safe_execute(Rate.create, name, duration_days, cost)
    
    async def get_rate(self, rate_id: int) -> Optional[Rate]:
        """
        Get a rate by ID.
        
        Args:
            rate_id: The ID of the rate
            
        Returns:
            The Rate object or None if not found
            
        Raises:
            ServiceError: If the database operation fails
        """
        return await self.safe_execute(Rate.get_by_id, rate_id)
    
    async def get_all_active_rates(self) -> List[Rate]:
        """
        Get all active rates.
        
        Returns:
            List of active Rate objects
            
        Raises:
            ServiceError: If the database operation fails
        """
        return await self.safe_execute(Rate.get_all_active)
    
    async def update_rate(
        self, 
        rate_id: int, 
        name: Optional[str] = None,
        duration_days: Optional[int] = None,
        cost: Optional[float] = None,
        active: Optional[bool] = None
    ) -> Optional[Rate]:
        """
        Update a rate.
        
        Args:
            rate_id: The ID of the rate to update
            name: New name (optional)
            duration_days: New duration (optional)
            cost: New cost (optional)
            active: New active status (optional)
            
        Returns:
            The updated Rate object or None if not found
            
        Raises:
            ServiceError: If the update fails
        """
        rate = await self.get_rate(rate_id)
        if not rate:
            return None
        
        # Update fields if provided
        if name is not None:
            if not name:
                raise ServiceError("Rate name cannot be empty")
            rate.name = name
            
        if duration_days is not None:
            if duration_days <= 0:
                raise ServiceError("Duration must be positive")
            rate.duration_days = duration_days
            
        if cost is not None:
            if cost < 0:
                raise ServiceError("Cost cannot be negative")
            rate.cost = cost
            
        if active is not None:
            rate.active = active
        
        await self.safe_execute(rate.update)
        return rate
    
    async def deactivate_rate(self, rate_id: int) -> bool:
        """
        Deactivate a rate.
        
        Args:
            rate_id: The ID of the rate to deactivate
            
        Returns:
            True if successful, False if rate not found
            
        Raises:
            ServiceError: If the deactivation fails
        """
        rate = await self.get_rate(rate_id)
        if not rate:
            return False
        
        await self.safe_execute(rate.deactivate)
        return True