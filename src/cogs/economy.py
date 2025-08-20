"""Economy commands with proper error handling and rate limiting."""

import asyncio
from datetime import datetime, timedelta
from typing import Optional

import discord
from discord.ext import commands

from src.core.database import DatabaseManager
from src.models.user import User
from src.utils.cooldowns import CooldownManager
from src.utils.validators import validate_amount


class EconomyCog(commands.Cog):
    """Economy system commands."""

    def __init__(self, bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db
        self.cooldowns = CooldownManager()

    @commands.command(name='daily')
    @commands.cooldown(1, 86400, commands.BucketType.user)  # 24 hours
    async def claim_daily(self, ctx: commands.Context) -> None:
        """Claim daily reward."""
        user = await self.db.get_user(ctx.author.id)

        if not user.can_claim_daily():
            next_claim = user.last_daily + timedelta(days=1)
            time_left = next_claim - datetime.utcnow()
            hours, remainder = divmod(int(time_left.total_seconds()), 3600)
            minutes = remainder // 60

            embed = discord.Embed(
                title="⏰ Daily Reward Cooldown",
                description=f"Come back in {hours}h {minutes}m",
                color=0xff6b47
            )
            await ctx.send(embed=embed)
            return

        # Calculate reward based on roles
        base_reward = 300
        role_bonus = 0

        role_ids = [role.id for role in ctx.author.roles]
        if 1397799884790169771 in role_ids:  # Admin
            role_bonus = 100
        elif any(role_id in role_ids for role_id in [1393927051685400790, 1393289422241271940]):  # HMW/Booster
            role_bonus = 50

        # Update streak
        streak = user.update_daily_streak()
        total_reward = base_reward + role_bonus

        # Streak bonus
        if streak >= 5:
            total_reward *= 2
            user.daily_streak = 0  # Reset after bonus

        # Apply reward
        user.spirit_points += total_reward
        await self.db.update_user(user)

        # Log transaction
        await self.db.add_transaction(
            user.id, 
            'daily_reward', 
            total_reward, 
            'spirit_points',
            f"Daily reward (streak: {streak})"
        )

        # Create response embed
        embed = discord.Embed(
            title="⚡ Daily Energy Harvested",
            description=f"You received **{total_reward:,} SP**",
            color=0x4169e1
        )

        embed.add_field(name="Current Balance", value=f"{user.spirit_points:,} SP", inline=True)
        embed.add_field(name="Streak", value=f"{streak}/5", inline=True)

        if role_bonus:
            embed.add_field(name="Role Bonus", value=f"+{role_bonus} SP", inline=True)

        await ctx.send(embed=embed)

    @commands.command(name='balance', aliases=['bal', 'ssbal'])
    async def check_balance(self, ctx: commands.Context, member: Optional[discord.Member] = None) -> None:
        """Check Spirit Stones balance."""
        target = member or ctx.author
        user = await self.db.get_user(target.id)

        embed = discord.Embed(
            title=f"💰 {target.display_name}'s Treasury",
            color=0xffd700
        )

        embed.add_field(name="💎 Spirit Stones", value=f"{user.balance:,} SS", inline=True)
        embed.add_field(name="⚡ Spirit Points", value=f"{user.spirit_points:,} SP", inline=True)
        embed.add_field(name="💰 Total Wealth", value=f"{user.total_wealth:,}", inline=True)

        embed.set_thumbnail(url=target.display_avatar.url)
        await ctx.send(embed=embed)

    @commands.command(name='exchange')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def exchange_currency(self, ctx: commands.Context, amount: str) -> None:
        """Exchange Spirit Points for Spirit Stones."""
        user = await self.db.get_user(ctx.author.id)

        # Validate amount
        if amount.lower() == 'all':
            exchange_amount = user.spirit_points
        else:
            exchange_amount = validate_amount(amount, max_amount=user.spirit_points)
            if exchange_amount is None:
                await ctx.send("❌ Invalid amount specified.", delete_after=10)
                return

        if exchange_amount <= 0 or exchange_amount > user.spirit_points:
            await ctx.send("❌ Insufficient Spirit Points.", delete_after=10)
            return

        # Perform exchange
        user.spirit_points -= exchange_amount
        user.balance += exchange_amount
        await self.db.update_user(user)

        # Log transaction
        await self.db.add_transaction(user.id, 'exchange', -exchange_amount, 'spirit_points', 'SP to SS exchange')
        await self.db.add_transaction(user.id, 'exchange', exchange_amount, 'balance', 'SP to SS exchange')

        embed = discord.Embed(
            title="🔄 Exchange Complete",
            description=f"Converted **{exchange_amount:,} SP** to **{exchange_amount:,} SS**",
            color=0x9932cc
        )

        embed.add_field(name="New SP Balance", value=f"{user.spirit_points:,} SP", inline=True)
        embed.add_field(name="New SS Balance", value=f"{user.balance:,} SS", inline=True)

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(EconomyCog(bot))
