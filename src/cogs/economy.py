"""Economy commands with proper error handling and rate limiting."""

from datetime import datetime, timedelta, timezone
from typing import Optional

import discord
from discord.ext import commands

from src.core.database import DatabaseManager
from src.utils.cooldowns import CooldownManager


class EconomyCog(commands.Cog):
    """Economy system commands."""

    def __init__(self, bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db
        self.cooldowns = CooldownManager()

    @commands.command(name='daily')
    @commands.guild_only()
    @commands.cooldown(1, 86400, commands.BucketType.user)
    async def claim_daily(self, ctx: commands.Context) -> None:
        """Claim daily reward."""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.")
            return

        user = await self.db.get_user(ctx.author.id)

        if not user.can_claim_daily():
            # FIXED: Handle None case for last_daily
            if user.last_daily is None:
                # If no last_daily, allow claim
                pass
            else:
                next_claim = user.last_daily + timedelta(days=1)
                time_left = next_claim - datetime.now(timezone.utc)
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
            user.daily_streak = 0

        # FIXED: Ensure spirit_points is not None before addition
        if user.spirit_points is None:
            user.spirit_points = 100

        user.spirit_points = user.spirit_points + total_reward
        await self.db.update_user(user)

        # Log transaction
        await self.db.add_transaction(
            ctx.author.id,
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

    @commands.command(name='balance', aliases=['bal'])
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

    @commands.command(name='ssbal')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def spirit_stones_balance(self, ctx: commands.Context, member: Optional[discord.Member] = None) -> None:
        """Check Spirit Stones balance with wealth tiers."""
        user_target = member or ctx.author
        user_data = await self.db.get_user(user_target.id)
        balance = user_data.balance or 0  # Handle None case

        # Wealth tier determination
        if balance >= 100000:
            tier, tier_color, tier_emoji = "LEGEND", 0xFFD700, "🏆"
        elif balance >= 50000:
            tier, tier_color, tier_emoji = "ELITE", 0x9932CC, "💎"
        elif balance >= 20000:
            tier, tier_color, tier_emoji = "MASTER", 0x4169E1, "⚡"
        elif balance >= 5000:
            tier, tier_color, tier_emoji = "RISING", 0x32CD32, "🌟"
        else:
            tier, tier_color, tier_emoji = "BEGINNER", 0x708090, "🔰"

        embed = discord.Embed(
            title=f"💰 **{user_target.display_name.upper()}'S TREASURY**",
            color=tier_color
        )

        embed.add_field(name="💎 **Spirit Stones**", value=f"`{balance:,} SS`", inline=True)
        embed.add_field(name="🏅 **Wealth Tier**", value=f"{tier_emoji} **{tier}**", inline=True)

        # FIXED: Use progress_percent and create visual progress bar
        next_requirements = [5000, 20000, 50000, 100000]
        next_tier = next((req for req in next_requirements if balance < req), 100000)
        progress_percent = min((balance / next_tier) * 100, 100) if balance < 100000 else 100

        # Create progress bar
        bar_length = 10
        filled_blocks = int((progress_percent / 100) * bar_length)
        progress_bar = '█' * filled_blocks + '░' * (bar_length - filled_blocks)

        embed.add_field(
            name="📊 **Progress**", 
            value=f"`{progress_bar}` {progress_percent:.1f}%", 
            inline=False
        )

        embed.set_thumbnail(url=user_target.display_avatar.url)
        embed.set_footer(text=f"💫 Wealth transcends understanding • ID: {user_target.id}")

        await ctx.send(embed=embed)

    @commands.command(name='spbal')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def spirit_points_balance(self, ctx: commands.Context, member: Optional[discord.Member] = None) -> None:
        """Check Spirit Points balance with energy tiers."""
        user_target = member or ctx.author
        user_data = await self.db.get_user(user_target.id)
        sp = user_data.spirit_points or 0  # Handle None case

        # Energy tier determination
        if sp >= 50000:
            tier, tier_color, tier_emoji = "STORM", 0xFF1493, "⚡"
        elif sp >= 25000:
            tier, tier_color, tier_emoji = "INFERNO", 0xFF4500, "🔥"
        elif sp >= 10000:
            tier, tier_color, tier_emoji = "RADIANT", 0x8A2BE2, "💫"
        elif sp >= 2000:
            tier, tier_color, tier_emoji = "BRIGHT", 0x4169E1, "🌟"
        else:
            tier, tier_color, tier_emoji = "SPARK", 0x20B2AA, "✨"

        embed = discord.Embed(
            title=f"⚡ **{user_target.display_name.upper()}'S ENERGY CORE**",
            color=tier_color
        )

        embed.add_field(name="⚡ **Spirit Points**", value=f"`{sp:,} SP`", inline=True)
        embed.add_field(name="🔋 **Energy Tier**", value=f"{tier_emoji} **{tier}**", inline=True)

        # FIXED: Use flow_percent and create visual flow rate bar
        next_requirements = [2000, 10000, 25000, 50000]
        next_tier = next((req for req in next_requirements if sp < req), 50000)
        flow_percent = min((sp / next_tier) * 100, 100) if sp < 50000 else 100

        # Create flow rate bar
        bar_length = 10
        filled_blocks = int((flow_percent / 100) * bar_length)
        flow_bar = '⚡' * filled_blocks + '░' * (bar_length - filled_blocks)

        embed.add_field(
            name="🌊 **Flow Rate**", 
            value=f"`{flow_bar}` {flow_percent:.1f}%\n*{tier} Energy Level*", 
            inline=False
        )

        embed.set_thumbnail(url=user_target.display_avatar.url)
        embed.set_footer(text=f"🌊 Energy is the source of creation • {user_target.display_name}")

        await ctx.send(embed=embed)

    @commands.command(name='exchange')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def exchange_points(self, ctx: commands.Context, amount: str) -> None:
        """Convert Spirit Points to Spirit Stones at 1:1 ratio."""
        user_data = await self.db.get_user(ctx.author.id)

        # Handle None values
        if user_data.spirit_points is None:
            user_data.spirit_points = 100
        if user_data.balance is None:
            user_data.balance = 0

        if amount.lower() == "all":
            exchange_amount = user_data.spirit_points
        else:
            try:
                exchange_amount = int(amount.replace(',', ''))
                if exchange_amount <= 0:
                    await ctx.send("❌ Amount must be positive.")
                    return
            except ValueError:
                await ctx.send("❌ Invalid amount. Use a number or 'all'.")
                return

        if exchange_amount > user_data.spirit_points:
            embed = discord.Embed(
                title="🚫 **INSUFFICIENT ENERGY**",
                description=f"``````",
                color=0xFF4500
            )
            await ctx.send(embed=embed)
            return

        # Store old values for display
        old_sp = user_data.spirit_points
        old_ss = user_data.balance

        # Perform exchange
        user_data.spirit_points = user_data.spirit_points - exchange_amount
        user_data.balance = user_data.balance + exchange_amount
        await self.db.update_user(user_data)

        # Log transaction
        await self.db.add_transaction(
            ctx.author.id, 'exchange', exchange_amount, 'spirit_points',
            f"Exchanged {exchange_amount} SP to SS"
        )

        embed = discord.Embed(
            title="🔄 **ENERGY TRANSMUTATION COMPLETE**",
            description="``````",
            color=0x9932CC
        )

        embed.add_field(
            name="⚗️ **Conversion**", 
            value=f"`{exchange_amount:,} SP` → `{exchange_amount:,} SS`", 
            inline=False
        )
        embed.add_field(
            name="📊 **New Balances**",
            value=f"``````",
            inline=False
        )

        # Show the change
        embed.add_field(
            name="💱 **Balance Changes**",
            value=f"``````",
            inline=False
        )

        embed.set_footer(text="⚡ Perfect conversion rate • 1 SP = 1 SS")
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(EconomyCog(bot))
