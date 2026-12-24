import logging
import os
from pathlib import Path

import discord
from discord.ext import commands
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("Momo")

intents = discord.Intents.default()
intents.message_content = True  # Reading messages
intents.guilds = True  # Reading guilds
intents.members = True  # Reading members

bot = commands.Bot(command_prefix="!", intents=intents)


@bot.event
async def on_ready() -> None:
    log.info("Logged in as %s", bot.user)


async def load_cogs() -> None:
    for path in sorted((BASE_DIR / "cogs").glob("*.py")):
        try:
            await bot.load_extension(f"cogs.{path.stem}")
            log.info("Loaded %s", path.name)
        except Exception:
            log.exception("Failed to load %s", path.name)


@bot.event
async def setup_hook() -> None:
    await load_cogs()


@bot.event
async def on_command_error(ctx, error) -> None:
    """Single place where command errors are reported to the user and logged."""
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.CheckFailure):
        # Covers NotOwner, MissingPermissions and NoPrivateMessage
        await ctx.send("You are not allowed to use this command.", ephemeral=True)
        return
    if isinstance(error, (commands.MissingRequiredArgument, commands.BadArgument)):
        await ctx.send("Invalid or missing arguments.", ephemeral=True)
        return
    log.error("Unhandled error in command %s", ctx.command, exc_info=error)


@bot.command()
@commands.is_owner()
async def sync(ctx) -> None:
    try:
        synced = await bot.tree.sync()
        await ctx.send(f"Synced {len(synced)} commands.")
        log.info("Synced %d commands.", len(synced))
    except Exception as e:
        await ctx.send(f"Error syncing commands: {e}")
        log.exception("Error syncing commands")


def main() -> None:
    token = os.getenv("DISCORD_TOKEN")
    if not token:
        raise SystemExit("DISCORD_TOKEN is missing (set it in .env)")
    bot.run(token, log_handler=None)  # logging is configured above


if __name__ == "__main__":
    main()