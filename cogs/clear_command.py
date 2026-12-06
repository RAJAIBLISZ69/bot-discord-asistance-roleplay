import os
import discord
from discord import app_commands
from discord.ext import commands

ALLOWED_USER_IDS = {
    int(value.strip())
    for value in os.getenv("CLEAR_ALLOWED_USER_IDS", "").split(",")
    if value.strip().isdigit()
}

class ClearCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="clear", description="Hapus semua slash command di guild ini (admin only)")
    async def clear(self, interaction: discord.Interaction):
        if interaction.user.id not in ALLOWED_USER_IDS:
            await interaction.response.send_message("❌ Kamu gak punya izin buat pake command ini.", ephemeral=True)
            return

        if not interaction.guild or not interaction.user.guild_permissions.administrator:
            await interaction.response.send_message("❌ Command ini hanya bisa digunakan oleh administrator server.", ephemeral=True)
            return

        guild = interaction.guild
        if not guild:
            await interaction.response.send_message("Command ini hanya bisa digunakan di server.", ephemeral=True)
            return

        self.bot.tree.clear_commands(guild=guild)
        await self.bot.tree.sync(guild=guild)
        await interaction.response.send_message("✅ Semua slash command berhasil dihapus dari guild ini.", ephemeral=True)

async def setup(bot):
    await bot.add_cog(ClearCommand(bot))
