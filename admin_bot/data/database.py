"""
Database connection and migration management.
"""
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import aiosqlite

from admin_bot.config.settings import DATABASE_URL


class DatabaseError(Exception):
    """Base exception for database errors."""
    pass


class Database:
    """Manages database connections and operations."""
    
    @staticmethod
    async def _ensure_db_exists() -> None:
        """Create database file and parent directories if they don't exist."""
        db_path = Path(DATABASE_URL)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        if not db_path.exists():
            # Create empty file
            db_path.touch()
    
    @staticmethod
    async def _execute_schema() -> None:
        """Create database schema if it doesn't exist."""
        schema = """
        -- Users table
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT DEFAULT 'active'
        );
        
        -- Rates table
        CREATE TABLE IF NOT EXISTS rates (
            rate_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            duration_days INTEGER NOT NULL,
            cost REAL NOT NULL,
            active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        
        -- Tokens table
        CREATE TABLE IF NOT EXISTS tokens (
            token_id TEXT PRIMARY KEY,
            rate_id INTEGER NOT NULL,
            created_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            used_by INTEGER,
            used_at TIMESTAMP,
            FOREIGN KEY (rate_id) REFERENCES rates (rate_id),
            FOREIGN KEY (created_by) REFERENCES users (user_id),
            FOREIGN KEY (used_by) REFERENCES users (user_id)
        );
        
        -- Memberships table
        CREATE TABLE IF NOT EXISTS memberships (
            user_id INTEGER NOT NULL,
            channel_type TEXT NOT NULL,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            expires_at TIMESTAMP,
            reminder_sent BOOLEAN DEFAULT 0,
            PRIMARY KEY (user_id, channel_type),
            FOREIGN KEY (user_id) REFERENCES users (user_id)
        );
        """
        
        async with aiosqlite.connect(DATABASE_URL) as db:
            await db.executescript(schema)
            await db.commit()
    
    @classmethod
    async def initialize(cls) -> None:
        """Initialize the database with schema."""
        try:
            await cls._ensure_db_exists()
            await cls._execute_schema()
        except (sqlite3.Error, OSError) as e:
            raise DatabaseError(f"Failed to initialize database: {str(e)}") from e
    
    @staticmethod
    async def execute(
        query: str, 
        params: Optional[Union[Tuple[Any, ...], Dict[str, Any]]] = None
    ) -> None:
        """Execute a query without returning results."""
        try:
            async with aiosqlite.connect(DATABASE_URL) as db:
                await db.execute(query, params or ())
                await db.commit()
        except sqlite3.Error as e:
            raise DatabaseError(f"Query execution failed: {str(e)}") from e
    
    @staticmethod
    async def fetch_one(
        query: str, 
        params: Optional[Union[Tuple[Any, ...], Dict[str, Any]]] = None
    ) -> Optional[Dict[str, Any]]:
        """Execute a query and return the first result."""
        try:
            async with aiosqlite.connect(DATABASE_URL) as db:
                db.row_factory = sqlite3.Row
                cursor = await db.execute(query, params or ())
                row = await cursor.fetchone()
                return dict(row) if row else None
        except sqlite3.Error as e:
            raise DatabaseError(f"Query execution failed: {str(e)}") from e
    
    @staticmethod
    async def fetch_all(
        query: str, 
        params: Optional[Union[Tuple[Any, ...], Dict[str, Any]]] = None
    ) -> List[Dict[str, Any]]:
        """Execute a query and return all results."""
        try:
            async with aiosqlite.connect(DATABASE_URL) as db:
                db.row_factory = sqlite3.Row
                cursor = await db.execute(query, params or ())
                rows = await cursor.fetchall()
                return [dict(row) for row in rows]
        except sqlite3.Error as e:
            raise DatabaseError(f"Query execution failed: {str(e)}") from e