"""Complete leaderboard commands with real data integration."""

from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands


class LeaderboardCog(commands.Cog):
    """Complete leaderboard and ranking commands."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.command(name='top')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def top_leaderboard(self, ctx: commands.Context) -> None:
        """Display top 10 Spirit Stones holders."""
        top_users = await self.db.get_leaderboard('balance', 10)

        embed = discord.Embed(
            title="🏆 **SPIRIT STONES LEADERBOARD**",
            description="``````",
            color=0xFFD700
        )

        medal_emojis = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

        leaderboard_text = ""
        for i, user_data in enumerate(top_users[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Unknown User"
            # FIXED: Use correct field access
            balance = user_data.get('balance', 0)
            leaderboard_text += f"{medal_emojis[i]} **{username}** - `{balance:,}` SS\n"

        if not leaderboard_text:
            leaderboard_text = "``````"

        embed.add_field(name="💰 **Top Cultivators**", value=leaderboard_text, inline=False)
        embed.set_footer(text="⚡ Rankings updated in real-time")

        await ctx.send(embed=embed)

    @commands.command(name='lucky')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def lucky_players(self, ctx: commands.Context) -> None:
        """Show top Spirit Points holders and cosmic energy pool."""
        sp_leaders = await self.db.get_leaderboard('spirit_points', 10)

        embed = discord.Embed(
            title="🍀 **COSMIC FORTUNE READING**",
            description="``````",
            color=0x00FF7F
        )

        medal_emojis = ["🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]

        energy_text = ""
        total_sp = 0
        for i, user_data in enumerate(sp_leaders[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Unknown User"
            # FIXED: Use correct field access
            spirit_points = user_data.get('spirit_points', 0)
            total_sp += spirit_points
            energy_text += f"{medal_emojis[i]} **{username}** - `{spirit_points:,}` SP\n"

        embed.add_field(name="⚡ **Energy Masters**", value=energy_text or "No energy data", inline=False)
        embed.add_field(name="🌟 **Total Energy Pool**", value=f"`{total_sp:,} SP`", inline=False)
        embed.add_field(name="🔮 **Fortune Insight**", 
                       value="*The cosmic winds bring favorable omens to those who seek power...*", 
                       inline=False)

        embed.set_footer(text="🍀 Fortune favors the bold")
        await ctx.send(embed=embed)

    @commands.command(name='unlucky')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def unlucky_players(self, ctx: commands.Context) -> None:
        """Show biggest SP losers this month."""
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        loss_leaders = await self.db.get_monthly_gambling_stats(current_month, 'losses', 10)

        embed = discord.Embed(
            title="💀 **HALL OF COSMIC MISFORTUNE**",
            description=f"``````",
            color=0x8B0000
        )

        skull_emojis = ["💀", "☠️", "👹", "😈", "🔥", "⚡", "💸", "😭", "😱", "🆘"]

        loss_text = ""
        total_losses = 0
        for i, stats in enumerate(loss_leaders[:10]):
            user = self.bot.get_user(int(stats['user_id']))
            username = user.display_name if user else "Unknown User"
            losses = stats.get('losses', 0)
            total_losses += losses
            loss_text += f"{skull_emojis[i]} **{username}** - `{losses:,}` SP lost\n"

        embed.add_field(name="💸 **Void's Victims**", value=loss_text or "No losses yet", inline=False)
        embed.add_field(name="🌑 **Total Devastation**", value=f"`{total_losses:,} SP`", inline=False)
        embed.add_field(name="⚠️ **Cosmic Warning**", 
                       value="*The void grows stronger with each offering - gamble wisely!*", 
                       inline=False)

        embed.set_footer(text=f"💀 Monthly Misfortune Report • {current_month}")
        await ctx.send(embed=embed)

    @commands.command(name='lose')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def gambling_losses(self, ctx: commands.Context, member: Optional[discord.Member] = None) -> None:
        """Show gambling losses for user this month."""
        user = member or ctx.author
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        monthly_stats = await self.db.get_monthly_gambling_stats(current_month, 'losses', 100)
        user_stats = next((s for s in monthly_stats if s['user_id'] == str(user.id)), 
                         {'wins': 0, 'losses': 0, 'games_played': 0})

        embed = discord.Embed(
            title=f"💸 **{user.display_name.upper()}'S VOID TRIBUTE**",
            description=f"``````",
            color=0xFF4500
        )

        embed.add_field(name="💀 **Losses**", value=f"`{user_stats['losses']:,} SP`", inline=True)
        embed.add_field(name="🏆 **Wins**", value=f"`{user_stats['wins']:,} SP`", inline=True)

        net_result = user_stats['wins'] - user_stats['losses']
        net_color = "+" if net_result >= 0 else ""
        embed.add_field(name="⚖️ **Net Result**", value=f"`{net_color}{net_result:,} SP`", inline=False)

        # Risk assessment
        if user_stats['games_played'] > 0:
            total_wagered = user_stats['wins'] + user_stats['losses']
            loss_rate = (user_stats['losses'] / total_wagered * 100) if total_wagered > 0 else 0

            if loss_rate > 70:
                risk_level = "🔴 **EXTREME RISK**"
            elif loss_rate > 50:
                risk_level = "🟠 **HIGH RISK**"
            elif loss_rate > 30:
                risk_level = "🟡 **MODERATE RISK**"
            else:
                risk_level = "🟢 **LOW RISK**"
        else:
            risk_level = "⚪ **NO DATA**"

        embed.add_field(name="📊 **Risk Assessment**", value=risk_level, inline=False)
        embed.add_field(name="🎮 **Games Played**", value=f"`{user_stats['games_played']}`", inline=True)

        embed.add_field(name="🔮 **Cosmic Insight**", 
                       value="*The universe watches your gambling journey...*", 
                       inline=False)

        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(text=f"📅 {current_month} • Gamble responsibly")

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(LeaderboardCog(bot))
