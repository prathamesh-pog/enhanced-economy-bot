"""Complete gambling system with EPIC flashy embeds - No F-strings."""

import random
from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands


class GamblingCog(commands.Cog):
    """Complete gambling system with EPIC visual effects."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    async def cog_command_error(self, ctx: commands.Context, error: commands.CommandError):
        """Handle cooldown errors for gambling commands."""
        if isinstance(error, commands.CommandOnCooldown):
            # Format time remaining
            remaining_time = error.retry_after
            if remaining_time < 60:
                time_str = f"{int(remaining_time)} seconds"
            else:
                minutes = int(remaining_time // 60)
                seconds = int(remaining_time % 60)
                time_str = f"{minutes} minutes and {seconds} seconds"

            embed = discord.Embed(
                title="⏰🎰 **COSMIC GAMBLING COOLDOWN** 🎰⏰",
                description="```The cosmic forces need time to recharge your gambling energy!```",
                color=0xFF6B47)

            embed.add_field(
                name="🔄 **Cooldown Active**",
                value=f"```You can gamble again in {time_str}```",
                inline=False)

            embed.add_field(
                name="🎯 **Why the Wait?**",
                value="```Gambling commands have a 60-second cooldown to prevent spam and ensure fair cosmic energy distribution!```",
                inline=False)

            embed.add_field(
                name="🌟 **What to Do?**",
                value="```• Use other commands while waiting\n• Plan your next cosmic wager\n• Check your balance with !bal```",
                inline=False)

            embed.set_footer(
                text="🎰 The cosmic casino respects time • Patience brings greater rewards! 🎰")

            await ctx.send(embed=embed, delete_after=30)
        else:
            # Let other errors bubble up to the global handler
            raise error

    @commands.command(name='coinflip', aliases=['cf'])
    @commands.cooldown(1, 60, commands.BucketType.user)
    @commands.guild_only()
    async def coinflip(self, ctx: commands.Context, guess: str,
                       amount: str) -> None:
        """🎰 EPIC coinflip with explosive visual effects! 🎰"""
        # Check user balance
        user_data = await self.bot.db.get_user(ctx.author.id)
        if user_data is None:
            if ctx.guild is None:
                await ctx.send("❌ This command can only be used in a server.",
                               delete_after=10)
                return
            await self.bot.db.create_user(ctx.author.id, ctx.guild.id)
            user_data = await self.bot.db.get_user(ctx.author.id)

        # Get Spirit Points for gambling - user_data is a User object, not a Row
        balance = user_data.spirit_points

        guess = guess.lower()

        if guess not in ["heads", "tails"]:
            embed = discord.Embed(title="⚡ **INVALID COSMIC PREDICTION** ⚡",
                                  description="``````",
                                  color=0xFF6B47)
            embed.add_field(name="🎯 **Try Again**",
                            value="Choose `heads` or `tails`",
                            inline=False)
            embed.set_footer(text="💫 The cosmic forces await your decision")
            await ctx.send(embed=embed, delete_after=10)
            return

        # Validate amount
        if amount.lower() == "all":
            bet = min(balance or 0, 20000)
        else:
            try:
                bet = int(amount.replace(',', ''))
                bet = min(bet, 20000)
            except ValueError:
                embed = discord.Embed(title="💥 **INVALID WAGER AMOUNT** 💥",
                                      description="``````",
                                      color=0xFF4500)
                await ctx.send(embed=embed, delete_after=10)
                return

        if bet <= 0 or bet > balance:
            embed = discord.Embed(title="🚫 **INSUFFICIENT COSMIC ENERGY** 🚫",
                                  description="``````",
                                  color=0xFF4500)
            embed.add_field(name="⚡ **Required**",
                            value="`{:,} SP` <:daoCoins:1393842620324642826>".format(bet),
                            inline=True)
            embed.add_field(name="💫 **Available**",
                            value="`{:,} SP` <:daoCoins:1393842620324642826>".format(balance),
                            inline=True)
            embed.add_field(name="🎯 **Solution**",
                            value="Gather more spirit energy first!",
                            inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        # Store original balance
        old_balance = balance

        # 🎰 THE EPIC COIN FLIP! 🎰
        result = random.choice(["heads", "tails"])
        won = (result == guess)

        # Update user balance
        if won:
            new_balance = balance + bet
            user_data.spirit_points = new_balance
            await self.db.update_user(user_data)
            await self.db.update_gambling_stats(ctx.author.id,
                                                wins=bet,
                                                losses=0)
        else:
            new_balance = balance - bet
            user_data.spirit_points = new_balance
            await self.db.update_user(user_data)
            await self.db.update_gambling_stats(ctx.author.id,
                                                wins=0,
                                                losses=bet)

        # Log transaction
        await self.db.add_transaction(
            ctx.author.id, 'gambling_win' if won else 'gambling_loss',
            bet if won else -bet, 'spirit_points',
            "Coinflip {}: {}".format('win' if won else 'loss', result))

        # 🌟 EPIC RESULT EMBEDS! 🌟
        if won:
            embed = discord.Embed(
                title="🌟🔥 **COSMIC VICTORY ACHIEVED!** 🔥🌟",
                description="```The cosmic forces smile upon you!```",
                color=0x00D4AA)

            embed.add_field(name="🏆 **VICTORY SPOILS**",
                            value="`+{:,} SP` <:daoCoins:1393842620324642826>".format(bet),
                            inline=True)
            embed.add_field(name="<:daoCoins:1393842620324642826> **NEW COSMIC BALANCE**",
                            value="`{:,} SP`".format(new_balance),
                            inline=True)

            # Add epic win streak info
            win_streak = await self._get_user_win_streak(ctx.author.id)
            if win_streak > 1:
                embed.add_field(name="🔥 **LEGENDARY STREAK**",
                                value="`{} wins in a row!`".format(win_streak),
                                inline=True)

        else:
            embed = discord.Embed(
                title="🌌💀 **THE VOID CLAIMS ITS TRIBUTE** 💀🌌",
                description="```The darkness consumes your offering...```",
                color=0xE74C3C)

            embed.add_field(name="💸 **VOID TRIBUTE**",
                            value="`-{:,} SP` <:daoCoins:1393842620324642826>".format(bet),
                            inline=True)
            embed.add_field(name="💔 **REMAINING ESSENCE**",
                            value="`{:,} SP` <:daoCoins:1393842620324642826>".format(new_balance),
                            inline=True)
            embed.add_field(name="🔄 **REDEMPTION PATH**",
                            value="`Try again, fortune awaits!`",
                            inline=True)

        # 🎯 EPIC PREDICTION DISPLAY
        embed.add_field(
            name="🎯 **COSMIC PREDICTION ANALYSIS**",
            value=
            "```Prediction: {} | Result: {} | Wager: {:,} SP | Outcome: {}```".
            format(guess.title(), result.title(), bet,
                   'VICTORY!' if won else 'DEFEAT!'),
            inline=False)

        # 📊 EPIC MONTHLY STATS
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        monthly_stats = await self.db.get_monthly_gambling_stats(current_month)
        user_stats = next(
            (s for s in monthly_stats if s['user_id'] == str(ctx.author.id)), {
                'wins': 0,
                'losses': 0,
                'games_played': 0
            })

        total_games = user_stats['games_played']
        total_wins_sp = user_stats['wins']
        total_losses_sp = user_stats['losses']
        net_result = total_wins_sp - total_losses_sp

        embed.add_field(
            name="📊 **MONTHLY COSMIC RECORD**",
            value=
            "```Games: {} | Wins: {:,} SP | Losses: {:,} SP | Net: {:,} SP```".
            format(total_games, total_wins_sp, total_losses_sp, net_result),
            inline=False)

        # 💱 EPIC BALANCE CHANGE DISPLAY
        balance_change = new_balance - old_balance
        embed.add_field(
            name="💱 **COSMIC ENERGY TRANSFORMATION**",
            value="```{}{:,} SP → {}{:,} SP ({}{}SP change)```".format(
                '+ ' if won else '', old_balance, '+ ' if won else '',
                new_balance, '+' if won else '-', abs(balance_change)),
            inline=False)

        # 🌟 EPIC FOOTER
        if won:
            embed.set_footer(
                text="🌟 The cosmic coin favors the bold! Your legend grows! 🌟",
                icon_url=ctx.author.display_avatar.url)
        else:
            embed.set_footer(
                text=
                "💀 The void hungers, but your spirit endures! Rise again! 💀",
                icon_url=ctx.author.display_avatar.url)

        await ctx.send(embed=embed)

    async def _get_user_win_streak(self, user_id: int) -> int:
        """Calculate epic win streak for user."""
        try:
            current_month = datetime.now(timezone.utc).strftime("%Y-%m")
            monthly_stats = await self.db.get_monthly_gambling_stats(
                current_month)
            user_stats = next(
                (s for s in monthly_stats if s['user_id'] == str(user_id)), {
                    'wins': 0,
                    'losses': 0,
                    'games_played': 0
                })

            if user_stats['wins'] > user_stats['losses']:
                return max(1, user_stats['games_played'] // 2)
            return 1
        except Exception:
            return 1

    @commands.command(name='gamblestats')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def gambling_stats(self,
                             ctx: commands.Context,
                             member: Optional[discord.Member] = None) -> None:
        """🎰 Display EPIC gambling statistics with cosmic flair! 🎰"""
        target = member or ctx.author
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        monthly_stats = await self.db.get_monthly_gambling_stats(current_month)
        user_stats = next(
            (s for s in monthly_stats if s['user_id'] == str(target.id)), {
                'wins': 0,
                'losses': 0,
                'games_played': 0
            })

        embed = discord.Embed(
            title="🎰✨ **{}'S COSMIC GAMBLING SAGA** ✨🎰".format(
                target.display_name.upper()),
            description="```Monthly Report: {}```".format(current_month),
            color=0x9B59B6)

        # Epic stats breakdown
        total_games = user_stats['games_played']
        total_wins = user_stats['wins']
        total_losses = user_stats['losses']
        net_result = total_wins - total_losses

        if total_games > 0:
            total_wagered = total_wins + total_losses
            win_rate = (total_wins / total_wagered *
                        100) if total_wagered > 0 else 0
            avg_bet = total_wagered / total_games if total_games > 0 else 0
        else:
            win_rate = 0
            avg_bet = 0

        # 📊 EPIC STATISTICS DISPLAY
        embed.add_field(name="🎮 **COSMIC BATTLES**",
                        value="`{} games`".format(total_games),
                        inline=True)
        embed.add_field(name="🏆 **VICTORY RATE**",
                        value="`{:.1f}%`".format(win_rate),
                        inline=True)
        embed.add_field(name="💰 **AVERAGE WAGER**",
                        value="`{:,.0f} SP` <:daoCoins:1393842620324642826>".format(avg_bet),
                        inline=True)

        embed.add_field(name="📈 **TOTAL VICTORIES**",
                        value="`{:,} SP` <:daoCoins:1393842620324642826>".format(total_wins),
                        inline=True)
        embed.add_field(name="📉 **VOID TRIBUTES**",
                        value="`{:,} SP` <:daoCoins:1393842620324642826>".format(total_losses),
                        inline=True)
        embed.add_field(name="⚖️ **COSMIC BALANCE**",
                        value="`{} {:,} SP` <:daoCoins:1393842620324642826> {} **{}**".format(
                            '💰' if net_result >= 0 else '💸', net_result,
                            '🌟' if net_result >= 0 else '🌑',
                            'PROFIT' if net_result >= 0 else 'DEFICIT'),
                        inline=True)

        # 🔥 EPIC RISK ASSESSMENT
        if total_games > 10:
            if net_result > 5000:
                risk_level = "🌟 **COSMIC CHAMPION**"
                risk_desc = "✨ The galaxies sing tales of your wealth!"
                risk_color = "🟢"
            elif net_result > 0:
                risk_level = "⚖️ **BALANCED WARRIOR**"
                risk_desc = "🌓 You dance on the edge between light and shadow"
                risk_color = "🟡"
            elif net_result > -5000:
                risk_level = "⚠️ **VOID WALKER**"
                risk_desc = "🌑 You tread dangerous paths through cosmic darkness"
                risk_color = "🟠"
            else:
                risk_level = "💀 **DARKNESS EMBRACED**"
                risk_desc = "🌌 The void has claimed much, but legends rise from ashes"
                risk_color = "🔴"
        else:
            risk_level = "✨ **COSMIC NEWCOMER**"
            risk_desc = "🌟 Your legendary journey through the gambling cosmos begins!"
            risk_color = "⚪"

        embed.add_field(name="{} **DESTINY ANALYSIS**".format(risk_color),
                        value="```{}\n{}```".format(risk_level, risk_desc),
                        inline=False)

        # 🎯 EPIC VISUAL ENHANCEMENTS
        embed.set_thumbnail(url=target.display_avatar.url)
        embed.set_footer(
            text="{} • Where legends are forged in cosmic fire! 🎰".format(
                current_month))

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(GamblingCog(bot))