import logging
import os

import discord
from discord.ext import commands

log = logging.getLogger("momo.welcome")

import logging
import os

import discord
from discord.ext import commands

log = logging.getLogger("momo.welcome")

WELCOME_MESSAGE = (
    "🇫🇷 Bienvenue dans le Reflet Sakura, {mention} ! 🌸 Momo a senti ton arrivée dans la forêt. "
    "Prends un moment pour te présenter ici afin de débloquer l'accès au reste du serveur !\n\n"
    "🇬🇧 Welcome to the Sakura Reflection, {mention}! 🌸 Momo sensed your arrival in the forest. "
    "Take a moment to introduce yourself here in order to unlock the rest of the server!"
)


def int_env(name):
    raw = os.getenv(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        log.error("%s must be a number, got %r", name, raw)
        return None


class Welcome(commands.Cog):
    """Pings new members in a channel and asks them to introduce themselves."""

    def __init__(self, bot):
        self.bot = bot
        self.role_id = int_env("WELCOME_ROLE_ID")
        self.channel_id = int_env("WELCOME_CHANNEL_ID")
        if not (self.role_id and self.channel_id):
            log.warning("WELCOME_ROLE_ID or WELCOME_CHANNEL_ID not set, welcome pings are disabled")

    def _has_role(self, member: discord.Member) -> bool:
        return any(role.id == self.role_id for role in member.roles)

    async def _welcome(self, member: discord.Member):
        channel = member.guild.get_channel(self.channel_id)
        if channel is None:
            log.error("Welcome channel %s not found in guild %s", self.channel_id, member.guild.id)
            return
        try:
            await channel.send(
                WELCOME_MESSAGE.replace("{mention}", member.mention),
                allowed_mentions=discord.AllowedMentions(users=[member]),
            )
            log.info("Welcomed %s (%s)", member, member.id)
        except discord.HTTPException:
            log.exception("Could not send welcome message for %s", member)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        """Fires when the member receives the welcome role."""
        if not (self.role_id and self.channel_id) or after.bot:
            return
        if not self._has_role(before) and self._has_role(after):
            await self._welcome(after)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """Covers members who already have the role when they join."""
        if not (self.role_id and self.channel_id) or member.bot:
            return
        if self._has_role(member):
            await self._welcome(member)


async def setup(bot):
    await bot.add_cog(Welcome(bot))


def int_env(name):
    raw = os.getenv(name)
    if not raw:
        return None
    try:
        return int(raw)
    except ValueError:
        log.error("%s must be a number, got %r", name, raw)
        return None


class Welcome(commands.Cog):
    """Pings new members in a channel and asks them to introduce themselves."""

    def __init__(self, bot):
        self.bot = bot
        self.role_id = int_env("WELCOME_ROLE_ID")
        self.channel_id = int_env("WELCOME_CHANNEL_ID")
        if not (self.role_id and self.channel_id):
            log.warning("WELCOME_ROLE_ID or WELCOME_CHANNEL_ID not set, welcome pings are disabled")

    def _has_role(self, member: discord.Member) -> bool:
        return any(role.id == self.role_id for role in member.roles)

    async def _welcome(self, member: discord.Member):
        channel = member.guild.get_channel(self.channel_id)
        if channel is None:
            log.error("Welcome channel %s not found in guild %s", self.channel_id, member.guild.id)
            return
        try:
            await channel.send(
                WELCOME_MESSAGE.replace("{mention}", member.mention),
                allowed_mentions=discord.AllowedMentions(users=[member]),
            )
            log.info("Welcomed %s (%s)", member, member.id)
        except discord.HTTPException:
            log.exception("Could not send welcome message for %s", member)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        """Fires when the member receives the welcome role."""
        if not (self.role_id and self.channel_id) or after.bot:
            return
        if not self._has_role(before) and self._has_role(after):
            await self._welcome(after)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        """Covers members who already have the role when they join."""
        if not (self.role_id and self.channel_id) or member.bot:
            return
        if self._has_role(member):
            await self._welcome(member)


async def setup(bot):
    await bot.add_cog(Welcome(bot))