"""Database management with connection pooling and migrations."""

import logging
from typing import Optional, AsyncGenerator, List, Dict, Any, Tuple
from contextlib import asynccontextmanager  # FIXED: Correct import
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine
import asyncio

from src.core.config import DatabaseConfig
from src.models.user import Base, User, Transaction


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
                connect_args={"check_same_thread": False}
                if "sqlite" in self.config.url else {})

            # Create session factory
            self.session_factory = async_sessionmaker(self.engine,
                                                      class_=AsyncSession,
                                                      expire_on_commit=False)

            # Create tables including additional tables
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)

                # Create monthly_stats table for gambling
                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS monthly_stats (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        user_id INTEGER NOT NULL,
                        month TEXT NOT NULL,
                        wins INTEGER DEFAULT 0,
                        losses INTEGER DEFAULT 0,
                        games_played INTEGER DEFAULT 0,
                        UNIQUE(user_id, month)
                    )
                '''))

                # Create additional tables for shop functionality
                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS nickname_locks (
                        user_id INTEGER PRIMARY KEY,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                        expires_at TIMESTAMP NULL
                    )
                '''))

                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS temp_admins (
                        user_id INTEGER PRIMARY KEY,
                        expires_at DATETIME,
                        guild_id INTEGER,
                        granted_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                '''))

                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS name_change_cards (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        owner_id INTEGER,
                        target_id INTEGER,
                        original_nickname TEXT,
                        new_nickname TEXT,
                        expires_at DATETIME,
                        guild_id INTEGER,
                        used_at DATETIME DEFAULT CURRENT_TIMESTAMP
                    )
                '''))

                # Create table for name change card ownership
                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS name_change_card_ownership (
                        user_id INTEGER PRIMARY KEY,
                        purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                '''))

                # Create table for nickname lock ownership
                await conn.execute(
                    text('''
                    CREATE TABLE IF NOT EXISTS nickname_lock_ownership (
                        user_id INTEGER PRIMARY KEY,
                        purchased_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                '''))

            self.logger.info("✅ Database initialized successfully")

        except Exception as e:
            self.logger.exception(f"❌ Database initialization failed: {e}")
            raise

    @asynccontextmanager
    async def get_session(
        self
    ) -> AsyncGenerator[AsyncSession, None]:  # FIXED: Added async keyword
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
            finally:
                await session.close()

    async def get_user(self, user_id: int, retry_count: int = 3) -> User:
        """Get or create a user with retry logic."""
        for attempt in range(retry_count):
            try:
                async with self.get_session() as session:
                    result = await session.execute(
                        select(User).where(User.id == user_id))
                    user = result.scalar_one_or_none()

                    if user is None:
                        user = User(id=user_id)
                        session.add(user)
                        await session.commit()
                        await session.refresh(user)
                        self.logger.info(f"Created new user: {user_id}")

                    return user
            except Exception as e:
                self.logger.warning(f"Database attempt {attempt + 1} failed for user {user_id}: {e}")
                if attempt == retry_count - 1:
                    self.logger.error(f"Failed to get user {user_id} after {retry_count} attempts")
                    # Return a default user in case of final failure
                    return User(id=user_id, balance=0, spirit_points=0, daily_streak=0, last_daily=None)
                await asyncio.sleep(0.5 * (attempt + 1))  # Exponential backoff

        return User(id=user_id, balance=0, spirit_points=0, daily_streak=0, last_daily=None)

    async def create_user(self, user_id: int, guild_id: int) -> User:
        """Create a new user."""
        try:
            async with self.get_session() as session:
                user = User(
                    id=user_id,
                    balance=1000,  # Starting balance
                    spirit_points=100,  # Starting SP
                    daily_streak=0,
                    last_daily=None)
                session.add(user)
                await session.commit()
                await session.refresh(user)
                self.logger.info(f"✅ Created new user {user_id}")
                return user
        except Exception as e:
            self.logger.error(f"❌ Error creating user {user_id}: {e}")
            # Return a default user if creation fails
            return User(id=user_id,
                        balance=1000,
                        spirit_points=100,
                        daily_streak=0,
                        last_daily=None)

    async def update_user(self, user: User) -> None:
        """Update user in database."""
        async with self.get_session() as session:
            session.add(user)

    async def add_transaction(self,
                              user_id: int,
                              transaction_type: str,
                              amount: int,
                              currency: str,
                              description: Optional[str] = None) -> None:
        """Add transaction record."""
        async with self.get_session() as session:
            transaction = Transaction(user_id=user_id,
                                      transaction_type=transaction_type,
                                      amount=amount,
                                      currency=currency,
                                      description=description)
            session.add(transaction)

    # ===== NICKNAME LOCK FUNCTIONS =====
    async def add_nickname_lock_ownership(self, user_id: int) -> bool:
        """Add nickname lock ownership for user (purchase from shop)."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('INSERT OR REPLACE INTO nickname_lock_ownership (user_id, purchased_at) VALUES (:user_id, :purchased_at)'),
                    {'user_id': user_id, 'purchased_at': datetime.now(timezone.utc).isoformat()})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error adding nickname lock ownership: {e}")
            return False

    async def has_nickname_lock_item(self, user_id: int) -> bool:
        """Check if user owns a nickname lock item."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text('SELECT user_id FROM nickname_lock_ownership WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return result.fetchone() is not None
        except Exception as e:
            self.logger.error(f"❌ Error checking nickname lock ownership: {e}")
            return False

    async def remove_nickname_lock_ownership(self, user_id: int) -> bool:
        """Remove nickname lock ownership (consume the item)."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('DELETE FROM nickname_lock_ownership WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error removing nickname lock ownership: {e}")
            return False

    async def add_nickname_lock(self, user_id: int, duration_hours: int = 24*7) -> bool:
        """Add active nickname lock protection with a duration (used when !lockname is executed)."""
        expires_at = datetime.now(timezone.utc) + timedelta(hours=duration_hours)
        try:
            async with self.get_session() as session:
                await session.execute(
                    text(
                        'INSERT OR REPLACE INTO nickname_locks (user_id, expires_at) VALUES (:user_id, :expires_at)'
                    ), {'user_id': user_id, 'expires_at': expires_at.isoformat()})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error adding nickname lock for user {user_id}: {e}")
            return False

    async def remove_nickname_lock(self, user_id: int) -> bool:
        """Remove nickname lock for user."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text(
                        'DELETE FROM nickname_locks WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error removing nickname lock: {e}")
            return False

    async def is_nickname_locked(self, user_id: int) -> bool:
        """Check if user has nickname lock and if it's still active."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT user_id, expires_at FROM nickname_locks WHERE user_id = :user_id'
                    ), {'user_id': user_id})
                lock_info = result.fetchone()
                if lock_info:
                    user_id, expires_at_str = lock_info
                    if expires_at_str:
                        expires_at = datetime.fromisoformat(expires_at_str)
                        return datetime.now(timezone.utc) < expires_at
                    else: # If expires_at is NULL, it means it's a permanent lock or not yet set properly
                        return True # Consider it locked if no expiry is set
                return False
        except Exception as e:
            self.logger.error(f"❌ Error checking nickname lock for user {user_id}: {e}")
            return False

    async def get_expired_nickname_locks(self) -> List[int]:
        """Get all expired nickname locks."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT user_id FROM nickname_locks WHERE expires_at IS NOT NULL AND expires_at < :now'
                    ), {'now': datetime.now(timezone.utc).isoformat()})
                rows = result.fetchall()
                return [int(row[0]) for row in rows if len(row) >= 1]
        except Exception as e:
            self.logger.error(f"❌ Error getting expired nickname locks: {e}")
            return []


    # ===== TEMP ADMIN FUNCTIONS =====
    async def add_temp_admin(self, user_id: int, expires_at: str,
                             guild_id: int) -> bool:
        """Add temporary admin record."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('''INSERT OR REPLACE INTO temp_admins 
                           (user_id, expires_at, guild_id) VALUES (:user_id, :expires_at, :guild_id)'''
                         ), {
                             'user_id': user_id,
                             'expires_at': expires_at,
                             'guild_id': guild_id
                         })
                return True
        except Exception as e:
            self.logger.error(f"❌ Error adding temp admin: {e}")
            return False

    async def get_expired_temp_admins(self) -> List[Tuple[int, int]]:
        """Get all expired temporary admin records."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT user_id, guild_id FROM temp_admins WHERE expires_at < :now'
                    ), {'now': datetime.now(timezone.utc).isoformat()})
                rows = result.fetchall()
                return [(int(row[0]), int(row[1])) for row in rows
                        if len(row) >= 2]
        except Exception as e:
            self.logger.error(f"❌ Error getting expired temp admins: {e}")
            return []

    async def remove_temp_admin(self, user_id: int) -> bool:
        """Remove temporary admin record."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('DELETE FROM temp_admins WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error removing temp admin: {e}")
            return False

    # ===== GAMBLING STATS FUNCTIONS =====
    async def update_gambling_stats(self,
                                    user_id: int,
                                    month: Optional[str] = None,
                                    wins: int = 0,
                                    losses: int = 0) -> bool:
        """Update monthly gambling statistics."""
        if not month:
            month = datetime.now(timezone.utc).strftime("%Y-%m")

        try:
            async with self.get_session() as session:
                # Fetch current stats to correctly increment
                current_stats_result = await session.execute(
                    text(
                        'SELECT wins, losses, games_played FROM monthly_stats WHERE user_id = :user_id AND month = :month'
                    ), {
                        'user_id': user_id,
                        'month': month
                    })
                current_stats = current_stats_result.fetchone()

                current_wins = current_stats[
                    0] if current_stats and current_stats is not None else 0
                current_losses = current_stats[
                    1] if current_stats and current_stats[1] is not None else 0
                current_games = current_stats[
                    2] if current_stats and current_stats[2] is not None else 0

                new_wins = current_wins + wins
                new_losses = current_losses + losses
                new_games = current_games + 1  # Always increment games_played by 1 for each stat update

                await session.execute(
                    text('''INSERT OR REPLACE INTO monthly_stats 
                           (user_id, month, wins, losses, games_played) 
                           VALUES (:user_id, :month, :wins, :losses, :games_played)'''
                         ), {
                             'user_id': user_id,
                             'month': month,
                             'wins': new_wins,
                             'losses': new_losses,
                             'games_played': new_games
                         })
                return True
        except Exception as e:
            self.logger.error(
                f"❌ Error updating gambling stats for user {user_id} in month {month}: {e}"
            )
            return False

    # ===== LEADERBOARD FUNCTIONS =====
    async def get_leaderboard(self,
                              field: str = 'balance',
                              limit: int = 10) -> List[Dict[str, Any]]:
        """Get leaderboard data with SQL injection protection."""
        try:
            async with self.get_session() as session:
                # Whitelist allowed fields to prevent SQL injection
                allowed_fields = {'balance': 'balance', 'spirit_points': 'spirit_points'}
                if field not in allowed_fields:
                    raise ValueError(f"Invalid field: {field}")

                safe_field = allowed_fields[field]
                result = await session.execute(
                    text(f'SELECT id, {safe_field} FROM users ORDER BY {safe_field} DESC LIMIT :limit'),
                    {'limit': limit})

                rows = result.fetchall()
                return [{
                    'user_id': str(row[0]),
                    field: int(row[1])
                } for row in rows if len(row) >= 2]

        except Exception as e:
            self.logger.error(
                f"❌ Error getting leaderboard for field {field}: {e}")
            return []

    async def get_monthly_gambling_stats(
            self,
            month: Optional[str] = None,
            order_by: str = 'losses',
            limit: int = 10) -> List[Dict[str, Any]]:
        """Get monthly gambling statistics leaderboard."""
        if not month:
            month = datetime.now(timezone.utc).strftime("%Y-%m")

        try:
            async with self.get_session() as session:
                # Validate order_by to prevent SQL injection
                valid_columns = {'wins': 'wins', 'losses': 'losses', 'games_played': 'games_played'}
                if order_by not in valid_columns:
                    order_by = 'losses'

                safe_column = valid_columns[order_by]
                result = await session.execute(
                    text(f'SELECT user_id, wins, losses, games_played FROM monthly_stats WHERE month = :month ORDER BY {safe_column} DESC LIMIT :limit'),
                    {'month': month, 'limit': limit})

                rows = result.fetchall()
                return [{
                    'user_id': str(row[0]),
                    'wins': int(row[1]),
                    'losses': int(row[2]),
                    'games_played': int(row[3])
                } for row in rows if len(row) >= 4]
        except Exception as e:
            self.logger.error(
                f"❌ Error getting gambling stats for month {month} ordered by {order_by}: {e}")
            return []

    # ===== NAME CHANGE FUNCTIONS =====
    async def add_name_change_card(self, owner_id: int, target_id: int,
                                   original_nick: str, new_nick: str,
                                   expires_at: str, guild_id: int) -> bool:
        """Add name change card usage record."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('''INSERT INTO name_change_cards 
                           (owner_id, target_id, original_nickname, new_nickname, expires_at, guild_id)
                           VALUES (:owner_id, :target_id, :original_nick, :new_nick, :expires_at, :guild_id)'''
                         ), {
                             'owner_id': owner_id,
                             'target_id': target_id,
                             'original_nick': original_nick,
                             'new_nick': new_nick,
                             'expires_at': expires_at,
                             'guild_id': guild_id
                         })
                return True
        except Exception as e:
            self.logger.error(
                f"❌ Error adding name change card for target {target_id}: {e}")
            return False

    async def get_expired_name_changes(self) -> List[Tuple[int, str, int]]:
        """Get all expired name change records."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT target_id, original_nickname, guild_id FROM name_change_cards WHERE expires_at < :now'
                    ), {'now': datetime.now(timezone.utc).isoformat()})
                rows = result.fetchall()
                return [(int(row[0]), str(row[1]), int(row[2])) for row in rows
                        if len(row) >= 3]
        except Exception as e:
            self.logger.error(f"❌ Error getting expired name changes: {e}")
            return []

    async def remove_name_change_record(self, target_id: int,
                                        guild_id: int) -> bool:
        """Remove name change record after revert."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text(
                        'DELETE FROM name_change_cards WHERE target_id = :target_id AND guild_id = :guild_id'
                    ), {
                        'target_id': target_id,
                        'guild_id': guild_id
                    })
                return True
        except Exception as e:
            self.logger.error(
                f"❌ Error removing name change record for target {target_id} in guild {guild_id}: {e}"
            )
            return False

    async def get_user_total_gambling_stats(self,
                                            user_id: int) -> Dict[str, int]:
        """Get user's total gambling statistics across all months."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT SUM(wins) as total_wins, SUM(losses) as total_losses, SUM(games_played) as total_games FROM monthly_stats WHERE user_id = :user_id'
                    ), {'user_id': user_id})
                row = result.fetchone()
                if row:
                    return {
                        'total_wins': int(row[0] or 0),
                        'total_losses': int(row[1] or 0),
                        'total_games': int(row[2] or 0)
                    }
                return {'total_wins': 0, 'total_losses': 0, 'total_games': 0}
        except Exception as e:
            self.logger.error(
                f"❌ Error getting user gambling stats for user {user_id}: {e}")
            return {'total_wins': 0, 'total_losses': 0, 'total_games': 0}

    async def update_balance(self, user_id: int, new_balance: int) -> bool:
        """Update user's balance."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text(
                        'UPDATE users SET balance = :balance WHERE id = :user_id'
                    ), {
                        'balance': new_balance,
                        'user_id': user_id
                    })
                return True
        except Exception as e:
            self.logger.error(
                f"❌ Error updating balance for user {user_id}: {e}")
            return False

    async def check_integrity(self) -> bool:
        """Check database integrity."""
        try:
            async with self.get_session() as session:
                await session.execute(text('SELECT 1'))
            return True
        except Exception as e:
            self.logger.error(f"Database integrity check failed: {e}")
            return False

    async def repair_database(self) -> bool:
        """Attempt to repair database."""
        try:
            await self.initialize()
            self.logger.info("Database repair initiated by re-initializing.")
            return True
        except Exception as e:
            self.logger.error(f"Database repair failed: {e}")
            return False

    async def close(self) -> None:
        """Close database connections."""
        if self.engine:
            await self.engine.dispose()
            self.logger.info("✅ Database connections closed")

    # ===== NEW ENHANCED METHODS =====
    async def get_all_users_with_sp_above(self,
                                          minimum_sp: int = 100
                                          ) -> List[Dict[str, Any]]:
        """Get all users with SP above threshold for monthly conversion."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT id, spirit_points, balance FROM users WHERE spirit_points > :min_sp'
                    ), {'min_sp': minimum_sp})
                rows = result.fetchall()
                return [{
                    'id': int(row[0]),
                    'spirit_points': int(row[1] or 0),
                    'balance': int(row[2] or 0)
                } for row in rows if len(row) >= 3]
        except Exception as e:
            self.logger.error(
                f"❌ Error getting users with SP above {minimum_sp}: {e}")
            return []

    async def cleanup_expired_temp_admins_transactional(
            self) -> List[Tuple[int, int]]:
        """Atomically get and remove expired temp admins to prevent race conditions."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT user_id, guild_id FROM temp_admins WHERE expires_at < :now'
                    ), {'now': datetime.now(timezone.utc).isoformat()})
                expired = result.fetchall()

                if expired:
                    await session.execute(
                        text(
                            'DELETE FROM temp_admins WHERE expires_at < :now'),
                        {'now': datetime.now(timezone.utc).isoformat()})

                return [(int(row[0]), int(row[1])) for row in expired
                        if len(row) >= 2]
        except Exception as e:
            self.logger.error(
                f"❌ Error in transactional temp admin cleanup: {e}")
            return []

    async def cleanup_expired_name_changes_transactional(
            self) -> List[Tuple[int, str, int]]:
        """Atomically get and remove expired name changes to prevent race conditions."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text(
                        'SELECT target_id, original_nickname, guild_id FROM name_change_cards WHERE expires_at < :now'
                    ), {'now': datetime.now(timezone.utc).isoformat()})
                expired = result.fetchall()

                if expired:
                    await session.execute(
                        text(
                            'DELETE FROM name_change_cards WHERE expires_at < :now'
                        ), {'now': datetime.now(timezone.utc).isoformat()})

                return [(int(row[0]), str(row[1]), int(row[2]))
                        for row in expired if len(row) >= 3]
        except Exception as e:
            self.logger.error(
                f"❌ Error in transactional name change cleanup: {e}")
            return []

    async def batch_update_users_for_conversion(
            self, user_updates: List[Dict[str, Any]]) -> bool:
        """Batch update users for monthly conversion with transaction safety."""
        try:
            async with self.get_session() as session:
                for user_data in user_updates:
                    await session.execute(
                        text(
                            'UPDATE users SET balance = :balance, spirit_points = 100 WHERE id = :user_id'
                        ), {
                            'balance': user_data['new_balance'],
                            'user_id': user_data['user_id']
                        })

                    await session.execute(
                        text('''INSERT INTO transactions 
                                 (user_id, transaction_type, amount, currency, description, created_at) 
                                 VALUES (:user_id, :type, :amount, :currency, :desc, :created_at)'''
                             ), {
                                 'user_id': user_data['user_id'],
                                 'type': 'monthly_conversion',
                                 'amount': user_data['converted_amount'],
                                 'currency': 'balance',
                                 'desc': 'Monthly SP to SS conversion',
                                 'created_at': datetime.now(timezone.utc)
                             })
                return True
        except Exception as e:
            self.logger.error(f"❌ Batch user update failed: {e}")
            return False

    # ===== NAME CHANGE CARD OWNERSHIP FUNCTIONS =====
    async def add_name_change_card_ownership(self, user_id: int) -> bool:
        """Add name change card ownership for user."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('INSERT OR REPLACE INTO name_change_card_ownership (user_id, purchased_at) VALUES (:user_id, :purchased_at)'),
                    {'user_id': user_id, 'purchased_at': datetime.now(timezone.utc).isoformat()})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error adding name change card ownership: {e}")
            return False

    async def has_name_change_card(self, user_id: int) -> bool:
        """Check if user owns a name change card."""
        try:
            async with self.get_session() as session:
                result = await session.execute(
                    text('SELECT user_id FROM name_change_card_ownership WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return result.fetchone() is not None
        except Exception as e:
            self.logger.error(f"❌ Error checking name change card ownership: {e}")
            return False

    async def remove_name_change_card_ownership(self, user_id: int) -> bool:
        """Remove name change card ownership (if implementing single-use cards)."""
        try:
            async with self.get_session() as session:
                await session.execute(
                    text('DELETE FROM name_change_card_ownership WHERE user_id = :user_id'),
                    {'user_id': user_id})
                return True
        except Exception as e:
            self.logger.error(f"❌ Error removing name change card ownership: {e}")
            return False