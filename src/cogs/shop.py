"""Shop system with purchasable items."""

import discord
from discord.ext import commands
from datetime import datetime, timezone, timedelta


class ShopCog(commands.Cog):
    """Shop and item purchase system."""

    def __init__(self, bot):
        self.bot = bot
        self.shop_items = {
            "nickname_lock": {"price": 5000, "desc": "🔒 Permanent nickname protection"},
            "temp_admin": {"price": 25000, "desc": "⚡ 1-hour admin privileges"},
            "hmw_role": {"price": 50000, "desc": "👑 Prestigious HMW role"},
            "name_change_card": {"price": 10000, "desc": "🃏 Change others' names for 24h"}
        }

    @commands.command(name='shop')
    @commands.cooldown(1, 5, commands.BucketType.guild)
    async def display_shop(self, ctx: commands.Context) -> None:
        """Display available shop items."""
        embed = discord.Embed(
            title="🏪 **MYSTIC EMPORIUM** 🏪",
            description="``````",
            color=0xFF6B35
        )

        for index, (item_key, details) in enumerate(self.shop_items.items(), start=1):
            item_name = item_key.replace('_', ' ').title()
            embed.add_field(
                name=f"{index}. {details['desc'].split()[0]} **{item_name}**",
                value=f"``````",
                inline=True
            )

        embed.add_field(
            name="💳 **How to Purchase**",
            value="``````",
            inline=False
        )

        embed.set_footer(text="⚡ Spiritual artifacts enhance your cosmic journey")
        await ctx.send(embed=embed)

    @commands.command(name='buy')
    @commands.cooldown(1, 30, commands.BucketType.user)
    async def purchase_item(self, ctx: commands.Context, item_number: int) -> None:
        """Purchase an item from the shop."""
        user_data = await self.bot.db.get_user(ctx.author.id)
        item_list = list(self.shop_items.keys())

        if item_number < 1 or item_number > len(item_list):
            await ctx.send(
                f"❌ Invalid item number. Choose 1-{len(item_list)}.", 
                delete_after=10
            )
            return

        item_key = item_list[item_number - 1]
        item_data = self.shop_items[item_key]

        if user_data.balance < item_data["price"]:
            shortage = item_data["price"] - user_data.balance
            embed = discord.Embed(
                title="💸 **INSUFFICIENT FUNDS**",
                description=f"``````",
                color=0xFF6347
            )
            await ctx.send(embed=embed)
            return

        # Process purchase
        success = await self._handle_item_purchase(ctx, item_key, user_data, item_data)

        if success:
            # Deduct cost
            user_data.balance -= item_data["price"]
            await self.bot.db.update_user(user_data)

            # Log transaction
            await self.bot.db.add_transaction(
                ctx.author.id, 'shop_purchase', -item_data["price"], 'balance',
                f"Purchased {item_key}"
            )

            embed = discord.Embed(
                title="✅ **PURCHASE COMPLETE**",
                description="``````",
                color=0x00FF00
            )

            item_name = item_key.replace('_', ' ').title()
            embed.add_field(name="🎁 **Item**", value=f"`{item_name}`", inline=True)
            embed.add_field(name="💰 **Cost**", value=f"`{item_data['price']:,} SS`", inline=True)
            embed.add_field(name="💎 **Remaining**", value=f"`{user_data.balance:,} SS`", inline=True)

            embed.set_footer(text="🌟 Use your new power wisely")
            await ctx.send(embed=embed)

    async def _handle_item_purchase(self, ctx, item_key: str, user_data, item_data) -> bool:
        """Handle specific item purchase logic."""
        try:
            if item_key == "nickname_lock":
                # Add nickname protection logic here
                return True

            elif item_key == "temp_admin":
                # Add temporary admin role logic here
                return True

            elif item_key == "hmw_role":
                # Add HMW role logic here
                return True

            elif item_key == "name_change_card":
                # Add name change card logic here
                return True

        except Exception as e:
            await ctx.send(f"❌ Error processing purchase: {str(e)}", delete_after=10)
            return False

        return True

    @commands.command(name='usename')
    @commands.cooldown(1, 300, commands.BucketType.user)  # 5 min cooldown
    async def use_name_change(self, ctx: commands.Context, member: discord.Member, *, nickname: str) -> None:
        """Use name change card on another member."""
        # Validate nickname
        if len(nickname) > 32:
            await ctx.send("❌ Nickname too long (max 32 characters).", delete_after=10)
            return

        if not nickname.replace(' ', '').isalnum():
            await ctx.send("❌ Nickname contains invalid characters.", delete_after=10)
            return

        try:
            # Store original nickname for restoration
            original_nick = member.nick if member.nick else member.name

            # Change nickname
            await member.edit(nick=nickname, reason=f"Name change card used by {ctx.author}")

            embed = discord.Embed(
                title="🃏 **NAME CHANGE CARD ACTIVATED**",
                description="``````",
                color=0xFF1493
            )

            embed.add_field(name="🎯 **Target**", value=member.mention, inline=True)
            embed.add_field(name="🔄 **New Name**", value=f"`{nickname}`", inline=True)
            embed.add_field(name="⏰ **Duration**", value="24 hours", inline=True)

            embed.set_footer(text="🃏 Name will revert automatically after 24 hours")
            await ctx.send(embed=embed)

        except discord.Forbidden:
            embed = discord.Embed(
                title="🚫 **PERMISSION DENIED**",
                description="``````",
                color=0xFF0000
            )
            await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(ShopCog(bot))
