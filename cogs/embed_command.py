import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
import re
import os

ALLOWED_ROLES = {
    int(value.strip())
    for value in os.getenv("EMBED_ALLOWED_ROLE_IDS", "").split(",")
    if value.strip().isdigit()
}
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))


# =========================
# Helper
# =========================
async def parse_mentions(text: str, guild: discord.Guild):
    for member in guild.members:
        pattern = fr"@{re.escape(member.name)}"
        text = re.sub(pattern, f"<@{member.id}>", text, flags=re.IGNORECASE)

    for role in guild.roles:
        pattern = fr"@{re.escape(role.name)}"
        text = re.sub(pattern, f"<@&{role.id}>", text, flags=re.IGNORECASE)

    return text


# =========================
# Confirm View
# =========================
class ConfirmView(discord.ui.View):
    def __init__(
        self,
        author: discord.User,
        embed: discord.Embed,
        channel: discord.TextChannel,
        mention: str = None,
        guild: discord.Guild = None
    ):
        super().__init__(timeout=60)

        self.author = author
        self.embed = embed
        self.channel = channel
        self.mention = mention
        self.guild = guild

    async def interaction_check(self, interaction: discord.Interaction):
        return interaction.user.id == self.author.id

    @discord.ui.button(
        label="✅ Kirim ke Channel",
        style=discord.ButtonStyle.green
    )
    async def confirm(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await self.channel.send(
            content=self.mention,
            embed=self.embed
        )

        log_channel = self.guild.get_channel(LOG_CHANNEL_ID)

        if log_channel:
            log_embed = discord.Embed(
                title="📤 Embed Dikirim",
                description=(
                    f"**User:** {interaction.user.mention}\n"
                    f"**Channel Tujuan:** {self.channel.mention}\n"
                    f"**Judul Embed:** {self.embed.title or 'Tidak ada'}"
                ),
                color=discord.Color.orange(),
                timestamp=datetime.now()
            )

            if self.guild.icon:
                log_embed.set_footer(
                    text="Embed Logger",
                    icon_url=self.guild.icon.url
                )
            else:
                log_embed.set_footer(text="Embed Logger")

            await log_channel.send(embed=log_embed)

        await interaction.response.edit_message(
            content=f"✅ Embed berhasil dikirim ke {self.channel.mention}",
            embed=None,
            view=None
        )

    @discord.ui.button(
        label="❌ Batal",
        style=discord.ButtonStyle.danger
    )
    async def cancel(
        self,
        interaction: discord.Interaction,
        button: discord.ui.Button
    ):
        await interaction.response.edit_message(
            content="❌ Embed dibatalkan.",
            embed=None,
            view=None
        )


# =========================
# Embed Command
# =========================
class EmbedCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(
        name="embed",
        description="Buat dan preview embed sebelum dikirim"
    )
    @app_commands.choices(
        embed_color=[
            app_commands.Choice(name="🔴 Red", value="#FF0000"),
            app_commands.Choice(name="🟢 Green", value="#00FF00"),
            app_commands.Choice(name="🔵 Blue", value="#0000FF"),
            app_commands.Choice(name="🟣 Purple", value="#8000FF"),
            app_commands.Choice(name="🟡 Yellow", value="#FFFF00"),
            app_commands.Choice(name="⚫ Black", value="#000000"),
            app_commands.Choice(name="⚪ White", value="#FFFFFF"),
            app_commands.Choice(name="🟠 Orange", value="#FFA500"),
            app_commands.Choice(name="🌸 Pink", value="#FF69B4"),
            app_commands.Choice(name="💎 Cyan", value="#00FFFF"),
            app_commands.Choice(name="🌿 Lime", value="#32CD32"),
            app_commands.Choice(name="🔥 Dark Red", value="#8B0000"),
            app_commands.Choice(name="🌑 Dark Gray", value="#2F3136"),
        ]
    )
    @app_commands.describe(
        title="Judul embed",
        description="Isi utama pesan",
        channel="Channel tujuan",
        embed_color="Warna embed",
        image_url="URL gambar besar",
        thumbnail_url="URL thumbnail",
        mention="Tag user atau role",
        author_name="Nama author",
        author_icon_url="URL icon author",
        footer_icon_url="URL icon footer"
    )
    async def embed(
        self,
        interaction: discord.Interaction,
        description: str,
        channel: discord.TextChannel,
        title: str = None,
        embed_color: app_commands.Choice[str] = None,
        image_url: str = None,
        thumbnail_url: str = None,
        mention: str = None,
        author_name: str = None,
        author_icon_url: str = None,
        footer_icon_url: str = None
    ):

        user_roles = {
            role.id
            for role in interaction.user.roles
        }

        if not user_roles.intersection(ALLOWED_ROLES):
            await interaction.response.send_message(
                "❌ Kamu tidak punya izin untuk menggunakan command ini.",
                ephemeral=True
            )
            return

        await interaction.response.defer(ephemeral=True)

        parsed_description = await parse_mentions(
            description,
            interaction.guild
        )

        if len(parsed_description) > 4096:
            parsed_description = parsed_description[:4093] + "..."

        color = (
            discord.Color.from_str(embed_color.value)
            if embed_color
            else discord.Color.red()
        )

        embed = discord.Embed(
            description=parsed_description.strip(),
            color=color,
            timestamp=datetime.now()
        )

        if title:
            embed.title = title.strip()
        
        footer_icon = (
            footer_icon_url.strip()
            if footer_icon_url
            else (
                interaction.guild.icon.url
                if interaction.guild and interaction.guild.icon
                else None
            )
        )

        embed.set_footer(
        text=f"{self.bot.user.name} • Assistance Zone • {datetime.now().year}",
            icon_url=footer_icon or self.bot.user.display_avatar.url
        )

        if image_url:
            embed.set_image(url=image_url.strip())

        if thumbnail_url:
            embed.set_thumbnail(url=thumbnail_url.strip())

        if author_name:
            embed.set_author(
                name=author_name.strip(),
                icon_url=(
                    author_icon_url.strip()
                    if author_icon_url
                    else None
                )
            )

        content = mention.strip() if mention else None

        view = ConfirmView(
            author=interaction.user,
            embed=embed,
            channel=channel,
            mention=content,
            guild=interaction.guild
        )

        await interaction.followup.send(
            content=f"👀 **Preview embed sebelum dikirim ke {channel.mention}:**",
            embed=embed,
            view=view,
            ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(EmbedCommand(bot))
