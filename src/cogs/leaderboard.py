"""Complete leaderboard commands with EPIC flashy embeds."""

from datetime import datetime, timezone
from typing import Optional

import discord
from discord.ext import commands


class LeaderboardCog(commands.Cog):
    """Complete leaderboard and ranking commands with EPIC visuals."""

    def __init__(self, bot):
        self.bot = bot
        self.db = bot.db

    @commands.command(name='top')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def top_leaderboard(self, ctx: commands.Context) -> None:
        """🏆 Display the legendary Spirit Stones Hall of Fame! 🏆"""
        top_users = await self.db.get_leaderboard('balance', 10)

        embed = discord.Embed(
            title="🏆✨ **LEGENDARY SPIRIT STONES HALL OF FAME** ✨🏆",
            description="```The most legendary cultivators in the realm!```",
            color=0xFFD700)

        leaderboard_text = ""
        total_wealth = 0
        for i, user_data in enumerate(top_users[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Unknown Cultivator"
            balance = int(user_data.get('balance', 0))
            total_wealth += balance

            leaderboard_text += "**{}. {}** - `{:,}` SS\n".format(
                i + 1, username, balance)

        if not leaderboard_text:
            leaderboard_text = "``````"

        embed.add_field(name="👑 **COSMIC HIERARCHY OF POWER**",
                        value=leaderboard_text,
                        inline=False)

        embed.add_field(name="💰 **TOTAL REALM WEALTH**",
                        value="`{:,} SS`".format(total_wealth),
                        inline=True)

        embed.add_field(name="🎯 **ASCENSION CHALLENGE**",
                        value="`Rise through the cosmic ranks!`",
                        inline=True)

        embed.set_footer(
            text=
            "👑 Rankings updated in cosmic real-time • Your legend awaits! 👑")
        await ctx.send(embed=embed)

    @commands.command(name='lucky')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def lucky_players(self, ctx: commands.Context) -> None:
        """🍀 Cosmic fortune reading of the energy masters! 🍀"""
        sp_leaders = await self.db.get_leaderboard('spirit_points', 10)

        embed = discord.Embed(
            title="🍀✨ **COSMIC FORTUNE CELESTIALS** ✨🍀",
            description=
            "```The universe reveals its most blessed energy cultivators!```",
            color=0x00FF7F)

        energy_text = ""
        total_sp = 0
        highest_sp = 0

        for i, user_data in enumerate(sp_leaders[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Blessed Wanderer"
            spirit_points = int(user_data.get('spirit_points', 0))
            total_sp += spirit_points

            if i == 0:
                highest_sp = spirit_points

            energy_text += "**{}. {}**\n`{:,} SP` <:daoCoins:1393842620324642826>\n".format(
                i + 1, username, spirit_points)

        if not energy_text:
            energy_text = "```The cosmos awaits its first blessed cultivator...```"

        embed.add_field(name="⚡ **BLESSED ENERGY MASTERS**",
                        value=energy_text,
                        inline=False)

        embed.add_field(name="🌟 **TOTAL COSMIC BLESSING**",
                        value="`{:,} SP` <:daoCoins:1393842620324642826>".format(total_sp),
                        inline=True)

        embed.add_field(name="👑 **SUPREME ENERGY HOLDER**",
                        value="`{:,} SP` <:daoCoins:1393842620324642826>".format(highest_sp),
                        inline=True)

        embed.add_field(
            name="🔮 **ORACLE'S BLESSING**",
            value="```Fortune smiles upon those who cultivate their cosmic energy with dedication!```",
            inline=False)

        embed.set_footer(
            text=
            "✨ The universe blesses the dedicated • May your energy grow eternal! ✨"
        )
        await ctx.send(embed=embed)

    @commands.command(name='unlucky')
    @commands.cooldown(1, 10, commands.BucketType.guild)
    async def unlucky_players(self, ctx: commands.Context) -> None:
        """💸 The cosmic void claims its tributes! 💸"""
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")
        monthly_stats = await self.db.get_monthly_gambling_stats(
            current_month, 'losses', 10)

        embed = discord.Embed(
            title="💀🌌 **COSMIC VOID'S MONTHLY TRIBUTES** 🌌💀",
            description="```The darkness has consumed the most spirit energy this month...```",
            color=0xFF4500)

        void_text = ""

        for i, stats in enumerate(monthly_stats[:10]):
            user = self.bot.get_user(int(stats['user_id']))
            username = user.display_name if user else "Fallen Cultivator"
            losses = int(stats.get('losses', 0))

            void_text += "**{}. {}**\n`{:,} SP` <:daoCoins:1393842620324642826>\n".format(
                i + 1, username, losses)

        if not void_text:
            void_text = "```The void hungers... no tributes this month```"

        embed.add_field(name="💀 **VOID'S HARVEST**",
                        value=void_text,
                        inline=False)

        embed.add_field(
            name="🌑 **DARK WISDOM**",
            value="```The cosmos remembers every lost wager... rise from the ashes!```",
            inline=False)

        embed.set_footer(
            text="💀 The void's appetite is eternal • Gamble with wisdom! 💀"
        )
        await ctx.send(embed=embed)

    @commands.command(name='lose')
    @commands.cooldown(1, 5, commands.BucketType.user)
    async def gambling_losses(self,
                              ctx: commands.Context,
                              member: Optional[discord.Member] = None) -> None:
        """💸 Personal cosmic devastation analysis! 💸"""
        user = member or ctx.author
        current_month = datetime.now(timezone.utc).strftime("%Y-%m")

        monthly_stats = await self.db.get_monthly_gambling_stats(
            current_month, 'losses', 100)
        user_stats = next(
            (s for s in monthly_stats if s['user_id'] == str(user.id)), {
                'wins': 0,
                'losses': 0,
                'games_played': 0
            })

        embed = discord.Embed(
            title="💸🌌 **{}'S VOID TRIBUTE ANALYSIS** 🌌💸".format(
                user.display_name.upper()),
            description="```Personal devastation report for {}```".format(
                current_month),
            color=0xFF4500)

        # Calculate additional stats
        total_games = user_stats['games_played']
        total_wins = user_stats['wins']
        total_losses = user_stats['losses']
        net_result = total_wins - total_losses

        embed.add_field(name="💀 **VOID TRIBUTES PAID**",
                        value="`{:,} SP`".format(total_losses),
                        inline=True)

        embed.add_field(name="🏆 **COSMIC VICTORIES**",
                        value="`{:,} SP`".format(total_wins),
                        inline=True)

        # Net result with epic styling
        if net_result >= 0:
            net_status = "🌟 **COSMIC VICTOR**"
            net_desc = "`+{:,} SP`".format(net_result)
        else:
            net_status = "💀 **VOID'S TRIBUTE**"
            net_desc = "`-{:,} SP`".format(abs(net_result))

        embed.add_field(name="⚖️ **{}**".format(net_status),
                        value=net_desc,
                        inline=False)

        # Epic risk assessment
        if total_games > 0:
            total_wagered = total_wins + total_losses
            loss_rate = (total_losses / total_wagered *
                         100) if total_wagered > 0 else 0

            if loss_rate > 70:
                risk_level = "🔴 **VOID'S CHOSEN SACRIFICE**"
                risk_desc = "💀 The darkness has marked you for consumption!"
            elif loss_rate > 50:
                risk_level = "🟠 **DANCING WITH DEATH**"
                risk_desc = "⚰️ You walk perilously close to the abyss!"
            elif loss_rate > 30:
                risk_level = "🟡 **COSMIC RISK TAKER**"
                risk_desc = "⚡ You balance on fate's razor edge!"
            else:
                risk_level = "🟢 **VOID CONQUEROR**"
                risk_desc = "🌟 You've mastered the cosmic forces!"
        else:
            risk_level = "⚪ **UNTESTED SOUL**"
            risk_desc = "🔮 Your cosmic journey has yet to begin..."

        embed.add_field(name="📊 **COSMIC RISK ANALYSIS**",
                        value="```{}\n{}```".format(risk_level, risk_desc),
                        inline=False)

        embed.add_field(name="🎮 **BATTLES FOUGHT**",
                        value="`{} games`".format(total_games),
                        inline=True)

        embed.add_field(
            name="🔮 **VOID'S WHISPER**",
            value=
            "`The cosmos remembers every wager... choose your path wisely!`",
            inline=False)

        embed.set_thumbnail(url=user.display_avatar.url)
        embed.set_footer(
            text="💸 {} • The cosmic ledger never forgets • Gamble with wisdom! 💸"
            .format(current_month))

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(LeaderboardCog(bot))