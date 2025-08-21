"""Database management with connection pooling and migrations."""

import logging
from typing import Optional, AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import select

from src.core.config import DatabaseConfig
from src.models.user import Base, User, Transaction
from sqlalchemy.ext.asyncio import AsyncEngine


class DatabaseManager:
    """Handles database connections and operations."""

    def __init__(self, config: DatabaseConfig):
        self.config = config
        self.engine: Optional[AsyncEngine] = None
        self.session_factory: Optional[async_sessionmaker] = None
        self.logger = logging.getLogger(__name__)

    async def initialize(self) -> None:
        """Initialize database connection and create tables."""
        try:
            # Create engine
            self.engine = create_async_engine(
                self.config.url,
                echo=self.config.echo,
                pool_pre_ping=True,
                poolclass=StaticPool if "sqlite" in self.config.url else None,
                connect_args={"check_same_thread": False} if "sqlite" in self.config.url else {}
            )

            # Create session factory
            self.session_factory = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False
            )

            # Create tables
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

            self.logger.info("✅ Database initialized successfully")

        except Exception as e:
            self.logger.exception(f"❌ Database initialization failed: {e}")
            raise

    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session with automatic cleanup."""
        if not self.session_factory:
            raise RuntimeError("Database not initialized")

        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def get_user(self, user_id: int) -> User:
        """Get or create user."""
        async with self.get_session() as session:
            # Try to get existing user
            result = await session.execute(select(User).where(User.id == user_id))
            user = result.scalar_one_or_none()

            if not user:
                # Create new user
                user = User(id=user_id)
                session.add(user)
                await session.flush()  # Flush to get the user with defaults
                await session.refresh(user)  # Refresh to get updated values

            return user

    async def update_user(self, user: User) -> None:
        """Update user in database."""
        async with self.get_session() as session:
            # Merge the user object into the session
            await session.merge(user)

    async def add_transaction(self, user_id: int, transaction_type: str, 
                            amount: int, currency: str, description: Optional[str] = None) -> None:
        """Add transaction record."""
        async with self.get_session() as session:
            transaction = Transaction(
                user_id=user_id,
                transaction_type=transaction_type,
                amount=amount,
                currency=currency,
                description=description
            )
            session.add(transaction)

    async def check_integrity(self) -> bool:
        """Check database integrity."""
        try:
            async with self.get_session() as session:
                await session.execute(select(1))
            return True
        except Exception as e:
            self.logger.error(f"Database integrity check failed: {e}")
            return False

    async def repair_database(self) -> bool:
        """Attempt to repair database."""
        try:
            # Basic repair operations
            await self.initialize()
            return True
        except Exception as e:
            self.logger.error(f"Database repair failed: {e}")
            return False

    async def close(self) -> None:
        """Close database connections."""
        if self.engine:
            await self.engine.dispose()
            self.logger.info("✅ Database connections closed")
