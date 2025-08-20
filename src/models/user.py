"""User and economy models using SQLAlchemy."""

from datetime import datetime
from typing import Optional
from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Boolean, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    """User model for economy system."""
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True)  # Discord user ID
    balance = Column(Integer, default=0, nullable=False)
    spirit_points = Column(Integer, default=100, nullable=False)
    last_daily = Column(DateTime, nullable=True)
    daily_streak = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)

    # Relationships
    transactions = relationship("Transaction", back_populates="user")
    gambling_stats = relationship("GamblingStats", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, balance={self.balance})>"

    @property
    def total_wealth(self) -> int:
        """Total wealth including both currencies."""
        return self.balance + self.spirit_points

    def can_claim_daily(self) -> bool:
        """Check if user can claim daily reward."""
        if not self.last_daily:
            return True

        time_diff = datetime.utcnow() - self.last_daily
        return time_diff.total_seconds() >= 86400  # 24 hours

    def update_daily_streak(self) -> int:
        """Update daily streak and return new streak value."""
        if not self.last_daily:
            self.daily_streak = 1
        else:
            time_diff = datetime.utcnow() - self.last_daily
            hours_diff = time_diff.total_seconds() / 3600

            if 24 <= hours_diff <= 48:  # Claimed within valid window
                self.daily_streak += 1
            else:  # Streak broken
                self.daily_streak = 1

        self.last_daily = datetime.utcnow()
        return self.daily_streak


class Transaction(Base):
    """Transaction history for audit trail."""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    transaction_type = Column(String(50), nullable=False)  # 'daily', 'gambling_win', etc.
    amount = Column(Integer, nullable=False)  # Can be negative
    currency = Column(String(10), nullable=False)  # 'balance' or 'spirit_points'
    description = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)

    # Relationships
    user = relationship("User", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction(id={self.id}, user_id={self.user_id}, amount={self.amount})>"


class GamblingStats(Base):
    """Monthly gambling statistics."""
    __tablename__ = "gambling_stats"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id"), nullable=False)
    month = Column(String(7), nullable=False)  # Format: YYYY-MM
    wins = Column(Integer, default=0, nullable=False)
    losses = Column(Integer, default=0, nullable=False)
    games_played = Column(Integer, default=0, nullable=False)

    # Relationships
    user = relationship("User", back_populates="gambling_stats")

    def __repr__(self):
        return f"<GamblingStats(user_id={self.user_id}, month={self.month})>"

    @property
    def net_result(self) -> int:
        """Net gambling result for the month."""
        return self.wins - self.losses

    @property
    def win_rate(self) -> float:
        """Win rate percentage."""
        if self.games_played == 0:
            return 0.0
        return (self.games_played - (self.losses / abs(self.losses) if self.losses else 0)) / self.games_played * 100
