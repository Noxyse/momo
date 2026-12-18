import logging
import os
import random
import re
import time
from pathlib import Path

import discord
from discord.ext import commands

log = logging.getLogger("momo.auto_responses")

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ALLOWED_CHANNELS = [1295483149169459311, 1236356278184448030, 1236385552698183854]

GREETING_RE = re.compile(r"\b(?:coucou|salut|bonjour|hello)\b", re.IGNORECASE)
ALLOWED_TWITCH_CHANNEL = "shinya_nia"
NO_PUB = "Momo ne tolère aucune pub pour d'autres chaînes dans la forêt !"

GREETING_CHANCE = 0.5

# Moderators are whoever has this permission; administrators always pass.
# Swap for kick_members=True or moderate_members=True if that fits your server better.
MOD_PERMISSION = {"manage_messages": True}


def ids_from_env(name, default):
    raw = os.getenv(name)
    if not raw:
        return default
    return [int(x) for x in raw.split(",") if x.strip()]


def read_lines(filename):
    try:
        lines = (BASE_DIR / filename).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        log.warning("%s not found", filename)
        return []
    return [line.strip() for line in lines if line.strip()]


class UnifiedCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.cooldown_duration = 20
        self.user_cooldowns = {}
        self.allowed_channels = ids_from_env("ALLOWED_CHANNEL_IDS", DEFAULT_ALLOWED_CHANNELS)
        self.load_responses()

    def load_responses(self):
        self.greetings = read_lines("auto_responses.txt")

    def _ready(self, user_id):
        last = self.user_cooldowns.get(user_id)
        return last is None or time.monotonic() - last >= self.cooldown_duration

    @commands.command(name="send")
    @commands.guild_only()
    @commands.has_permissions(**MOD_PERMISSION)
    async def send_message_command(self, ctx, channel_id: int, *, message: str):
        """Admins and moderators. Make the bot post a message in a channel of this server."""
        channel = ctx.guild.get_channel(channel_id)
        if channel is None:
            await ctx.send("Channel not found in this server.")
            return

        # The author must be able to see and write in the target channel themselves.
        perms = channel.permissions_for(ctx.author)
        if not (perms.view_channel and perms.send_messages):
            await ctx.send("You can't post in that channel.")
            return

        try:
            await channel.send(
                message,
                allowed_mentions=discord.AllowedMentions(everyone=False, roles=False),
            )
        except discord.HTTPException as e:
            await ctx.send(f"Could not send: {e}")
            return
        await ctx.send(f"Message sent to channel {channel_id}")

    @commands.command(name="reload_responses")
    @commands.guild_only()
    @commands.has_permissions(**MOD_PERMISSION)
    async def reload_responses(self, ctx):
        """Admins and moderators. Re-read the greetings file."""
        self.load_responses()
        await ctx.send(f"Reloaded {len(self.greetings)} greetings.")

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            return
        if message.channel.id not in self.allowed_channels:
            return
        # Leave commands alone; the bot already processes them by itself.
        if message.content.startswith(self.bot.command_prefix):
            return

        content = message.content.lower()

        # Moderation first, and never subject to the response cooldown.
        if "twitch.tv" in content and ALLOWED_TWITCH_CHANNEL not in content:
            try:
                await message.delete()
                await message.channel.send(NO_PUB, delete_after=6)
            except discord.HTTPException:
                log.warning("Could not moderate twitch link in channel %s", message.channel.id)
            return

        user_id = message.author.id

        if GREETING_RE.search(content):
            if self.greetings and self._ready(user_id) and random.random() < GREETING_CHANCE:
                self.user_cooldowns[user_id] = time.monotonic()
                response = random.choice(self.greetings).replace("{mention}", message.author.mention)
                await message.channel.send(response)


async def setup(bot):
    await bot.add_cog(UnifiedCog(bot))