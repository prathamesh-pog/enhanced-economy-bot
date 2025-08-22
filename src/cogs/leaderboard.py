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

        medal_emojis = [
            "🥇", "🥈", "🥉", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"
        ]

        leaderboard_text = ""
        total_wealth = 0
        for i, user_data in enumerate(top_users[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Unknown Cultivator"
            balance = int(user_data.get('balance', 0))
            total_wealth += balance

            # Add special titles for top 3
            if i == 0:
                title = "👑 **COSMIC EMPEROR**"
            elif i == 1:
                title = "🌟 **STELLAR SOVEREIGN**"
            elif i == 2:
                title = "⚡ **VOID MASTER**"
            else:
                title = "💫 **Elite Cultivator**"

            leaderboard_text += "{} {} **{}** - `{:,}` SS\n".format(
                medal_emojis[i], title, username, balance)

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
            title="🍀🔮 **COSMIC FORTUNE ORACLE** 🔮🍀",
            description=
            "```The cosmic energies reveal the most fortunate souls!```",
            color=0x00FF7F)

        medal_emojis = ["🌟", "⚡", "💫", "✨", "🔥", "💎", "🌙", "☄️", "🌈", "⭐"]

        energy_text = ""
        total_sp = 0
        highest_sp = 0

        for i, user_data in enumerate(sp_leaders[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Mystic Wanderer"
            spirit_points = int(user_data.get('spirit_points', 0))
            total_sp += spirit_points

            if i == 0:
                highest_sp = spirit_points
                cosmic_title = "🌟 **COSMIC ENERGY SAGE**"
            elif i == 1:
                cosmic_title = "⚡ **LIGHTNING CONDUCTOR**"
            elif i == 2:
                cosmic_title = "💫 **STELLAR CHANNELER**"
            else:
                cosmic_title = "✨ **Energy Adept**"

            energy_text += "{} {} **{}** - `{:,}` SP\n".format(
                medal_emojis[i], cosmic_title, username, spirit_points)

        if not energy_text:
            energy_text = "``````"

        embed.add_field(name="⚡ **COSMIC ENERGY MASTERS**",
                        value=energy_text,
                        inline=False)

        embed.add_field(name="🌟 **TOTAL ENERGY NEXUS**",
                        value="`{:,} SP`".format(total_sp),
                        inline=True)

        embed.add_field(name="🔮 **ENERGY SUPREMACY**",
                        value="`{:,} SP`".format(highest_sp),
                        inline=True)

        embed.add_field(
            name="🍀 **ORACLE'S PROPHECY**",
            value="`The cosmic winds favor those who dare to dream!`",
            inline=False)

        embed.set_footer(
            text=
            "🔮 Fortune flows through cosmic channels • Embrace your spiritual destiny! 🔮"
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
            title="💸🌑 **VOID TRIBUTE COLLECTORS** 🌑💸",
            description=
            "```The darkness hungers and these souls have fed it well...```",
            color=0x8B0000)

        medal_emojis = ["💀", "🌑", "💸", "⚫", "🕳️", "🌚", "⚰️", "🗿", "💔", "🔮"]

        tribute_text = ""
        total_lost = 0
        highest_loss = 0

        for i, user_data in enumerate(monthly_stats[:10]):
            user = self.bot.get_user(int(user_data['user_id']))
            username = user.display_name if user else "Lost Soul"
            losses = int(user_data.get('losses', 0))
            total_lost += losses

            if i == 0:
                highest_loss = losses
                void_title = "💀 **VOID CHAMPION**"
            elif i == 1:
                void_title = "🌑 **DARKNESS BEARER**"
            elif i == 2:
                void_title = "💸 **TRIBUTE MASTER**"
            else:
                void_title = "⚫ **Void Servant**"

            tribute_text += "{} {} **{}** - `{:,}` SP lost\n".format(
                medal_emojis[i], void_title, username, losses)

        if not tribute_text:
            tribute_text = "``````"

        embed.add_field(name="💸 **THE VOID'S CHOSEN VESSELS**",
                        value=tribute_text,
                        inline=False)

        embed.add_field(name="🌑 **TOTAL VOID TRIBUTE**",
                        value="`{:,} SP`".format(total_lost),
                        inline=True)

        embed.add_field(name="💀 **SUPREME SACRIFICE**",
                        value="`{:,} SP`".format(highest_loss),
                        inline=True)

        embed.add_field(name="⚖️ **COSMIC BALANCE**",
                        value="`The void consumes all`",
                        inline=True)

        embed.set_footer(
            text=
            "💸 Every loss fuels the cosmic darkness • The void remembers all! 💸"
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
