"""User and economy models using SQLAlchemy 2.0 typing."""

from datetime import datetime, timezone
from typing import Optional, List
from sqlalchemy import BigInteger, DateTime, Integer, String, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    """User model for economy system."""
    __tablename__ = "users"

    # SQLAlchemy 2.0 style with proper typing
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    balance: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    spirit_points: Mapped[int] = mapped_column(Integer,
                                               default=100,
                                               nullable=False)
    last_daily: Mapped[Optional[datetime]] = mapped_column(DateTime,
                                                           nullable=True)
    daily_streak: Mapped[int] = mapped_column(Integer,
                                              default=0,
                                              nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime,
                                                 default=func.now(),
                                                 nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime,
                                                 default=func.now(),
                                                 onupdate=func.now(),
                                                 nullable=False)

    # Relationships with proper typing
    transactions: Mapped[List["Transaction"]] = relationship(
        "Transaction", back_populates="user")
    gambling_stats: Mapped[List["GamblingStats"]] = relationship(
        "GamblingStats", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, balance={self.balance})>"

    @property
    def total_wealth(self) -> int:
        """Total wealth including both currencies."""
        # Now these are regular int attributes, not Column objects
        return self.balance + self.spirit_points

    def can_claim_daily(self) -> bool:
        """Check if user can claim daily reward."""
        if self.last_daily is None:
            return True

        # Use timezone-aware datetime
        now = datetime.now(timezone.utc)

        # Ensure last_daily is timezone-aware
        last_daily = self.last_daily
        if last_daily.tzinfo is None:
            last_daily = last_daily.replace(tzinfo=timezone.utc)

        time_diff = now - last_daily
        return time_diff.total_seconds() >= 86400  # 24 hours

    def update_daily_streak(self) -> int:
        """Update daily streak and return new streak value."""
        now = datetime.now(timezone.utc)

        if self.last_daily is None:
            self.daily_streak = 1
        else:
            # Ensure timezone awareness
            last_daily = self.last_daily
            if last_daily.tzinfo is None:
                last_daily = last_daily.replace(tzinfo=timezone.utc)

            time_diff = now - last_daily
            hours_diff = time_diff.total_seconds() / 3600

            if 24 <= hours_diff <= 48:  # Claimed within valid window
                self.daily_streak += 1
            else:  # Streak broken
                self.daily_streak = 1

        self.last_daily = now
        return self.daily_streak


class Transaction(Base):
    """Transaction history for audit trail."""
    __tablename__ = "transactions"

    id: Mapped[int] = mapped_column(Integer,
                                    primary_key=True,
                                    autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger,
                                         ForeignKey("users.id"),
                                         nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(50), nullable=False)
    amount: Mapped[int] = mapped_column(Integer,
                                        nullable=False)  # Can be negative
    currency: Mapped[str] = mapped_column(
        String(10), nullable=False)  # 'balance' or 'spirit_points'
    description: Mapped[Optional[str]] = mapped_column(String(255),
                                                       nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime,
                                                 default=func.now(),
                                                 nullable=False)

    # Relationships with proper typing
    user: Mapped["User"] = relationship("User", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction(id={self.id}, user_id={self.user_id}, amount={self.amount})>"


class GamblingStats(Base):
    """Monthly gambling statistics."""
    __tablename__ = "gambling_stats"

    id: Mapped[int] = mapped_column(Integer,
                                    primary_key=True,
                                    autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger,
                                         ForeignKey("users.id"),
                                         nullable=False)
    month: Mapped[str] = mapped_column(String(7),
                                       nullable=False)  # Format: YYYY-MM
    wins: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    losses: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    games_played: Mapped[int] = mapped_column(Integer,
                                              default=0,
                                              nullable=False)

    # Relationships with proper typing
    user: Mapped["User"] = relationship("User",
                                        back_populates="gambling_stats")

    def __repr__(self):
        return f"<GamblingStats(user_id={self.user_id}, month={self.month})>"

    @property
    def net_result(self) -> int:
        """Net gambling result for the month."""
        # Now these are regular int attributes
        return self.wins - self.losses

    @property
    def win_rate(self) -> float:
        """Win rate percentage."""
        if self.games_played == 0:
            return 0.0

        # Calculate win rate: wins / total games * 100
        wins_count = self.games_played - self.losses
        return (wins_count / self.games_played) * 100.0
