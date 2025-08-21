"""
Data models for the application.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional

from admin_bot.data.database import Database


@dataclass
class User:
    """User entity representing a Telegram user."""
    user_id: int
    username: Optional[str] = None
    join_date: Optional[datetime] = None
    status: str = "active"
    
    @classmethod
    async def create(cls, user_id: int, username: Optional[str] = None) -> "User":
        """Create a new user or get existing one."""
        query = """
        INSERT INTO users (user_id, username)
        VALUES (?, ?)
        ON CONFLICT (user_id) 
        DO UPDATE SET username = ?
        """
        await Database.execute(query, (user_id, username, username))
        return await cls.get_by_id(user_id)
    
    @classmethod
    async def get_by_id(cls, user_id: int) -> Optional["User"]:
        """Get a user by ID."""
        query = "SELECT * FROM users WHERE user_id = ?"
        result = await Database.fetch_one(query, (user_id,))
        if not result:
            return None
        
        return cls(
            user_id=result["user_id"],
            username=result["username"],
            join_date=datetime.fromisoformat(result["join_date"]) if result["join_date"] else None,
            status=result["status"]
        )
    
    @classmethod
    async def get_all(cls) -> List["User"]:
        """Get all users."""
        query = "SELECT * FROM users"
        results = await Database.fetch_all(query)
        return [
            cls(
                user_id=result["user_id"],
                username=result["username"],
                join_date=datetime.fromisoformat(result["join_date"]) if result["join_date"] else None,
                status=result["status"]
            )
            for result in results
        ]
    
    async def update_status(self, status: str) -> None:
        """Update user status."""
        query = "UPDATE users SET status = ? WHERE user_id = ?"
        await Database.execute(query, (status, self.user_id))
        self.status = status


@dataclass
class Rate:
    """VIP rate configuration."""
    name: str
    duration_days: int
    cost: float
    rate_id: Optional[int] = None
    active: bool = True
    created_at: Optional[datetime] = None
    
    @classmethod
    async def create(cls, name: str, duration_days: int, cost: float) -> "Rate":
        """Create a new rate."""
        query = """
        INSERT INTO rates (name, duration_days, cost, active)
        VALUES (?, ?, ?, 1)
        """
        await Database.execute(query, (name, duration_days, cost))
        
        # Get the created rate
        query = "SELECT * FROM rates WHERE name = ? ORDER BY rate_id DESC LIMIT 1"
        result = await Database.fetch_one(query, (name,))
        
        return cls(
            rate_id=result["rate_id"],
            name=result["name"],
            duration_days=result["duration_days"],
            cost=result["cost"],
            active=bool(result["active"]),
            created_at=datetime.fromisoformat(result["created_at"]) if result["created_at"] else None
        )
    
    @classmethod
    async def get_by_id(cls, rate_id: int) -> Optional["Rate"]:
        """Get a rate by ID."""
        query = "SELECT * FROM rates WHERE rate_id = ?"
        result = await Database.fetch_one(query, (rate_id,))
        if not result:
            return None
        
        return cls(
            rate_id=result["rate_id"],
            name=result["name"],
            duration_days=result["duration_days"],
            cost=result["cost"],
            active=bool(result["active"]),
            created_at=datetime.fromisoformat(result["created_at"]) if result["created_at"] else None
        )
    
    @classmethod
    async def get_all_active(cls) -> List["Rate"]:
        """Get all active rates."""
        query = "SELECT * FROM rates WHERE active = 1"
        results = await Database.fetch_all(query)
        return [
            cls(
                rate_id=result["rate_id"],
                name=result["name"],
                duration_days=result["duration_days"],
                cost=result["cost"],
                active=bool(result["active"]),
                created_at=datetime.fromisoformat(result["created_at"]) if result["created_at"] else None
            )
            for result in results
        ]
    
    async def update(self) -> None:
        """Update rate details."""
        query = """
        UPDATE rates 
        SET name = ?, duration_days = ?, cost = ?, active = ?
        WHERE rate_id = ?
        """
        await Database.execute(
            query, 
            (self.name, self.duration_days, self.cost, int(self.active), self.rate_id)
        )
    
    async def deactivate(self) -> None:
        """Deactivate a rate."""
        self.active = False
        await self.update()


@dataclass
class Token:
    """VIP access token."""
    token_id: str
    rate_id: int
    created_by: int
    created_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    used_by: Optional[int] = None
    used_at: Optional[datetime] = None
    
    @classmethod
    async def create(cls, token_id: str, rate_id: int, created_by: int, expires_at: Optional[datetime] = None) -> "Token":
        """Create a new token."""
        query = """
        INSERT INTO tokens (token_id, rate_id, created_by, expires_at)
        VALUES (?, ?, ?, ?)
        """
        await Database.execute(query, (token_id, rate_id, created_by, expires_at.isoformat() if expires_at else None))
        return await cls.get_by_id(token_id)
    
    @classmethod
    async def get_by_id(cls, token_id: str) -> Optional["Token"]:
        """Get a token by ID."""
        query = "SELECT * FROM tokens WHERE token_id = ?"
        result = await Database.fetch_one(query, (token_id,))
        if not result:
            return None
        
        return cls(
            token_id=result["token_id"],
            rate_id=result["rate_id"],
            created_by=result["created_by"],
            created_at=datetime.fromisoformat(result["created_at"]) if result["created_at"] else None,
            expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
            used_by=result["used_by"],
            used_at=datetime.fromisoformat(result["used_at"]) if result["used_at"] else None
        )
    
    async def mark_as_used(self, user_id: int) -> None:
        """Mark token as used by a user."""
        now = datetime.now()
        query = """
        UPDATE tokens
        SET used_by = ?, used_at = ?
        WHERE token_id = ?
        """
        await Database.execute(query, (user_id, now.isoformat(), self.token_id))
        self.used_by = user_id
        self.used_at = now
    
    @classmethod
    async def get_unused_tokens(cls) -> List["Token"]:
        """Get all unused tokens."""
        query = "SELECT * FROM tokens WHERE used_by IS NULL"
        results = await Database.fetch_all(query)
        return [
            cls(
                token_id=result["token_id"],
                rate_id=result["rate_id"],
                created_by=result["created_by"],
                created_at=datetime.fromisoformat(result["created_at"]) if result["created_at"] else None,
                expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
                used_by=result["used_by"],
                used_at=datetime.fromisoformat(result["used_at"]) if result["used_at"] else None
            )
            for result in results
        ]


@dataclass
class Membership:
    """User channel membership."""
    user_id: int
    channel_type: str  # "free" or "vip"
    joined_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    reminder_sent: bool = False
    
    @classmethod
    async def create(
        cls, 
        user_id: int, 
        channel_type: str,
        expires_at: Optional[datetime] = None
    ) -> "Membership":
        """Create a new membership."""
        query = """
        INSERT INTO memberships (user_id, channel_type, expires_at, reminder_sent)
        VALUES (?, ?, ?, 0)
        ON CONFLICT (user_id, channel_type)
        DO UPDATE SET expires_at = ?, reminder_sent = 0
        """
        expires_str = expires_at.isoformat() if expires_at else None
        await Database.execute(query, (user_id, channel_type, expires_str, expires_str))
        return await cls.get(user_id, channel_type)
    
    @classmethod
    async def get(cls, user_id: int, channel_type: str) -> Optional["Membership"]:
        """Get a membership by user ID and channel type."""
        query = "SELECT * FROM memberships WHERE user_id = ? AND channel_type = ?"
        result = await Database.fetch_one(query, (user_id, channel_type))
        if not result:
            return None
        
        return cls(
            user_id=result["user_id"],
            channel_type=result["channel_type"],
            joined_at=datetime.fromisoformat(result["joined_at"]) if result["joined_at"] else None,
            expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
            reminder_sent=bool(result["reminder_sent"])
        )
    
    @classmethod
    async def get_expiring_memberships(cls, days_before: int) -> List["Membership"]:
        """Get memberships expiring in the given number of days."""
        now = datetime.now()
        target_date = now.replace(hour=0, minute=0, second=0, microsecond=0)
        target_date = target_date.replace(day=target_date.day + days_before)
        
        query = """
        SELECT * FROM memberships 
        WHERE expires_at IS NOT NULL 
        AND date(expires_at) = date(?) 
        AND reminder_sent = 0
        """
        
        results = await Database.fetch_all(query, (target_date.isoformat(),))
        return [
            cls(
                user_id=result["user_id"],
                channel_type=result["channel_type"],
                joined_at=datetime.fromisoformat(result["joined_at"]) if result["joined_at"] else None,
                expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
                reminder_sent=bool(result["reminder_sent"])
            )
            for result in results
        ]
    
    @classmethod
    async def get_expired_memberships(cls) -> List["Membership"]:
        """Get expired memberships."""
        now = datetime.now()
        
        query = """
        SELECT * FROM memberships 
        WHERE expires_at IS NOT NULL 
        AND expires_at < ?
        """
        
        results = await Database.fetch_all(query, (now.isoformat(),))
        return [
            cls(
                user_id=result["user_id"],
                channel_type=result["channel_type"],
                joined_at=datetime.fromisoformat(result["joined_at"]) if result["joined_at"] else None,
                expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
                reminder_sent=bool(result["reminder_sent"])
            )
            for result in results
        ]
    
    async def mark_reminder_sent(self) -> None:
        """Mark that a reminder has been sent for this membership."""
        query = """
        UPDATE memberships
        SET reminder_sent = 1
        WHERE user_id = ? AND channel_type = ?
        """
        await Database.execute(query, (self.user_id, self.channel_type))
        self.reminder_sent = True
    
    async def remove(self) -> None:
        """Remove a membership."""
        query = "DELETE FROM memberships WHERE user_id = ? AND channel_type = ?"
        await Database.execute(query, (self.user_id, self.channel_type))
    
    @classmethod
    async def get_all_by_type(cls, channel_type: str) -> List["Membership"]:
        """Get all memberships of a specific type."""
        query = "SELECT * FROM memberships WHERE channel_type = ?"
        results = await Database.fetch_all(query, (channel_type,))
        return [
            cls(
                user_id=result["user_id"],
                channel_type=result["channel_type"],
                joined_at=datetime.fromisoformat(result["joined_at"]) if result["joined_at"] else None,
                expires_at=datetime.fromisoformat(result["expires_at"]) if result["expires_at"] else None,
                reminder_sent=bool(result["reminder_sent"])
            )
            for result in results
        ]