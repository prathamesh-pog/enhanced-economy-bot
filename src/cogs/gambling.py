"""Gambling commands cog."""

import random
from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands

from src.utils.validators import validate_amount


class GamblingCog(commands.Cog):
    """Gambling system commands."""

    def __init__(self, bot):
        self.bot = bot
        self.last_gamble_times = {}

    @commands.command(name='coinflip', aliases=['cf'])
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def coinflip(self, ctx: commands.Context, guess: str, amount: str) -> None:
        """Gamble Spirit Points on coinflip."""
        user = await self.bot.db.get_user(ctx.author.id)
        guess = guess.lower()

        if guess not in ["heads", "tails"]:
            embed = discord.Embed(
                title="⚠️ **INVALID PREDICTION**",
                description="Use `heads` or `tails`",
                color=0xff6347
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        # Validate amount
        if amount.lower() == "all":
            bet = min(user.spirit_points, 20000)
        else:
            bet = validate_amount(amount, max_amount=min(user.spirit_points, 20000))
            if bet is None:
                await ctx.send("❌ Invalid bet amount.", delete_after=10)
                return

        if bet <= 0 or bet > user.spirit_points:
            embed = discord.Embed(
                title="🚫 **WAGER REJECTED**",
                description="Insufficient Spirit Points or invalid amount",
                color=0xff4500
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        # Flip coin
        result = random.choice(["heads", "tails"])
        won = (result == guess)

        if won:
            user.spirit_points += bet
            await self._update_gambling_stats(user.id, win_amount=bet)

            embed = discord.Embed(
                title="🎉 **FATE SMILES UPON YOU** 🎉",
                description=f"The coin landed on **{result.title()}**!",
                color=0x00ff00
            )
            embed.add_field(name="🏆 **VICTORY SPOILS**", value=f"`+{bet:,} SP`", inline=True)
            embed.add_field(name="💰 **NEW BALANCE**", value=f"`{user.spirit_points:,} SP`", inline=True)
        else:
            user.spirit_points -= bet
            await self._update_gambling_stats(user.id, loss_amount=bet)

            embed = discord.Embed(
                title="💀 **THE VOID CLAIMS ITS DUE** 💀",
                description=f"The coin landed on **{result.title()}**!",
                color=0xff0000
            )
            embed.add_field(name="💸 **LOSSES SUFFERED**", value=f"`-{bet:,} SP`", inline=True)
            embed.add_field(name="💔 **REMAINING BALANCE**", value=f"`{user.spirit_points:,} SP`", inline=True)

        embed.add_field(
            name="🎯 **PREDICTION vs REALITY**",
            value=f"Your guess: `{guess.title()}`\nResult: `{result.title()}`",
            inline=False
        )

        embed.set_footer(
            text="🎰 The cosmic coin never lies • Gamble responsibly",
            icon_url=ctx.author.display_avatar.url
        )

        await self.bot.db.update_user(user)
        await self.bot.db.add_transaction(
            user.id, 'gambling_win' if won else 'gambling_loss',
            bet if won else -bet, 'spirit_points',
            f"Coinflip {'win' if won else 'loss'}: {result}"
        )

        # Record metrics
        if self.bot.metrics_service:
            await self.bot.metrics_service.record_command('coinflip')

        await ctx.send(embed=embed)

    async def _update_gambling_stats(self, user_id: int, win_amount: int = 0, loss_amount: int = 0) -> None:
        """Update monthly gambling statistics."""
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        # This would update the gambling stats table
        # Implementation depends on your database schema
        pass

    @commands.command(name='coinflip')
    @commands.cooldown(1, 60, commands.BucketType.user)
    async def enhanced_coinflip(self, ctx: commands.Context, guess: str, amount: str) -> None:
        """Enhanced coinflip with rich embeds and validation."""
        user_data = await self.bot.db.get_user(ctx.author.id)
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
                description="``````",
                color=0xFF4500
            )
            await ctx.send(embed=embed, delete_after=10)
            return

        # Flip the coin
        result = random.choice(["heads", "tails"])
        won = (result == guess)

        if won:
            user_data.spirit_points += bet
            embed = discord.Embed(
                title="🎉 **FATE SMILES UPON YOU** 🎉",
                description=f"``````",
                color=0x00FF00
            )
            embed.add_field(name="🏆 **Victory Spoils**", value=f"`+{bet:,} SP`", inline=True)
            embed.add_field(name="💰 **New Balance**", value=f"`{user_data.spirit_points:,} SP`", inline=True)
        else:
            user_data.spirit_points -= bet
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

        embed.set_footer(
            text="🎰 The cosmic coin never lies • Gamble responsibly",
            icon_url=ctx.author.display_avatar.url
        )

        # Update database
        await self.bot.db.update_user(user_data)

        # Log transaction
        await self.bot.db.add_transaction(
            ctx.author.id, 'gambling_win' if won else 'gambling_loss',
            bet if won else -bet, 'spirit_points',
            f"Coinflip {'win' if won else 'loss'}: {result}"
        )

        await ctx.send(embed=embed)


async def setup(bot):
    """Setup function for the cog."""
    await bot.add_cog(GamblingCog(bot))
