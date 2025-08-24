"""Shop system with EPIC flashy embeds and cosmic marketplace."""

import discord
from discord.ext import commands
from datetime import datetime, timezone, timedelta
from src.core.config import settings


class ShopCog(commands.Cog):
    """Shop and item purchase system with EPIC cosmic flair."""

    def __init__(self, bot):
        self.bot = bot
        self.shop_items = {
            "nickname_lock": {
                "price": 5000,
                "desc": "🔒 1-week protection + !lockname ability",
                "emoji": "🛡️"
            },
            "temp_admin": {
                "price": 25000,
                "desc": "⚡ 24-hour cosmic admin power",
                "emoji": "👑"
            },
            "hmw_role": {
                "price": 50000,
                "desc": "<:daoCoins:1393842620324642826> Prestigious HMW status",
                "emoji": "🌟"
            },
            "name_change_card": {
                "price": 10000,
                "desc": "🃏 Reality-bending name magic",
                "emoji": "🔮"
            }
        }

    async def cog_command_error(self, ctx: commands.Context, error: Exception):
        """Handle cooldown errors for shop commands."""
        if isinstance(error, commands.CommandOnCooldown):
            # Format time remaining
            remaining_time = error.retry_after
            if remaining_time < 60:
                time_str = f"{int(remaining_time)} seconds"
            elif remaining_time < 3600:
                minutes = int(remaining_time // 60)
                seconds = int(remaining_time % 60)
                time_str = f"{minutes} minutes and {seconds} seconds"
            else:
                hours = int(remaining_time // 3600)
                minutes = int((remaining_time % 3600) // 60)
                time_str = f"{hours} hours and {minutes} minutes"

            # Determine command-specific message
            command_name = ctx.command.name if ctx.command else "this command"

            if command_name == "usename":
                title = "⏰🏷️ **NAME CHANGE COOLDOWN** 🏷️⏰"
                description = "```Your cosmic identity is still stabilizing from the last transformation!```"
                why_wait = "```Name changes have a cooldown to prevent spam and maintain cosmic order in the marketplace!```"
                suggestions = "```• Browse the shop with !shop\n• Check your current items\n• Plan your next purchase```"
                footer_text = "🏷️ Identity changes require cosmic stabilization time! 🏷️"
            else:
                title = "⏰🛒 **MARKETPLACE COOLDOWN** 🛒⏰"
                description = "```The cosmic marketplace needs time to process your last transaction!```"
                why_wait = "```Shop commands have cooldowns to ensure fair access and prevent spam!```"
                suggestions = "```• Use other commands while waiting\n• Check your balance with !bal\n• Plan your next purchase```"
                footer_text = "🛒 The cosmic marketplace respects time • Quality over speed! 🛒"

            embed = discord.Embed(
                title=title,
                description=description,
                color=0xFF6B47)

            embed.add_field(
                name="🔄 **Cooldown Active**",
                value=f"```You can use {command_name} again in {time_str}```",
                inline=False)

            embed.add_field(
                name="🎯 **Why the Wait?**",
                value=why_wait,
                inline=False)

            embed.add_field(
                name="🌟 **What to Do?**",
                value=suggestions,
                inline=False)

            embed.set_footer(text=footer_text)
            await ctx.send(embed=embed, delete_after=30)
        else:
            # Let other errors bubble up to the global handler
            raise error

    @commands.command(name='shop')
    @commands.cooldown(1, 5, commands.BucketType.guild)
    async def display_shop(self, ctx: commands.Context) -> None:
        """🏪 Behold the legendary cosmic emporium! 🏪"""
        embed = discord.Embed(
            title="🏪✨ **LEGENDARY COSMIC EMPORIUM** ✨🏪",
            description=
            "```Welcome to the legendary cosmic marketplace where mortals transcend their limitations!```",
            color=0xFF6B35)

        shop_display = ""
        for index, (item_key, details) in enumerate(self.shop_items.items(),
                                                    start=1):
            item_name = item_key.replace('_', ' ').title()
            price = details['price']
            desc = details['desc']
            emoji = details['emoji']

            shop_display += "{} **{}. {}** {}\n```💰 Price: {:,} SS\n📜 {}```\n".format(
                emoji, index, item_name, emoji, price,
                desc.replace('{', '{{').replace('}', '}}'))

        embed.add_field(name="🛒 **LEGENDARY ARTIFACTS AVAILABLE**",
                        value=shop_display,
                        inline=False)

        embed.add_field(
            name="💳 **COSMIC TRANSACTION GUIDE**",
            value=
            "```Use !buy <number> to acquire legendary artifacts\nExample: !buy 1 (for Nickname Lock)```",
            inline=False)

        embed.add_field(
            name="🔮 **MERCHANT'S WISDOM**",
            value=
            "```Choose wisely, mortal • Each artifact holds immense cosmic power```",
            inline=False)

        embed.set_footer(
            text=
            "⚡ Spiritual artifacts transcend mortal limitations • The cosmos provides! ⚡"
        )
        await ctx.send(embed=embed)

    @commands.command(name='buy')
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def purchase_item(self, ctx: commands.Context,
                            item_number: int) -> None:
        """💰 Acquire legendary cosmic artifacts! 💰"""
        user_data = await self.bot.db.get_user(ctx.author.id)
        item_list = list(self.shop_items.keys())

        if item_number < 1 or item_number > len(item_list):
            embed = discord.Embed(
                title="⚠️ **INVALID ARTIFACT SELECTION** ⚠️",
                description=
                "```The cosmic emporium recognizes only valid selections!```",
                color=0xFF6347)
            embed.add_field(name="🎯 **VALID SELECTIONS**",
                            value="```Please choose between 1-{}```".format(
                                len(item_list)),
                            inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        item_key = item_list[item_number - 1]
        item_data = self.shop_items[item_key]
        item_name = item_key.replace('_', ' ').title()

        if user_data.balance < item_data["price"]:
            shortage = item_data["price"] - user_data.balance
            embed = discord.Embed(
                title="💸🌌 **INSUFFICIENT COSMIC WEALTH** 🌌💸",
                description=
                "```Your cosmic coffers lack the required spiritual essence!```",
                color=0xFF6347)

            embed.add_field(
                name="<:daoCoins:1393842620324642826> **FINANCIAL ANALYSIS**",
                value=
                "```{} Artifact: {}\n💰 Required: {:,} SS\n💳 Available: {:,} SS\n💸 Shortage: {:,} SS```"
                .format(item_data['emoji'], item_name, item_data["price"],
                        user_data.balance, shortage),
                inline=False)

            embed.add_field(
                name="🔮 **WEALTH ACQUISITION PATHS**",
                value=
                "```• Complete daily cosmic rituals (!daily)\n• Engage in legendary gambling (!coinflip, !roll)\n• Participate in cosmic challenges```",
                inline=False)

            embed.set_footer(
                text=
                "<:daoCoins:1393842620324642826> Accumulate more cosmic wealth to claim legendary artifacts! <:daoCoins:1393842620324642826>"
            )
            await ctx.send(embed=embed)
            return

        # Process purchase with epic flair
        success, message = await self._handle_item_purchase(
            ctx, item_key, user_data, item_data)

        if success:
            # Deduct cost
            old_balance = user_data.balance
            user_data.balance -= item_data["price"]
            await self.bot.db.update_user(user_data)

            # Log transaction
            await self.bot.db.add_transaction(
                ctx.author.id, 'shop_purchase', -item_data["price"], 'balance',
                "Purchased cosmic artifact: {}".format(item_key))

            embed = discord.Embed(
                title="✅🌟 **LEGENDARY ACQUISITION COMPLETE** 🌟✅",
                description=
                "```The cosmic forces have blessed your transaction!```",
                color=0x00FF7F)

            embed.add_field(name="🎁 **ACQUIRED ARTIFACT**",
                            value="```{} {}\n📜 {}```".format(
                                item_data['emoji'], item_name,
                                item_data['desc']),
                            inline=True)

            embed.add_field(
                name="💰 **COSMIC TRANSACTION**",
                value=
                "```💸 Cost: {:,} SS\n💳 Remaining: {:,} SS\n📊 Spent: {:.1f}% of wealth```"
                .format(item_data['price'], user_data.balance,
                        (item_data['price'] / old_balance) * 100),
                inline=True)

            embed.add_field(name="🌟 **ACTIVATION STATUS**",
                            value="```✅ Immediately Active```",
                            inline=True)

            embed.add_field(name="🔮 **COSMIC BLESSING**",
                            value="```{}```".format(message),
                            inline=False)

            embed.set_footer(
                text=
                "🌟 Legendary power acquired • Your cosmic journey ascends to new heights! 🌟"
            )
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="❌🌑 **COSMIC ACQUISITION FAILURE** 🌑❌",
                description=
                "```The cosmic forces have interfered with your transaction!```",
                color=0xFF0000)

            embed.add_field(name="🚫 **FAILURE ANALYSIS**",
                            value="```{}```".format(message),
                            inline=False)

            embed.add_field(
                name="🔮 **RECOMMENDED ACTIONS**",
                value=
                "```• Verify server permissions\n• Ensure role availability\n• Contact cosmic administrators```",
                inline=False)

            embed.set_footer(
                text=
                "💀 The void whispers of interference • Seek cosmic guidance! 💀"
            )
            await ctx.send(embed=embed)

    @commands.command(name='usename')
    @commands.cooldown(1, 300, commands.BucketType.user)
    @commands.guild_only()
    async def use_name_change(self, ctx: commands.Context,
                              member: discord.Member, *,
                              nickname: str) -> None:
        """🃏 Unleash reality-bending name magic! 🃏"""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.")
            return

        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        # Check bot's role hierarchy vs target's role
        if ctx.guild.me.top_role <= member.top_role:
            embed = discord.Embed(
                title="⚡🚫 **INSUFFICIENT BOT AUTHORITY** 🚫⚡",
                description="```The bot's cosmic power is insufficient to change this user's name!```",
                color=0xFF0000)

            embed.add_field(
                name="👑 **ROLE HIERARCHY ANALYSIS**",
                value=f"```Bot's Highest Role: {ctx.guild.me.top_role.name}\nTarget's Highest Role: {member.top_role.name}\nBot Authority Level: INSUFFICIENT```",
                inline=False)

            embed.add_field(
                name="🔮 **COSMIC SOLUTION**",
                value="```• Choose targets with lower roles\n• Ask admins to move bot role higher\n• Target users without elevated permissions```",
                inline=False)

            embed.add_field(
                name="⚠️ **COSMIC WISDOM**",
                value="```Discord's role hierarchy prevents bots from modifying users with equal or higher roles for security purposes.```",
                inline=False)

            embed.set_footer(
                text="💀 The cosmic hierarchy blocks your magic • Choose weaker targets! 💀")
            await ctx.send(embed=embed)
            return

        # Check if target has nickname lock
        is_locked = await self.bot.db.is_nickname_locked(member.id)
        if is_locked:
            embed = discord.Embed(
                title="🔒⚰️ **COSMIC PROTECTION BARRIER** ⚰️🔒",
                description=
                "```The target's nickname is protected by cosmic lock magic!```",
                color=0xFF0000)

            embed.add_field(
                name="🛡️ **PROTECTION STATUS**",
                value="```🔒 Target has active nickname lock\n⚡ Immune to name change magic```",
                inline=True)

            embed.add_field(
                name="🔮 **COSMIC WISDOM**",
                value=
                "```• Target purchased nickname protection\n• Lock magic prevents all changes\n• Choose unprotected targets```",
                inline=False)

            embed.set_footer(
                text=
                "💀 The cosmic locks resist your magic • Find unprotected souls! 💀"
            )
            await ctx.send(embed=embed)
            return

        # Check if user has purchased a name change card
        user_data = await self.bot.db.get_user(ctx.author.id)
        has_name_change_card = await self.bot.db.has_name_change_card(ctx.author.id)

        if not has_name_change_card:
            embed = discord.Embed(
                title="🚫🃏 **NO NAME CHANGE CARD DETECTED** 🃏🚫",
                description="```You need to purchase a name change card first!```",
                color=0xFF6347)

            embed.add_field(
                name="🛒 **ACQUIRE NAME MAGIC**",
                value="```Use !shop to purchase name change card\nCost: 10,000 SS for reality-bending power```",
                inline=False)

            embed.add_field(
                name="🔮 **CARD BENEFITS**",
                value="```• Change anyone's nickname with !usename\n• Reality-bending name magic\n• 2-day transformation duration```",
                inline=False)

            embed.set_footer(text="🃏 Name magic requires cosmic investment • Visit the shop! 🃏")
            await ctx.send(embed=embed)
            return

        # Epic validation checks
        if len(nickname) > 32:
            embed = discord.Embed(
                title="⚠️ **NAME MAGIC LIMITATION** ⚠️",
                description=
                "```The cosmic forces limit nickname length to maintain reality stability!```",
                color=0xFF6347)
            embed.add_field(
                name="📏 **LENGTH ANALYSIS**",
                value=
                "```Current Length: {} characters\nExcess Characters: {}\nMaximum Allowed: 32 characters```"
                .format(len(nickname),
                        len(nickname) - 32),
                inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        if not nickname.replace(' ', '').replace('-', '').replace(
                '_', '').isalnum():
            embed = discord.Embed(
                title="🚫 **FORBIDDEN NAME MAGIC** 🚫",
                description=
                "```The cosmic forces reject names containing forbidden symbols!```",
                color=0xFF4500)
            embed.add_field(
                name="🔮 **COSMIC NAME RULES**",
                value=
                "```• Only letters, numbers, spaces, hyphens, and underscores allowed\n• Special characters disrupt the cosmic balance```",
                inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        original_nick = member.nick if member.nick else member.name

        try:
            # Epic name change ritual
            await member.edit(
                nick=nickname,
                reason="🃏 Reality bent by cosmic name magic • {}".format(
                    ctx.author))

            # Record change for auto-revert
            expires_at = (datetime.now(timezone.utc) +
                          timedelta(days=2)).isoformat()
            await self.bot.db.add_name_change_card(ctx.author.id, member.id,
                                                   original_nick, nickname,
                                                   expires_at, ctx.guild.id)

            # Remove the name change card after successful use (single-use item)
            await self.bot.db.remove_name_change_card_ownership(ctx.author.id)

            embed = discord.Embed(
                title="🃏✨ **REALITY-BENDING NAME MAGIC UNLEASHED** ✨🃏",
                description=
                "```The fabric of reality bends to your cosmic will!```",
                color=0xFF1493)

            embed.add_field(name="🎯 **TARGET TRANSFORMED**",
                            value="```👤 Target: {}\n🆔 User ID: {}```".format(
                                member.display_name, member.id),
                            inline=True)

            embed.add_field(
                name="🔄 **NAME TRANSMUTATION**",
                value="```🔸 Original: {}\n🔹 New Form: {}```".format(
                    original_nick, nickname),
                inline=True)

            embed.add_field(
                name="⏰ **MAGIC DURATION**",
                value="```⏱️ Active for 2 days\n🔄 Auto-revert enabled```",
                inline=True)

            embed.add_field(
                name="🌟 **COSMIC SPELL DETAILS**",
                value=
                "```🧙‍♂️ Caster: {}\n📅 Cast Time: {}\n🌌 Reality altered successfully```"
                .format(
                    ctx.author.display_name,
                    datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
                inline=False)

            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_footer(
                text=
                "🃏 Reality bends to your will • Name magic expires in 2 days • The cosmos remembers! 🃏"
            )
            await ctx.send(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="🚫⚰️ **COSMIC PERMISSION BARRIER** ⚰️🚫",
                description=
                "```The target's cosmic defenses are too powerful for your magic!```",
                color=0xFF0000)

            embed.add_field(
                name="🛡️ **BARRIER ANALYSIS**",
                value=
                "```🎯 Target: {}\n🚫 Permission Level: Too High\n⚡ Your Magic Power: Insufficient```"
                .format(member.display_name),
                inline=True)

            embed.add_field(
                name="🔮 **COSMIC WISDOM**",
                value=
                "```• Target has higher role hierarchy\n• Server permissions block name changes\n• Choose targets with lower cosmic rank```",
                inline=False)

            embed.set_footer(
                text=
                "💀 The void laughs at your futile attempt • Choose weaker targets! 💀"
            )
            await ctx.send(embed=embed)

    @commands.command(name='lockname')
    @commands.cooldown(1, 300, commands.BucketType.user)
    @commands.guild_only()
    async def lock_own_name(self, ctx: commands.Context, *, nickname: str) -> None:
        """🔒 Lock your own nickname using nickname lock protection! 🔒"""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.")
            return

        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        # Check if user owns a nickname lock item
        has_lock_item = await self.bot.db.has_nickname_lock_item(ctx.author.id)
        if not has_lock_item:
            embed = discord.Embed(
                title="🚫🔒 **NO NICKNAME LOCK ITEM** 🔒🚫",
                description="```You need to purchase a nickname lock first!```",
                color=0xFF6347)

            embed.add_field(
                name="🛒 **ACQUIRE NICKNAME LOCK**",
                value="```Use !shop to purchase nickname lock\nCost: 5,000 SS for 1-week protection item```",
                inline=False)

            embed.add_field(
                name="🔮 **LOCK BENEFITS**",
                value="```• Single-use protection item\n• Activate with !lockname command\n• 1-week immunity from name changes```",
                inline=False)

            embed.set_footer(text="🛡️ Cosmic protection requires investment • Visit the shop! 🛡️")
            await ctx.send(embed=embed)
            return

        # Epic validation checks
        if len(nickname) > 32:
            embed = discord.Embed(
                title="⚠️ **NAME LOCK LIMITATION** ⚠️",
                description="```The cosmic forces limit nickname length to maintain reality stability!```",
                color=0xFF6347)
            embed.add_field(
                name="📏 **LENGTH ANALYSIS**",
                value="```Current Length: {} characters\nExcess Characters: {}\nMaximum Allowed: 32 characters```".format(
                    len(nickname), len(nickname) - 32),
                inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        if not nickname.replace(' ', '').replace('-', '').replace('_', '').isalnum():
            embed = discord.Embed(
                title="🚫 **FORBIDDEN NAME LOCK** 🚫",
                description="```The cosmic forces reject names containing forbidden symbols!```",
                color=0xFF4500)
            embed.add_field(
                name="🔮 **COSMIC NAME RULES**",
                value="```• Only letters, numbers, spaces, hyphens, and underscores allowed\n• Special characters disrupt the cosmic balance```",
                inline=False)
            await ctx.send(embed=embed, delete_after=15)
            return

        original_nick = ctx.author.nick if ctx.author.nick else ctx.author.name

        try:
            # Epic name lock ritual
            await ctx.author.edit(
                nick=nickname,
                reason="🔒 Self-nickname locked by cosmic protection • {}".format(ctx.author))

            # Activate nickname protection for 1 week and consume the lock item
            await self.bot.db.add_nickname_lock(ctx.author.id, duration_hours=168)
            await self.bot.db.remove_nickname_lock_ownership(ctx.author.id)

            embed = discord.Embed(
                title="🔒✨ **COSMIC SELF-PROTECTION ACTIVATED** ✨🔒",
                description="```Your identity is now locked in the cosmic fabric for 1 week!```",
                color=0x4169E1)

            embed.add_field(
                name="🎯 **IDENTITY LOCKED**",
                value="```👤 User: {}\n🆔 User ID: {}```".format(
                    ctx.author.display_name, ctx.author.id),
                inline=True)

            embed.add_field(
                name="🔄 **NAME TRANSFORMATION**",
                value="```🔸 Previous: {}\n🔹 Locked Form: {}```".format(
                    original_nick, nickname),
                inline=True)

            embed.add_field(
                name="🛡️ **PROTECTION STATUS**",
                value="```🔒 Self-locked and protected for 1 week\n⚡ Immune to !usename attacks\n🗓️ Lock expires automatically```",
                inline=True)

            embed.add_field(
                name="🌟 **COSMIC LOCK DETAILS**",
                value="```🧙‍♂️ Self-Caster: {}\n📅 Lock Time: {}\n🛡️ Protection remains active```".format(
                    ctx.author.display_name,
                    datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")),
                inline=False)

            embed.set_thumbnail(url=ctx.author.display_avatar.url)
            embed.set_footer(
                text="🔒 Your identity is cosmically protected • Use protection wisely! 🔒")
            await ctx.send(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="🚫⚰️ **COSMIC PERMISSION BARRIER** ⚰️🚫",
                description="```The server's cosmic defenses prevent nickname changes!```",
                color=0xFF0000)

            embed.add_field(
                name="🛡️ **BARRIER ANALYSIS**",
                value="```🎯 Target: You\n🚫 Server Permission: Restricted\n⚡ Action: Blocked by server settings```",
                inline=True)

            embed.add_field(
                name="🔮 **COSMIC WISDOM**",
                value="```• Server doesn't allow nickname changes\n• Contact administrators for permissions\n• Your protection remains active```",
                inline=False)

            embed.set_footer(
                text="💀 Server barriers block your cosmic ritual • Seek admin assistance! 💀")
            await ctx.send(embed=embed)

    async def _handle_item_purchase(self, ctx, item_key: str, user_data,
                                    item_data) -> tuple[bool, str]:
        """Handle specific item purchase logic with epic flair."""
        try:
            if item_key == "nickname_lock":
                # Add nickname lock to user's inventory (not activated yet)
                success = await self.bot.db.add_nickname_lock_ownership(ctx.author.id)
                return success, "Nickname lock acquired - use !lockname to activate 1-week protection" if success else "Failed to bind the nickname lock to your cosmic essence"

            elif item_key == "temp_admin":
                return await self._handle_temp_admin_purchase(ctx, user_data)

            elif item_key == "hmw_role":
                return await self._handle_hmw_role_purchase(ctx, user_data)

            elif item_key == "name_change_card":
                success = await self.bot.db.add_name_change_card_ownership(ctx.author.id)
                return success, "Reality-bending name magic card added to your cosmic arsenal - use !usename to reshape others" if success else "Failed to bind the name change card to your cosmic essence"

        except Exception as e:
            return False, "Cosmic interference detected: {}".format(str(e))

        return True, "Legendary artifact successfully bonded to your cosmic essence"

    async def _handle_temp_admin_purchase(self, ctx,
                                          user_data) -> tuple[bool, str]:
        """Handle temporary admin role purchase with epic flair."""
        if ctx.guild is None:
            return False, "This cosmic ritual can only be performed within a guild nexus"

        try:
            # Get temp admin role using settings
            temp_admin_role_id = settings.get_role_id('temp_admin')
            temp_admin_role = ctx.guild.get_role(temp_admin_role_id)

            if not temp_admin_role:
                return False, "The temporary admin role has vanished from this cosmic realm"

            # Grant role with epic ceremony
            await ctx.author.add_roles(
                temp_admin_role,
                reason=
                "🌟 Cosmic admin power purchased • 24-hour reality authority granted"
            )

            # Record expiration
            expires_at = (datetime.now(timezone.utc) +
                          timedelta(hours=24)).isoformat()
            guild_id = ctx.guild.id
            await self.bot.db.add_temp_admin(ctx.author.id, expires_at,
                                             guild_id)

            return True, "COSMIC ADMIN POWER GRANTED! You now wield reality-bending authority for 24 hours"

        except ValueError as e:
            return False, f"Role configuration error: {str(e)}"
        except Exception as e:
            return False, "The cosmic forces reject your ascension: {}".format(
                e)

    async def _handle_hmw_role_purchase(self, ctx,
                                        user_data) -> tuple[bool, str]:
        """Handle HMW role purchase with epic flair."""
        if ctx.guild is None:
            return False, "This legendary transformation requires a guild nexus"

        try:
            # Get HMW role using settings
            hmw_role_id = settings.get_role_id('hmw')
            hmw_role = ctx.guild.get_role(hmw_role_id)

            if not hmw_role:
                return False, "The legendary HMW role has transcended this cosmic plane"

            await ctx.author.add_roles(
                hmw_role,
                reason=
                "💎 HMW status purchased • Legendary transformation complete")
            return True, "LEGENDARY HMW STATUS ACHIEVED! Your cosmic rank has ascended to mythical heights permanently"

        except ValueError as e:
            return False, f"Role configuration error: {str(e)}"
        except Exception as e:
            return False, "The cosmic forces resist your transformation: {}".format(
                e)


async def setup(bot):
    await bot.add_cog(ShopCog(bot))