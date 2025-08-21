"""
Service for managing VIP access tokens.
"""
import secrets
import string
from datetime import datetime, timedelta
from typing import List, Optional

from admin_bot.data.models import Rate, Token, User
from admin_bot.services.base_service import BaseService, ServiceError


class TokenService(BaseService):
    """Service for managing VIP access tokens."""
    
    TOKEN_LENGTH = 16
    
    async def generate_token(
        self, 
        rate_id: int, 
        admin_id: int,
        custom_duration_days: Optional[int] = None
    ) -> Token:
        """
        Generate a new VIP access token.
        
        Args:
            rate_id: The ID of the rate to generate a token for
            admin_id: The ID of the admin generating the token
            custom_duration_days: Optional custom duration overriding the rate's duration
            
        Returns:
            The generated Token object
            
        Raises:
            ServiceError: If token generation fails
        """
        # Verify the rate exists
        rate = await Rate.get_by_id(rate_id)
        if not rate:
            raise ServiceError(f"Rate with ID {rate_id} not found")
        
        # Verify the admin exists
        admin = await User.get_by_id(admin_id)
        if not admin:
            # Create the admin user if they don't exist
            admin = await User.create(admin_id)
        
        # Generate a unique token
        token_id = await self._generate_unique_token()
        
        # Calculate expiration date
        duration = custom_duration_days if custom_duration_days is not None else rate.duration_days
        if duration <= 0:
            raise ServiceError("Duration must be positive")
        
        expires_at = datetime.now() + timedelta(days=duration)
        
        # Create the token
        return await self.safe_execute(
            Token.create,
            token_id=token_id,
            rate_id=rate_id,
            created_by=admin_id,
            expires_at=expires_at
        )
    
    async def _generate_unique_token(self) -> str:
        """
        Generate a unique token string.
        
        Returns:
            A unique token string
            
        Raises:
            ServiceError: If token generation fails after multiple attempts
        """
        alphabet = string.ascii_uppercase + string.digits
        max_attempts = 10
        
        for _ in range(max_attempts):
            # Generate a random token
            token = ''.join(secrets.choice(alphabet) for _ in range(self.TOKEN_LENGTH))
            
            # Check if token already exists
            existing = await Token.get_by_id(token)
            if not existing:
                return token
        
        raise ServiceError("Failed to generate a unique token after multiple attempts")
    
    async def validate_token(self, token_id: str) -> Optional[Token]:
        """
        Validate a token.
        
        Args:
            token_id: The token to validate
            
        Returns:
            The Token object if valid, None otherwise
            
        Raises:
            ServiceError: If token validation fails
        """
        token = await self.safe_execute(Token.get_by_id, token_id)
        
        if not token:
            return None
        
        # Check if token is already used
        if token.used_by is not None:
            return None
        
        # Check if token is expired
        if token.expires_at and token.expires_at < datetime.now():
            return None
        
        return token
    
    async def use_token(self, token_id: str, user_id: int) -> Optional[Token]:
        """
        Mark a token as used by a user.
        
        Args:
            token_id: The token to use
            user_id: The ID of the user using the token
            
        Returns:
            The updated Token object if successful, None otherwise
            
        Raises:
            ServiceError: If the operation fails
        """
        # Validate the token
        token = await self.validate_token(token_id)
        if not token:
            return None
        
        # Verify the user exists
        user = await User.get_by_id(user_id)
        if not user:
            # Create the user if they don't exist
            user = await User.create(user_id)
        
        # Mark the token as used
        await self.safe_execute(token.mark_as_used, user_id)
        
        return token
    
    async def get_unused_tokens(self) -> List[Token]:
        """
        Get all unused tokens.
        
        Returns:
            List of unused Token objects
            
        Raises:
            ServiceError: If the operation fails
        """
        return await self.safe_execute(Token.get_unused_tokens)