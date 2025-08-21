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
            # FIXED: Pass int instead of str
            await self.db.update_gambling_stats(ctx.author.id, wins=bet)
        else:
            user_data.spirit_points = user_data.spirit_points - bet
            # FIXED: Pass int instead of str
            await self.db.update_gambling_stats(ctx.author.id, losses=bet)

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
            embed.add_field(name="📈 **Profit**", value=f"`+{bet:,} SP`", inline=True)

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
            embed.add_field(name="📉 **Loss**", value=f"`-{bet:,} SP`", inline=True)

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

        # FIXED: Use the user_stats variable
        total_games = user_stats['games_played']
        total_wins_sp = user_stats['wins']
        total_losses_sp = user_stats['losses']
        net_result = total_wins_sp - total_losses_sp

        embed.add_field(
            name="📊 **Monthly Stats**",
            value=f"``````",
            inline=False
        )

        # FIXED: Use old_sp variable for comparison
        if won:
            embed.add_field(
                name="💰 **Balance Change**",
                value=f"``````",
                inline=False
            )
        else:
            embed.add_field(
                name="💸 **Balance Change**", 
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
            # For now, return a placeholder based on recent wins
            current_month = datetime.now(timezone.utc).strftime("%Y-%m")
            monthly_stats = await self.db.get_monthly_gambling_stats(current_month)
            user_stats = next((s for s in monthly_stats if s['user_id'] == str(user_id)), 
                             {'wins': 0, 'losses': 0, 'games_played': 0})

            # Simple streak calculation: more wins than losses = streak
            if user_stats['wins'] > user_stats['losses']:
                return max(1, user_stats['games_played'] // 3)  # Rough estimation
            return 1
        except Exception:
            return 1

    @commands.command(name='gamblestats')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def gambling_stats(self, ctx: commands.Context, member: Optional[discord.Member] = None) -> None:
        """Show detailed gambling statistics for a user."""
        target = member or ctx.author
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        monthly_stats = await self.db.get_monthly_gambling_stats(current_month)
        user_stats = next((s for s in monthly_stats if s['user_id'] == str(target.id)), 
                         {'wins': 0, 'losses': 0, 'games_played': 0})

        embed = discord.Embed(
            title=f"🎰 **{target.display_name.upper()}'S GAMBLING RECORD**",
            description=f"``````",
            color=0x4169E1
        )

        # Stats breakdown
        total_games = user_stats['games_played']
        total_wins = user_stats['wins']
        total_losses = user_stats['losses']
        net_result = total_wins - total_losses

        if total_games > 0:
            win_rate = (total_wins / (total_wins + total_losses)) * 100 if (total_wins + total_losses) > 0 else 0
            avg_bet = (total_wins + total_losses) / total_games if total_games > 0 else 0
        else:
            win_rate = 0
            avg_bet = 0

        embed.add_field(name="🎮 **Games Played**", value=f"`{total_games}`", inline=True)
        embed.add_field(name="🏆 **Win Rate**", value=f"`{win_rate:.1f}%`", inline=True)
        embed.add_field(name="💰 **Average Bet**", value=f"`{avg_bet:.0f} SP`", inline=True)

        embed.add_field(name="📈 **Total Wins**", value=f"`{total_wins:,} SP`", inline=True)
        embed.add_field(name="📉 **Total Losses**", value=f"`{total_losses:,} SP`", inline=True)
        embed.add_field(name="⚖️ **Net Result**", value=f"`{net_result:+,} SP`", inline=True)

        # Risk assessment
        if total_games > 10:
            if net_result > 5000:
                risk_level = "🟢 **FORTUNATE GAMBLER**"
                risk_desc = "The cosmos favors your bold spirit"
            elif net_result > 0:
                risk_level = "🟡 **BALANCED PLAYER**"
                risk_desc = "Walking the edge of fortune's blade"
            elif net_result > -5000:
                risk_level = "🟠 **RISKY VENTURES**"
                risk_desc = "Treading dangerous waters"
            else:
                risk_level = "🔴 **VOID'S CHOSEN**"
                risk_desc = "The darkness hungers for your energy"
        else:
            risk_level = "⚪ **NEWCOMER**"
            risk_desc = "Your cosmic journey has just begun"

        embed.add_field(
            name="⚠️ **Risk Assessment**",
            value=f"{risk_level}\n*{risk_desc}*",
            inline=False
        )

        embed.set_thumbnail(url=target.display_avatar.url)
        embed.set_footer(text=f"📅 {current_month} • Statistics reset monthly")

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(GamblingCog(bot))
