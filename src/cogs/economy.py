"""Economy commands with EPIC flashy embeds and cosmic themes."""

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from src.core.config import settings
import discord
from discord.ext import commands

from src.core.database import DatabaseManager
from src.utils.cooldowns import CooldownManager

# FIXED: Add logger initialization
logger = logging.getLogger(__name__)


class EconomyCog(commands.Cog):
    """Economy system commands with EPIC cosmic flair."""

    def __init__(self, bot):
        self.bot = bot
        self.db: DatabaseManager = bot.db
        self.cooldowns = CooldownManager()

    def make_streak_bar(self, streak: int, max_streak: int = 5) -> str:
        """Create a colored streak progress bar."""
        return ''.join('🟩' if i < streak else '🟥' for i in range(max_streak))

    @commands.command(name='daily')
    @commands.guild_only()
    @commands.cooldown(1, 86400, commands.BucketType.user)
    async def claim_daily(self, ctx: commands.Context) -> None:
        """⚡ Harvest your cosmic energy from the universe! ⚡"""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.")
            return

        # FIXED: Safe guild access
        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        try:
            user = await self.db.get_user(ctx.author.id)
            if user is None:
                user = await self.db.create_user(ctx.author.id, ctx.guild.id)
                if user is None:
                    await ctx.send("❌ Failed to initialize user data. Please contact an administrator.")
                    return
        except Exception as e:
            logger.error(f"Database error for user {ctx.author.id}: {e}")
            await ctx.send("❌ Database error. Please try again later.")
            return

        # FIXED: Check if user can claim daily (with proper null safety)
        if hasattr(user, 'can_claim_daily') and not user.can_claim_daily():
            if user.last_daily is None:
                pass  # Allow first claim
            else:
                last_daily = user.last_daily
                now = datetime.now(timezone.utc)

                # Handle timezone-naive datetime from database
                if last_daily and last_daily.tzinfo is None:
                    last_daily = last_daily.replace(tzinfo=timezone.utc)

                if last_daily and (now - last_daily).total_seconds() < 86400:
                    next_claim = last_daily + timedelta(days=1)
                    time_left = next_claim - datetime.now(timezone.utc)
                    hours, remainder = divmod(int(time_left.total_seconds()),
                                              3600)
                    minutes = remainder // 60
                    seconds = remainder % 60

                    # Create a visual cooldown progress bar
                    total_seconds = 86400  # 24 hours in seconds
                    elapsed_seconds = 86400 - time_left.total_seconds()
                    progress_percent = (elapsed_seconds / total_seconds) * 100
                    
                    # Create epic progress bar (20 characters)
                    bar_length = 20
                    filled_blocks = int((progress_percent / 100) * bar_length)
                    progress_bar = '█' * filled_blocks + '░' * (bar_length - filled_blocks)
                    
                    # Determine energy status based on progress
                    if progress_percent >= 90:
                        energy_status = "🌟 **NEARLY COMPLETE**"
                        energy_color = 0x32CD32
                        energy_desc = "The cosmic energies are almost ready to burst forth!"
                    elif progress_percent >= 70:
                        energy_status = "⚡ **BUILDING INTENSITY**"
                        energy_color = 0xFF8C00
                        energy_desc = "Power levels are rising steadily across the cosmos!"
                    elif progress_percent >= 40:
                        energy_status = "🔮 **GATHERING FORCE**"
                        energy_color = 0x4169E1
                        energy_desc = "The universe is collecting mystical energies..."
                    else:
                        energy_status = "🌙 **EARLY MEDITATION**"
                        energy_color = 0x8A2BE2
                        energy_desc = "The cosmic cycle has just begun its sacred rhythm."

                    embed = discord.Embed(
                        title="⏰🌌 **COSMIC ENERGY RECHARGING** 🌌⏰",
                        description=f"```{energy_desc}```",
                        color=energy_color)

                    # Enhanced time display with better formatting
                    embed.add_field(
                        name="⏳ **ENERGY RESTORATION COUNTDOWN**",
                        value="```🕐 {} hours, {} minutes, {} seconds remaining\n⚡ Progress: {:.1f}% complete```".format(
                            hours, minutes, seconds, progress_percent),
                        inline=False)

                    # Visual progress bar
                    embed.add_field(
                        name="📊 **COSMIC ENERGY ACCUMULATION**",
                        value="```{}  {:.1f}%\n{}```".format(
                            progress_bar, progress_percent, energy_status),
                        inline=False)

                    # Add current streak info if available
                    if hasattr(user, 'daily_streak') and user.daily_streak:
                        streak_bar = self.make_streak_bar(user.daily_streak, 5)
                        embed.add_field(
                            name="🔥 **CURRENT STREAK POWER**",
                            value="```{} ({}/5 days)\nStreak bonus awaiting activation!```".format(
                                streak_bar, user.daily_streak),
                            inline=True)

                    # Next reward preview
                    base_reward = 300
                    role_ids = [role.id for role in ctx.author.roles]
                    role_bonus = 0
                    try:
                        admin_role_id = settings.get_role_id('admin')
                        hmw_role_id = settings.get_role_id('hmw')
                        booster_role_id = settings.get_role_id('booster')

                        if admin_role_id in role_ids:
                            role_bonus = 100
                        elif hmw_role_id in role_ids or booster_role_id in role_ids:
                            role_bonus = 50
                    except ValueError:
                        role_bonus = 0

                    next_reward = base_reward + role_bonus
                    if hasattr(user, 'daily_streak') and user.daily_streak >= 4:
                        next_reward *= 2  # Show potential legendary bonus

                    embed.add_field(
                        name="💎 **AWAITING COSMIC REWARD**",
                        value="```{:,} Spirit Points ready for harvest{}```".format(
                            next_reward,
                            "\n🌟 LEGENDARY BONUS ACTIVE!" if hasattr(user, 'daily_streak') and user.daily_streak >= 4 else ""),
                        inline=True)

                    embed.add_field(
                        name="🔮 **COSMIC WISDOM**",
                        value="```The universe operates on divine timing.\nGreat power requires great patience.\nYour dedication shapes destiny itself.```",
                        inline=False)

                    # Set thumbnail to user's avatar for personalization
                    embed.set_thumbnail(url=ctx.author.display_avatar.url)
                    
                    embed.set_footer(
                        text="🌌 The cosmic cycle is eternal • Your next harvest approaches! 🌌"
                    )
                    await ctx.send(embed=embed)
                    return

        # Calculate reward based on roles
        base_reward = 300
        role_bonus = 0

        role_ids = [role.id for role in ctx.author.roles]
        try:
            admin_role_id = settings.get_role_id('admin')
            hmw_role_id = settings.get_role_id('hmw')
            booster_role_id = settings.get_role_id('booster')

            if admin_role_id in role_ids:
                role_bonus = 100
            elif hmw_role_id in role_ids or booster_role_id in role_ids:
                role_bonus = 50
        except ValueError as e:
            logger.error(f"Role configuration error: {e}")
            # Continue with no bonus if roles not configured
            role_bonus = 0

        # FIXED: Update streak with proper null safety
        streak = 1  # Default value
        if hasattr(user, 'update_daily_streak'):
            streak = user.update_daily_streak()
        else:
            # Manual streak handling if method doesn't exist
            if hasattr(user, 'daily_streak') and user.daily_streak is not None:
                user.daily_streak += 1
                streak = user.daily_streak
            else:
                user.daily_streak = 1
                streak = 1

        total_reward = base_reward + role_bonus
        show_full_bar = False

        # Streak bonus with epic messaging
        if streak >= 5:
            total_reward *= 2
            show_full_bar = True  # Show completed bar before reset
            user.daily_streak = 0

        # FIXED: Handle None spirit_points with proper initialization
        if not hasattr(user, 'spirit_points') or user.spirit_points is None:
            user.spirit_points = 100

        user.spirit_points = user.spirit_points + total_reward
        user.last_daily = datetime.now(timezone.utc)  # Update last daily claim
        await self.db.update_user(user)

        # Log transaction
        await self.db.add_transaction(
            ctx.author.id, 'daily_reward', total_reward, 'spirit_points',
            f"Daily cosmic energy harvest (streak: {streak})")

        # Create EPIC response embed
        if show_full_bar:
            embed = discord.Embed(
                title="🌟🔥 **LEGENDARY STREAK ACHIEVED!** 🔥🌟",
                description=
                "```The cosmos erupts in celebration of your dedication!```",
                color=0xFF1493)
        else:
            embed = discord.Embed(
                title="⚡🌟 **COSMIC ENERGY HARVESTED** 🌟⚡",
                description=
                "```The universe has granted you its divine blessing!```",
                color=0x4169E1)

        embed.add_field(name="💎 **ENERGY RECEIVED**",
                        value="```{:,} Spirit Points```".format(total_reward),
                        inline=True)

        embed.add_field(name="🔋 **CURRENT POWER LEVEL**",
                        value="```{:,} Spirit Points```".format(
                            user.spirit_points or 0),
                        inline=True)

        # 🔥 EPIC COLORED STREAK BAR
        display_streak = 5 if show_full_bar else streak
        streak_bar = self.make_streak_bar(display_streak, 5)
        remaining_streak = 0 if show_full_bar else 5 - streak

        embed.add_field(
            name="🔥 **COSMIC STREAK PROGRESSION**",
            value="```{} ({}/5) - {} more for legendary bonus!```".format(
                streak_bar, display_streak, remaining_streak),
            inline=False)

        if role_bonus:
            embed.add_field(
                name="👑 **COSMIC HIERARCHY BONUS**",
                value="```+{:,} SP for your esteemed rank!```".format(
                    role_bonus),
                inline=True)

        if show_full_bar:
            embed.add_field(
                name="🌟 **STREAK LEGEND BONUS**",
                value="```Base reward doubled: {:,} → {:,} SP```".format(
                    total_reward // 2, total_reward),
                inline=False)

        embed.add_field(
            name="🔮 **TOMORROW'S PROPHECY**",
            value="```Return tomorrow to continue your cosmic ascension!```",
            inline=False)

        embed.set_footer(
            text=
            "🌌 Daily cosmic energy cycle complete • The universe provides! 🌌")
        await ctx.send(embed=embed)

    @commands.command(name='balance', aliases=['bal'])
    async def check_balance(self,
                            ctx: commands.Context,
                            member: Optional[discord.Member] = None) -> None:
        """💰 Behold the cosmic wealth and power levels! 💰"""
        target = member or ctx.author

        # FIXED: Safe guild access
        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        user = await self.db.get_user(target.id)

        # FIXED: Handle None user
        if user is None:
            user = await self.db.create_user(target.id, ctx.guild.id)
            if user is None:
                await ctx.send("❌ Failed to retrieve user data.")
                return

        embed = discord.Embed(
            title="💎✨ **{}'S COSMIC TREASURY** ✨💎".format(
                target.display_name.upper()),
            description=
            "```Behold the accumulated wealth of a cosmic cultivator!```",
            color=0xFFD700)

        # FIXED: Safe access to balance and spirit_points
        balance = getattr(user, 'balance', 0) or 0
        spirit_points = getattr(user, 'spirit_points', 0) or 0
        total_wealth = balance + spirit_points

        embed.add_field(name="💎 **SPIRIT STONES**",
                        value="```{:,} SS```".format(balance),
                        inline=True)

        embed.add_field(name="⚡ **SPIRIT POINTS**",
                        value="```{:,} SP```".format(spirit_points),
                        inline=True)

        embed.add_field(name="🌟 **TOTAL COSMIC WEALTH**",
                        value="```{:,} Total Value```".format(total_wealth),
                        inline=True)

        # Add wealth tier assessment
        if total_wealth >= 100000:
            wealth_status = "🏆 **COSMIC EMPEROR**"
            wealth_desc = "The universe bows to your power!"
        elif total_wealth >= 50000:
            wealth_status = "👑 **STELLAR SOVEREIGN**"
            wealth_desc = "Galaxies tremble at your wealth!"
        elif total_wealth >= 20000:
            wealth_status = "💎 **VOID MASTER**"
            wealth_desc = "Reality bends to your will!"
        elif total_wealth >= 5000:
            wealth_status = "🌟 **RISING LEGEND**"
            wealth_desc = "Your legend begins to spread!"
        else:
            wealth_status = "✨ **COSMIC NEWCOMER**"
            wealth_desc = "Your journey to greatness starts here!"

        embed.add_field(name="🎯 **COSMIC STATUS**",
                        value="```{}\n{}```".format(wealth_status,
                                                    wealth_desc),
                        inline=False)

        embed.set_thumbnail(url=target.display_avatar.url)
        embed.set_footer(
            text=
            "💫 Wealth transcends understanding • The cosmos acknowledges your power! 💫"
        )
        await ctx.send(embed=embed)

    @commands.command(name='ssbal')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def spirit_stones_balance(
            self,
            ctx: commands.Context,
            member: Optional[discord.Member] = None) -> None:
        """💎 Witness the crystallized cosmic wealth! 💎"""
        user_target = member or ctx.author

        # FIXED: Safe guild access
        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        user_data = await self.db.get_user(user_target.id)

        # FIXED: Handle None user
        if user_data is None:
            user_data = await self.db.create_user(user_target.id, ctx.guild.id)
            if user_data is None:
                await ctx.send("❌ Failed to retrieve user data.")
                return

        # FIXED: Safe access to balance
        balance = getattr(user_data, 'balance', 0) or 0

        # Epic wealth tier determination
        if balance >= 100000:
            tier, tier_color, tier_emoji = "COSMIC EMPEROR", 0xFFD700, "👑"
            tier_desc = "Reality itself acknowledges your supremacy!"
        elif balance >= 50000:
            tier, tier_color, tier_emoji = "STELLAR SOVEREIGN", 0x9932CC, "💎"
            tier_desc = "Galaxies sing tales of your wealth!"
        elif balance >= 20000:
            tier, tier_color, tier_emoji = "VOID MASTER", 0x4169E1, "⚡"
            tier_desc = "The darkness yields to your power!"
        elif balance >= 5000:
            tier, tier_color, tier_emoji = "RISING LEGEND", 0x32CD32, "🌟"
            tier_desc = "Your legend echoes through the cosmos!"
        else:
            tier, tier_color, tier_emoji = "COSMIC NEWCOMER", 0x708090, "✨"
            tier_desc = "Your ascension to greatness begins!"

        embed = discord.Embed(
            title="💎🌟 **{}'S CRYSTALLIZED POWER VAULT** 🌟💎".format(
                user_target.display_name.upper()),
            description="```Witness the accumulated crystallized power!```",
            color=tier_color)

        embed.add_field(name="💎 **CRYSTALLIZED WEALTH**",
                        value="```{:,} Spirit Stones```".format(balance),
                        inline=True)

        embed.add_field(name="🏅 **COSMIC HIERARCHY**",
                        value="```{} {}```".format(tier_emoji, tier),
                        inline=True)

        # Epic progress tracking
        next_requirements = [5000, 20000, 50000, 100000]
        next_tier = next((req for req in next_requirements if balance < req),
                         100000)

        if balance >= 100000:
            progress_percent = 100
            progress_desc = "MAXIMUM COSMIC POWER ACHIEVED!"
        else:
            progress_percent = min((balance / next_tier) * 100, 100)
            remaining = next_tier - balance
            progress_desc = "{:,} SS to next cosmic tier!".format(remaining)

        # Create epic progress bar
        bar_length = 12
        filled_blocks = int((progress_percent / 100) * bar_length)
        progress_bar = '█' * filled_blocks + '░' * (bar_length - filled_blocks)

        embed.add_field(name="📊 **ASCENSION PROGRESS**",
                        value="```{} {:.1f}%\n{}```".format(
                            progress_bar, progress_percent, progress_desc),
                        inline=False)

        embed.add_field(name="🔮 **COSMIC RECOGNITION**",
                        value="```{}```".format(tier_desc),
                        inline=False)

        embed.set_thumbnail(url=user_target.display_avatar.url)
        embed.set_footer(
            text="💎 Crystallized power eternal • Your wealth shapes reality! 💎"
        )
        await ctx.send(embed=embed)

    @commands.command(name='spbal')
    @commands.cooldown(1, 3, commands.BucketType.user)
    async def spirit_points_balance(
            self,
            ctx: commands.Context,
            member: Optional[discord.Member] = None) -> None:
        """⚡ Witness the raw cosmic energy flowing within! ⚡"""
        user_target = member or ctx.author

        # FIXED: Safe guild access
        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        user_data = await self.db.get_user(user_target.id)

        # FIXED: Handle None user
        if user_data is None:
            user_data = await self.db.create_user(user_target.id, ctx.guild.id)
            if user_data is None:
                await ctx.send("❌ Failed to retrieve user data.")
                return

        # FIXED: Safe access to spirit_points
        sp = getattr(user_data, 'spirit_points', 0) or 0

        # Epic energy tier determination
        if sp >= 50000:
            tier, tier_color, tier_emoji = "COSMIC STORM", 0xFF1493, "🌪️"
            tier_desc = "Your energy could reshape galaxies!"
        elif sp >= 25000:
            tier, tier_color, tier_emoji = "STELLAR INFERNO", 0xFF4500, "🔥"
            tier_desc = "Stars pale before your burning power!"
        elif sp >= 10000:
            tier, tier_color, tier_emoji = "VOID RADIANCE", 0x8A2BE2, "💫"
            tier_desc = "The darkness flees from your light!"
        elif sp >= 2000:
            tier, tier_color, tier_emoji = "BRIGHT AURORA", 0x4169E1, "🌟"
            tier_desc = "Your energy illuminates the cosmos!"
        else:
            tier, tier_color, tier_emoji = "SPIRIT SPARK", 0x20B2AA, "✨"
            tier_desc = "The first flames of cosmic power ignite!"

        embed = discord.Embed(
            title="⚡🌟 **{}'S COSMIC ENERGY NEXUS** 🌟⚡".format(
                user_target.display_name.upper()),
            description="```Feel the raw cosmic energy pulsing within!```",
            color=tier_color)

        embed.add_field(name="⚡ **RAW COSMIC ENERGY**",
                        value="```{:,} Spirit Points```".format(sp),
                        inline=True)

        embed.add_field(name="🔋 **ENERGY CLASSIFICATION**",
                        value="```{} {}```".format(tier_emoji, tier),
                        inline=True)

        # Epic flow rate tracking
        next_requirements = [2000, 10000, 25000, 50000]
        next_tier = next((req for req in next_requirements if sp < req), 50000)

        if sp >= 50000:
            flow_percent = 100
            flow_desc = "MAXIMUM ENERGY SATURATION!"
        else:
            flow_percent = min((sp / next_tier) * 100, 100)
            remaining = next_tier - sp
            flow_desc = "{:,} SP to next energy tier!".format(remaining)

        # Create epic energy flow bar
        bar_length = 12
        filled_blocks = int((flow_percent / 100) * bar_length)
        energy_bar = '⚡' * filled_blocks + '░' * (bar_length - filled_blocks)

        embed.add_field(name="🌊 **ENERGY FLOW INTENSITY**",
                        value="```{} {:.1f}%\n{}```".format(
                            energy_bar, flow_percent, flow_desc),
                        inline=False)

        embed.add_field(name="🔮 **COSMIC POWER ASSESSMENT**",
                        value="```{}```".format(tier_desc),
                        inline=False)

        embed.set_thumbnail(url=user_target.display_avatar.url)
        embed.set_footer(
            text="🌊 Energy flows eternal • The cosmos pulses through you! 🌊")
        await ctx.send(embed=embed)

    @commands.command(name='exchange')
    @commands.cooldown(1, 10, commands.BucketType.user)
    async def exchange_points(self, ctx: commands.Context,
                              amount: str) -> None:
        """🔄 Transform raw energy into crystallized power! 🔄"""
        # FIXED: Safe guild access
        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        user_data = await self.db.get_user(ctx.author.id)

        # FIXED: Handle None user
        if user_data is None:
            user_data = await self.db.create_user(ctx.author.id, ctx.guild.id)
            if user_data is None:
                await ctx.send("❌ Failed to initialize user data.")
                return

        # FIXED: Handle None values with proper initialization
        if not hasattr(user_data,
                       'spirit_points') or user_data.spirit_points is None:
            user_data.spirit_points = 100
        if not hasattr(user_data, 'balance') or user_data.balance is None:
            user_data.balance = 0

        if amount.lower() == "all":
            exchange_amount = user_data.spirit_points
        else:
            try:
                exchange_amount = int(amount.replace(',', ''))
                if exchange_amount <= 0:
                    embed = discord.Embed(
                        title="⚠️ **INVALID TRANSMUTATION AMOUNT** ⚠️",
                        description=
                        "```The cosmic energies refuse to process invalid amounts!```",
                        color=0xFF6347)
                    await ctx.send(embed=embed)
                    return
            except ValueError:
                embed = discord.Embed(
                    title="🚫 **TRANSMUTATION ERROR** 🚫",
                    description=
                    "```The transmutation circle cannot interpret your request!```",
                    color=0xFF4500)
                await ctx.send(embed=embed)
                return

        if exchange_amount > user_data.spirit_points:
            embed = discord.Embed(
                title="🚫 **INSUFFICIENT COSMIC ENERGY** 🚫",
                description=
                "```Your energy reserves are too low for this transmutation!```",
                color=0xFF4500)
            embed.add_field(
                name="⚡ **ENERGY ANALYSIS**",
                value=
                "```Requested: {:,} SP\nAvailable: {:,} SP\nDeficit: {:,} SP```"
                .format(exchange_amount, user_data.spirit_points,
                        exchange_amount - user_data.spirit_points),
                inline=False)
            embed.add_field(
                name="🔮 **SOLUTION**",
                value=
                "```Gather more cosmic energy through daily rituals and cosmic ventures!```",
                inline=False)
            await ctx.send(embed=embed)
            return

        # Store old values for epic display
        old_sp = user_data.spirit_points
        old_ss = user_data.balance

        # Perform EPIC cosmic transmutation
        user_data.spirit_points = user_data.spirit_points - exchange_amount
        user_data.balance = user_data.balance + exchange_amount
        await self.db.update_user(user_data)

        # Log the cosmic transaction
        await self.db.add_transaction(
            ctx.author.id, 'exchange', exchange_amount, 'spirit_points',
            f"Cosmic transmutation: {exchange_amount} SP → {exchange_amount} SS"
        )

        embed = discord.Embed(
            title="🔄✨ **COSMIC TRANSMUTATION COMPLETED** ✨🔄",
            description=
            "```The cosmic energies have been successfully crystallized!```",
            color=0x9932CC)

        embed.add_field(
            name="⚗️ **TRANSMUTATION FORMULA**",
            value="```{:,} Spirit Points → {:,} Spirit Stones```".format(
                exchange_amount, exchange_amount),
            inline=False)

        embed.add_field(
            name="📊 **NEW COSMIC BALANCES**",
            value=
            "```Spirit Points: {:,} SP\nSpirit Stones: {:,} SS\nTotal Wealth: {:,}```"
            .format(user_data.spirit_points or 0, user_data.balance or 0,
                    (user_data.spirit_points or 0) + (user_data.balance or 0)),
            inline=True)

        embed.add_field(
            name="💱 **TRANSMUTATION ANALYSIS**",
            value=
            "```Before: {:,} SP | {:,} SS\nAfter:  {:,} SP | {:,} SS\nTransformed: {:,} units```"
            .format(old_sp, old_ss, user_data.spirit_points or 0,
                    user_data.balance or 0, exchange_amount),
            inline=True)

        embed.add_field(
            name="🔮 **COSMIC WISDOM**",
            value=
            "```Your raw energy has been crystallized into eternal stones!```",
            inline=False)

        embed.set_footer(
            text=
            "⚗️ Perfect cosmic conversion • 1 SP = 1 SS • The universe provides! ⚗️"
        )
        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(EconomyCog(bot))
