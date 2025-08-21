"""Complete gambling system with stats tracking."""

import random
from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands

from src.core.database import DatabaseManager


class GamblingCog(commands.Cog):
    """Complete gambling system with statistics."""

    def __init__(self, bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db

    @commands.command(name='coinflip', aliases=['cf'])
    @commands.cooldown(1, 60, commands.BucketType.user)
    @commands.guild_only()
    async def coinflip(self, ctx: commands.Context, guess: str, amount: str) -> None:
        """Enhanced coinflip with complete stats tracking."""
        user_data = await self.db.get_user(ctx.author.id)
        guess = guess.lower()

        if guess not in ["heads", "tails"]:
            embed = discord.Embed(
                title="⚠️ **INVALID PREDICTION**",
                description="``````",
                color=0xFF6347
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        # Validate amount
        if amount.lower() == "all":
            bet = min(user_data.spirit_points, 20000)
        else:
            try:
                bet = int(amount.replace(',', ''))
                bet = min(bet, 20000)  # Max bet limit
            except ValueError:
                await ctx.send("❌ Invalid amount specified.", delete_after=10)
                return

        if bet <= 0 or bet > user_data.spirit_points:
            embed = discord.Embed(
                title="🚫 **WAGER REJECTED**",
                description=f"``````",
                color=0xFF4500
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        # Flip the coin
        result = random.choice(["heads", "tails"])
        won = (result == guess)

        # Update user balance
        old_sp = user_data.spirit_points
        if won:
            user_data.spirit_points = user_data.spirit_points + bet
            await self.db.update_gambling_stats(str(ctx.author.id), wins=bet)
        else:
            user_data.spirit_points = user_data.spirit_points - bet
            await self.db.update_gambling_stats(str(ctx.author.id), losses=bet)

        await self.db.update_user(user_data)

        # Create result embed
        if won:
            embed = discord.Embed(
                title="🎉 **FATE SMILES UPON YOU** 🎉",
                description=f"``````",
                color=0x00FF00
            )
            embed.add_field(name="🏆 **Victory Spoils**", value=f"`+{bet:,} SP`", inline=True)
            embed.add_field(name="💰 **New Balance**", value=f"`{user_data.spirit_points:,} SP`", inline=True)

            # Add streak info if available
            win_streak = await self._get_user_win_streak(ctx.author.id)
            if win_streak > 1:
                embed.add_field(name="🔥 **Win Streak**", value=f"`{win_streak} games`", inline=True)
        else:
            embed = discord.Embed(
                title="💀 **THE VOID CLAIMS ITS DUE** 💀",
                description=f"``````",
                color=0xFF0000
            )
            embed.add_field(name="💸 **Losses Suffered**", value=f"`-{bet:,} SP`", inline=True)
            embed.add_field(name="💔 **Remaining Balance**", value=f"`{user_data.spirit_points:,} SP`", inline=True)

        embed.add_field(
            name="🎯 **Prediction vs Reality**",
            value=f"``````",
            inline=False
        )

        # Add monthly stats
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        monthly_stats = await self.db.get_monthly_gambling_stats(current_month)
        user_stats = next((s for s in monthly_stats if s['user_id'] == str(ctx.author.id)), 
                         {'wins': 0, 'losses': 0, 'games_played': 0})

        embed.add_field(
            name="📊 **Monthly Stats**",
            value=f"``````",
            inline=False
        )

        embed.set_footer(
            text="🎰 The cosmic coin never lies • Gamble responsibly",
            icon_url=ctx.author.display_avatar.url
        )

        # Log transaction
        await self.db.add_transaction(
            ctx.author.id, 'gambling_win' if won else 'gambling_loss',
            bet if won else -bet, 'spirit_points',
            f"Coinflip {'win' if won else 'loss'}: {result}"
        )

        await ctx.send(embed=embed)

    async def _get_user_win_streak(self, user_id: int) -> int:
        """Calculate current win streak for user."""
        try:
            # This would require additional database tracking
            # For now, return a placeholder
            return 1
        except Exception:
            return 0


async def setup(bot):
    await bot.add_cog(GamblingCog(bot))
