import json
import logging
from pathlib import Path
from typing import Optional

import discord
from discord.ext import commands

log = logging.getLogger("momo.honeypot")

CONFIG_FILE = Path(__file__).resolve().parent.parent / "data" / "honeypot_config.json"
EMPTY_CONFIG = {"honeypot_role_id": None}


class HoneypotAutoBan(commands.Cog):
    """Automatically bans users who get the honeypot role"""

    def __init__(self, bot) -> None:
        self.bot = bot
        self.config = self.load_config()

    def load_config(self) -> dict[str, Optional[int]]:
        if not CONFIG_FILE.exists():
            return dict(EMPTY_CONFIG)
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.exception("Could not parse %s", CONFIG_FILE)
            return dict(EMPTY_CONFIG)

    def save_config(self) -> None:
        try:
            CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            CONFIG_FILE.write_text(json.dumps(self.config, indent=2), encoding="utf-8")
        except OSError:
            log.exception("Error saving %s", CONFIG_FILE)

    @commands.Cog.listener()
    async def on_member_update(self, before, after) -> None:
        """Ban a member as soon as they receive the honeypot role."""
        honeypot_role_id = self.config.get("honeypot_role_id")
        if not honeypot_role_id:
            return

        added_roles = set(after.roles) - set(before.roles)
        if not any(role.id == honeypot_role_id for role in added_roles):
            return

        log.warning("🚨 HONEYPOT TRIGGERED by %s (%s)", after, after.id)
        try:
            await after.ban(
                reason="Received honeypot role from onboarding - likely bot/raider",
                delete_message_seconds=0,
            )
            log.warning("🔨 Banned user: %s (%s)", after, after.id)
        except discord.Forbidden:
            log.error("❌ Failed to ban %s: insufficient permissions", after)
        except discord.HTTPException:
            log.exception("❌ Error banning user %s", after)

    @commands.hybrid_command(name="set-honeypot-role", description="Set the honeypot role for auto-banning")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    @discord.app_commands.describe(role="The role that triggers an automatic ban")
    async def set_honeypot_role(self, ctx, role: discord.Role) -> None:
        self.config["honeypot_role_id"] = role.id
        self.save_config()

        embed = discord.Embed(
            title="✅ Honeypot Role Configured",
            description=f"Users who receive the {role.mention} role will be automatically banned.",
            color=discord.Color.green(),
        )
        embed.add_field(
            name="⚠️ Warning",
            value="Make sure this role is ONLY assigned through your onboarding honeypot button!",
            inline=False,
        )
        await ctx.send(embed=embed, ephemeral=True)
        log.info("Honeypot role set to '%s' by %s", role.name, ctx.author)

    @commands.hybrid_command(name="remove-honeypot-role", description="Remove the honeypot role configuration")
    @commands.guild_only()
    @commands.has_permissions(administrator=True)
    async def remove_honeypot_role(self, ctx) -> None:
        self.config["honeypot_role_id"] = None
        self.save_config()

        embed = discord.Embed(
            title="✅ Honeypot Disabled",
            description="The honeypot auto-ban system has been disabled.",
            color=discord.Color.green(),
        )
        await ctx.send(embed=embed, ephemeral=True)
        log.info("Honeypot role removed by %s", ctx.author)

    @commands.hybrid_command(name="check-honeypot", description="Check current honeypot configuration")
    @commands.guild_only()
    async def check_honeypot(self, ctx) -> None:
        honeypot_role_id = self.config.get("honeypot_role_id")

        if not honeypot_role_id:
            embed = discord.Embed(
                title="Honeypot Not Configured",
                description="No honeypot role is currently set.",
                color=discord.Color.yellow(),
            )
            await ctx.send(embed=embed, ephemeral=True)
            return

        role = ctx.guild.get_role(honeypot_role_id)
        if not role:
            embed = discord.Embed(
                title="⚠️ Role Not Found",
                description=f"Honeypot role ID `{honeypot_role_id}` no longer exists.",
                color=discord.Color.red(),
            )
            await ctx.send(embed=embed, ephemeral=True)
            return

        embed = discord.Embed(
            title="🛡️ Honeypot Configuration",
            description=f"Auto-ban is enabled for: {role.mention}",
            color=discord.Color.blue(),
        )
        embed.add_field(name="Role Name", value=role.name, inline=True)
        embed.add_field(name="Role ID", value=f"`{role.id}`", inline=True)
        await ctx.send(embed=embed, ephemeral=True)


async def setup(bot) -> None:
    await bot.add_cog(HoneypotAutoBan(bot))