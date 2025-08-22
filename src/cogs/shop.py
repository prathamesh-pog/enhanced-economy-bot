
"""Shop system with EPIC flashy embeds and cosmic marketplace."""

import discord
from discord.ext import commands
from datetime import datetime, timezone, timedelta


class ShopCog(commands.Cog):
    """Shop and item purchase system with EPIC cosmic flair."""

    def __init__(self, bot):
        self.bot = bot
        self.shop_items = {
            "nickname_lock": {"price": 5000, "desc": "🔒 Eternal nickname protection", "emoji": "🛡️"},
            "temp_admin": {"price": 25000, "desc": "⚡ 1-hour cosmic admin power", "emoji": "👑"},
            "hmw_role": {"price": 50000, "desc": "💎 Prestigious HMW status", "emoji": "🌟"},
            "name_change_card": {"price": 10000, "desc": "🃏 Reality-bending name magic", "emoji": "🔮"}
        }

    @commands.command(name='shop')
    @commands.cooldown(1, 5, commands.BucketType.guild)
    async def display_shop(self, ctx: commands.Context) -> None:
        """🏪 Behold the legendary cosmic emporium! 🏪"""
        embed = discord.Embed(
            title="🏪✨ **LEGENDARY COSMIC EMPORIUM** ✨🏪",
            description="```Welcome to the most legendary marketplace in existence!```",
            color=0xFF6B35
        )

        shop_display = ""
        for index, (item_key, details) in enumerate(self.shop_items.items(), start=1):
            item_name = item_key.replace('_', ' ').title()
            price = details['price']
            desc = details['desc']
            emoji = details['emoji']

            shop_display += "{} **{}. {}** {}\n```Price: {:,} SS | {}```\n".format(
                emoji, index, item_name, emoji, price, desc
            )

        embed.add_field(
            name="🛒 **LEGENDARY ARTIFACTS AVAILABLE**",
            value=shop_display,
            inline=False
        )

        embed.add_field(
            name="💳 **COSMIC TRANSACTION GUIDE**",
            value="```Use !buy <number> to acquire legendary artifacts```",
            inline=False
        )

        embed.add_field(
            name="🔮 **MERCHANT'S WISDOM**",
            value="```Choose wisely - each artifact grants immense cosmic power!```",
            inline=False
        )

        embed.set_footer(text="⚡ Spiritual artifacts transcend mortal limitations • The cosmos provides! ⚡")
        await ctx.send(embed=embed)

    @commands.command(name='buy')
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def purchase_item(self, ctx: commands.Context, item_number: int) -> None:
        """💰 Acquire legendary cosmic artifacts! 💰"""
        user_data = await self.bot.db.get_user(ctx.author.id)
        item_list = list(self.shop_items.keys())

        if item_number < 1 or item_number > len(item_list):
            embed = discord.Embed(
                title="⚠️ **INVALID ARTIFACT SELECTION** ⚠️",
                description="```The cosmic merchant cannot locate the requested artifact!```",
                color=0xFF6347
            )
            embed.add_field(
                name="🎯 **VALID SELECTIONS**",
                value="```Choose a number between 1 and {}```".format(len(item_list)),
                inline=False
            )
            await ctx.send(embed=embed, delete_after=15)
            return

        item_key = item_list[item_number - 1]
        item_data = self.shop_items[item_key]
        item_name = item_key.replace('_', ' ').title()

        if user_data.balance < item_data["price"]:
            shortage = item_data["price"] - user_data.balance
            embed = discord.Embed(
                title="💸🌌 **INSUFFICIENT COSMIC WEALTH** 🌌💸",
                description="```Your cosmic treasury lacks the required crystallized power!```",
                color=0xFF6347
            )

            embed.add_field(
                name="💎 **FINANCIAL ANALYSIS**",
                value="```{} {} - {:,} SS Required\nCurrent Wealth: {:,} SS\nShortage: {:,} SS```".format(
                    item_data['emoji'], item_name, item_data["price"], user_data.balance, shortage
                ),
                inline=False
            )

            embed.add_field(
                name="🔮 **WEALTH ACQUISITION PATHS**",
                value="```• Daily cosmic energy harvesting\n• Legendary gambling victories\n• Strategic cosmic investments```",
                inline=False
            )

            embed.set_footer(text="💎 Accumulate more cosmic wealth to claim legendary artifacts! 💎")
            await ctx.send(embed=embed)
            return

        # Process purchase with epic flair
        success, message = await self._handle_item_purchase(ctx, item_key, user_data, item_data)

        if success:
            # Deduct cost
            old_balance = user_data.balance
            user_data.balance -= item_data["price"]
            await self.bot.db.update_user(user_data)

            # Log transaction
            await self.bot.db.add_transaction(
                ctx.author.id, 'shop_purchase', -item_data["price"], 'balance',
                "Purchased cosmic artifact: {}".format(item_key)
            )

            embed = discord.Embed(
                title="✅🌟 **LEGENDARY ACQUISITION COMPLETE** 🌟✅",
                description="```The cosmic artifact has been bound to your essence!```",
                color=0x00FF7F
            )

            embed.add_field(
                name="🎁 **ACQUIRED ARTIFACT**", 
                value="```{} {} - {}```".format(
                    item_data['emoji'], item_name, item_data['desc']
                ), 
                inline=True
            )

            embed.add_field(
                name="💰 **COSMIC TRANSACTION**", 
                value="```Cost: {:,} SS\nRemaining: {:,} SS\nWealth Used: {:.1f}%```".format(
                    item_data['price'], user_data.balance, (item_data['price']/old_balance)*100
                ), 
                inline=True
            )

            embed.add_field(
                name="🌟 **ACTIVATION STATUS**", 
                value="```Artifact successfully activated and ready for use!```", 
                inline=True
            )

            embed.add_field(
                name="🔮 **COSMIC BLESSING**",
                value="```{}```".format(message),
                inline=False
            )

            embed.set_footer(text="🌟 Legendary power acquired • Your cosmic journey ascends to new heights! 🌟")
            await ctx.send(embed=embed)
        else:
            embed = discord.Embed(
                title="❌🌑 **COSMIC ACQUISITION FAILURE** 🌑❌",
                description="```The cosmic forces have interfered with your acquisition!```",
                color=0xFF0000
            )

            embed.add_field(
                name="🚫 **FAILURE ANALYSIS**",
                value="```{}```".format(message),
                inline=False
            )

            embed.add_field(
                name="🔮 **RECOMMENDED ACTIONS**",
                value="```• Retry the cosmic ritual later\n• Consult the cosmic administrators\n• Ensure proper cosmic alignment```",
                inline=False
            )

            embed.set_footer(text="💀 The void whispers of interference • Seek cosmic guidance! 💀")
            await ctx.send(embed=embed)

    @commands.command(name='usename')
    @commands.cooldown(1, 300, commands.BucketType.user)
    @commands.guild_only()
    async def use_name_change(self, ctx: commands.Context, member: discord.Member, *, nickname: str) -> None:
        """🃏 Unleash reality-bending name magic! 🃏"""
        if not isinstance(ctx.author, discord.Member):
            await ctx.send("❌ This command can only be used in a server.")
            return

        if ctx.guild is None:
            await ctx.send("❌ This command can only be used in a server.")
            return

        # Epic validation checks
        if len(nickname) > 32:
            embed = discord.Embed(
                title="⚠️ **NAME MAGIC LIMITATION** ⚠️",
                description="```The cosmic naming ritual has length restrictions!```",
                color=0xFF6347
            )
            embed.add_field(
                name="📏 **LENGTH ANALYSIS**",
                value="```Current Length: {} characters\nExcess: {} characters over limit```".format(
                    len(nickname), len(nickname) - 32
                ),
                inline=False
            )
            await ctx.send(embed=embed, delete_after=15)
            return

        if not nickname.replace(' ', '').replace('-', '').replace('_', '').isalnum():
            embed = discord.Embed(
                title="🚫 **FORBIDDEN NAME MAGIC** 🚫",
                description="```The cosmic naming ritual rejects forbidden characters!```",
                color=0xFF4500
            )
            embed.add_field(
                name="🔮 **COSMIC NAME RULES**",
                value="```Only letters, numbers, spaces, hyphens, and underscores are permitted by the cosmic forces!```",
                inline=False
            )
            await ctx.send(embed=embed, delete_after=15)
            return

        original_nick = member.nick if member.nick else member.name

        try:
            # Epic name change ritual
            await member.edit(nick=nickname, reason="🃏 Reality bent by cosmic name magic • {}".format(ctx.author))

            # Record change for auto-revert
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat()
            await self.bot.db.add_name_change_card(
                ctx.author.id, member.id, original_nick, nickname, expires_at, ctx.guild.id
            )

            embed = discord.Embed(
                title="🃏✨ **REALITY-BENDING NAME MAGIC UNLEASHED** ✨🃏",
                description="```The fabric of reality has been altered by your cosmic power!```",
                color=0xFF1493
            )

            embed.add_field(
                name="🎯 **TARGET TRANSFORMED**", 
                value="```Target: {} (ID: {})```".format(
                    member.display_name, member.id
                ), 
                inline=True
            )

            embed.add_field(
                name="🔄 **NAME TRANSMUTATION**", 
                value="```\"{}\" → \"{}\"```".format(
                    original_nick, nickname
                ), 
                inline=True
            )

            embed.add_field(
                name="⏰ **MAGIC DURATION**", 
                value="```24 hours of reality alteration```", 
                inline=True
            )

            embed.add_field(
                name="🌟 **COSMIC SPELL DETAILS**",
                value="```Caster: {} wielded legendary name magic with devastating effect!```".format(ctx.author.display_name),
                inline=False
            )

            embed.set_thumbnail(url=member.display_avatar.url)
            embed.set_footer(text="🃏 Reality bends to your will • Name magic expires in 24 hours • The cosmos remembers! 🃏")
            await ctx.send(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="🚫⚰️ **COSMIC PERMISSION BARRIER** ⚰️🚫",
                description="```The target's cosmic defenses are too powerful for your magic!```",
                color=0xFF0000
            )

            embed.add_field(
                name="🛡️ **BARRIER ANALYSIS**",
                value="```Target {} possesses higher cosmic authority - name magic deflected```".format(member.display_name),
                inline=True
            )

            embed.add_field(
                name="🔮 **COSMIC WISDOM**",
                value="```Seek targets with weaker cosmic defenses or ascend your own power level!```",
                inline=False
            )

            embed.set_footer(text="💀 The void laughs at your futile attempt • Choose weaker targets! 💀")
            await ctx.send(embed=embed)

    async def _handle_item_purchase(self, ctx, item_key: str, user_data, item_data) -> tuple[bool, str]:
        """Handle specific item purchase logic with epic flair."""
        try:
            if item_key == "nickname_lock":
                success = await self.bot.db.add_nickname_lock(ctx.author.id)
                return success, "Eternal nickname protection activated - your identity is now reality-locked" if success else "Failed to bind your name to the cosmic fabric"

            elif item_key == "temp_admin":
                return await self._handle_temp_admin_purchase(ctx, user_data)

            elif item_key == "hmw_role":
                return await self._handle_hmw_role_purchase(ctx, user_data)

            elif item_key == "name_change_card":
                return True, "Reality-bending name magic card added to your cosmic arsenal - use !usename to reshape others"

        except Exception as e:
            return False, "Cosmic interference detected: {}".format(str(e))

        return True, "Legendary artifact successfully bonded to your cosmic essence"

    async def _handle_temp_admin_purchase(self, ctx, user_data) -> tuple[bool, str]:
        """Handle temporary admin role purchase with epic flair."""
        if ctx.guild is None:
            return False, "This cosmic ritual can only be performed within a guild nexus"

        try:
            # Get temp admin role
            temp_admin_role = ctx.guild.get_role(1393927331101544539)  # Replace with actual role ID
            if not temp_admin_role:
                return False, "The temporary admin role has vanished from this cosmic realm"

            # Grant role with epic ceremony
            await ctx.author.add_roles(temp_admin_role, reason="🌟 Cosmic admin power purchased • 1-hour reality authority granted")

            # Record expiration
            expires_at = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            guild_id = ctx.guild.id
            await self.bot.db.add_temp_admin(ctx.author.id, expires_at, guild_id)

            return True, "COSMIC ADMIN POWER GRANTED! You now wield reality-bending authority for 1 hour"

        except Exception as e:
            return False, "The cosmic hierarchy rejects your ascension: {}".format(e)

    async def _handle_hmw_role_purchase(self, ctx, user_data) -> tuple[bool, str]:
        """Handle HMW role purchase with epic flair."""
        if ctx.guild is None:
            return False, "This legendary transformation requires a guild nexus"

        try:
            hmw_role = ctx.guild.get_role(1393927051685400790)  # Replace with actual role ID
            if not hmw_role:
                return False, "The legendary HMW role has transcended this cosmic plane"

            await ctx.author.add_roles(hmw_role, reason="💎 HMW status purchased • Legendary transformation complete")
            return True, "LEGENDARY HMW STATUS ACHIEVED! Your cosmic rank has ascended to mythical heights permanently"

        except Exception as e:
            return False, "The cosmic forces resist your transformation: {}".format(e)


async def setup(bot):
    await bot.add_cog(ShopCog(bot))
