import logging
import os
import random
import re
import time
from pathlib import Path
from typing import Optional

import discord
from discord.ext import commands

log = logging.getLogger("momo.auto_responses")

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_ALLOWED_CHANNELS = [1295483149169459311, 1236356278184448030, 1236385552698183854]

ALLOWED_TWITCH_CHANNEL = "shinya_nia"
NO_PUB = "Momo ne tolère aucune pub pour d'autres chaînes dans la forêt !"

# Triggers. "feur" is matched as a whole word so "chauffeur" does not trigger it.
FEUR_RE = re.compile(r"\bfeur\b", re.IGNORECASE)
CARET_RE = re.compile(r"\^\^")
GREETING_RE = re.compile(r"\b(?:coucou|salut|bonjour|hello)\b", re.IGNORECASE)

FEUR_CHANCE = 0.05
CARET_CHANCE = 0.05
GREETING_CHANCE = 0.5

FEUR_RESPONSES = [
    "Feur... Même l'Arbre Mère a soupiré en entendant ça. 🌸",
    "Momo a senti une âme fragilisée par ce jeu de mots, {mention}...",
    "Et voilà, un pétale est tombé de l'arbre à cause de ça.",
    "Tu es le pétale tombé un peu trop loin de l'arbre, {mention}... mais on t'aime quand même !",
]
CARET_RESPONSES = [
    "Ce petit sourire cache quelque chose, {mention}... Momo te voit. 👀",
    "*Momo penche la tête, intrigué par ce ^^*",
    "Tu es le pétale tombé un peu trop loin de l'arbre, {mention}... mais on t'aime quand même !",
]

# Moderators are whoever has this permission; administrators always pass.
# Swap for kick_members=True or moderate_members=True if that fits your server better.
MOD_PERMISSION = {"manage_messages": True}


def ids_from_env(name, default) -> list[int]:
    raw = os.getenv(name)
    if not raw:
        return default
    return [int(x) for x in raw.split(",") if x.strip()]


def read_lines(filename) -> list[str]:
    try:
        lines = (BASE_DIR / filename).read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        log.warning("%s not found", filename)
        return []
    return [line.strip() for line in lines if line.strip()]


class UnifiedCog(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.cooldown_duration = 20
        self.user_cooldowns = {}
        self.allowed_channels = ids_from_env("ALLOWED_CHANNEL_IDS", DEFAULT_ALLOWED_CHANNELS)
        self.load_responses()

    def load_responses(self) -> None:
        self.greetings = read_lines("auto_responses.txt")

    def _ready(self, user_id) -> bool:
        last = self.user_cooldowns.get(user_id)
        return last is None or time.monotonic() - last >= self.cooldown_duration

    def _pick_response(self, content: str) -> Optional[str]:
        """Return a response for the first trigger that matches and wins its dice roll."""
        triggers = (
            (FEUR_RE, FEUR_RESPONSES, FEUR_CHANCE),
            (CARET_RE, CARET_RESPONSES, CARET_CHANCE),
            (GREETING_RE, self.greetings, GREETING_CHANCE),
        )
        for pattern, responses, chance in triggers:
            if responses and pattern.search(content) and random.random() < chance:
                return random.choice(responses)
        return None

    @commands.command(name="send")
    @commands.guild_only()
    @commands.has_permissions(**MOD_PERMISSION)
    async def send_message_command(self, ctx, channel_id: int, *, message: str) -> None:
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
    async def reload_responses(self, ctx) -> None:
        """Admins and moderators. Re-read the greetings file."""
        self.load_responses()
        await ctx.send(f"Reloaded {len(self.greetings)} greetings.")

    @commands.Cog.listener()
    async def on_message(self, message) -> None:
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
        if not self._ready(user_id):
            return

        response = self._pick_response(content)
        if response is None:
            return

        self.user_cooldowns[user_id] = time.monotonic()
        await message.channel.send(response.replace("{mention}", message.author.mention))


async def setup(bot) -> None:
    await bot.add_cog(UnifiedCog(bot))