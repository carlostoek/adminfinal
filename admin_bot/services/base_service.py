"""
Base service class and common patterns.
"""
import logging
from typing import Any, Callable, TypeVar

T = TypeVar('T')

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)


class ServiceError(Exception):
    """Base exception for service-level errors."""
    pass


class BaseService:
    """Base service class with common utilities."""
    
    def __init__(self) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
    
    async def safe_execute(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """
        Execute a function safely, catching and logging exceptions.
        
        Args:
            func: The async function to execute
            *args: Arguments to pass to the function
            **kwargs: Keyword arguments to pass to the function
            
        Returns:
            The result of the function
            
        Raises:
            ServiceError: If an exception occurs during execution
        """
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            error_msg = f"Error executing {func.__name__}: {str(e)}"
            self.logger.error(error_msg)
            raise ServiceError(error_msg) from e