import calendar
import json
import logging
import os
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import discord
from discord.ext import commands, tasks

log = logging.getLogger("momo.birthday")

TZ = ZoneInfo("Europe/Brussels")
DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "birthdays.json"
DEFAULT_CHANNEL_ID = 1236356278184448030
SEND_TIME = time(hour=7, minute=0, tzinfo=TZ)


def normalize_date(text: str) -> str:
    """Return 'DD/MM' (zero padded) or raise ValueError."""
    day, month = text.strip().split("/")
    day, month = int(day), int(month)
    datetime(2000, month, day)
    return f"{day:02d}/{month:02d}"


class BirthdayBot(commands.Cog):
    def __init__(self, bot) -> None:
        self.bot = bot
        self.channel_id = int(os.getenv("BIRTHDAY_CHANNEL_ID", DEFAULT_CHANNEL_ID))
        self.user_birthdays = self.load_birthdays()
        self.daily_birthdays.start()

    async def cog_unload(self) -> None:
        self.daily_birthdays.cancel()

    # ---------- storage ----------

    def load_birthdays(self) -> dict[str, str]:
        try:
            raw = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except FileNotFoundError:
            log.warning("%s not found, starting with no birthdays", DATA_FILE)
            return {}
        except json.JSONDecodeError:
            log.exception("%s is not valid JSON, starting with no birthdays", DATA_FILE)
            return {}

        birthdays = {}
        for user_id, date in raw.items():
            try:
                birthdays[str(user_id)] = normalize_date(date)
            except ValueError:
                log.warning("Ignoring invalid birthday %r for user %s", date, user_id)
        log.info("Loaded %d birthdays", len(birthdays))
        return birthdays

    def save_birthdays(self) -> None:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = DATA_FILE.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self.user_birthdays, indent=2), encoding="utf-8")
        tmp.replace(DATA_FILE)

    # ---------- helpers ----------

    @staticmethod
    def todays_keys(now: datetime) -> set[str]:
        """Dates to greet today. Feb 29 people are greeted on Feb 28 in non-leap years."""
        keys = {now.strftime("%d/%m")}
        if now.day == 28 and now.month == 2 and not calendar.isleap(now.year):
            keys.add("29/02")
        return keys

    async def send_birthdays(self, keys: set, channel=None, prefix: str = "") -> int:
        if channel is None:
            channel = self.bot.get_channel(self.channel_id)
            if channel is None:
                try:
                    channel = await self.bot.fetch_channel(self.channel_id)
                except discord.HTTPException:
                    log.error("Birthday channel %s not found or not accessible", self.channel_id)
                    return 0

        sent = 0
        for user_id, birthday in self.user_birthdays.items():
            if birthday not in keys:
                continue
            try:
                await channel.send(
                    f"{prefix}Joyeux anniversaire, <@{user_id}> ! Momo a senti la joie de ton âme "
                    "jusqu'au Reflet Sakura. Il espère que ta journée sera remplie de pétales de "
                    "bonheur, et il invite tout le monde dans la forêt à te souhaiter un "
                    "anniversaire aussi merveilleux que l'Arbre Mère en pleine floraison ! 🌸🎉"
                )
                sent += 1
            except discord.HTTPException:
                log.exception("Could not send birthday message for user %s", user_id)
        return sent

    # ---------- daily task ----------

    @tasks.loop(time=SEND_TIME)
    async def daily_birthdays(self) -> None:
        # Never let an exception escape, or the loop would stop for good.
        try:
            keys = self.todays_keys(datetime.now(TZ))
            sent = await self.send_birthdays(keys)
            log.info("Birthday check for %s done, %d message(s) sent", sorted(keys), sent)
        except Exception:
            log.exception("Birthday check failed")

    @daily_birthdays.before_loop
    async def before_daily_birthdays(self) -> None:
        await self.bot.wait_until_ready()

    # ---------- commands ----------

    @commands.command(name="anniv")
    async def set_birthday(self, ctx, date: str) -> None:
        """Store the author's birthday (format JJ/MM)."""
        try:
            normalized = normalize_date(date)
        except ValueError:
            await ctx.send("Le format de la date est incorrect. Utilise JJ/MM !", delete_after=10)
            return

        self.user_birthdays[str(ctx.author.id)] = normalized
        self.save_birthdays()

        await ctx.send(
            f"Merci ! J'ai bien enregistré ton anniversaire pour le {normalized}. 🎉",
            delete_after=5,
        )
        try:
            await ctx.message.delete()
        except discord.HTTPException:
            pass

    @commands.command(name="test_birthday_check")
    @commands.is_owner()
    async def test_birthday_check(self, ctx, date: str = None) -> None:
        """Owner only. Simulate a check in this channel, optionally for a given JJ/MM."""
        try:
            keys = {normalize_date(date)} if date else self.todays_keys(datetime.now(TZ))
        except ValueError:
            await ctx.send("Format invalide, utilise JJ/MM.")
            return
        sent = await self.send_birthdays(keys, channel=ctx.channel, prefix="Test: ")
        await ctx.send(f"Test terminé, {sent} message(s) envoyé(s).")


async def setup(bot) -> None:
    await bot.add_cog(BirthdayBot(bot))