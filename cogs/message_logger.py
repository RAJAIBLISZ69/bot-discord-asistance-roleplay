import discord
from discord.ext import commands
from discord import app_commands
from datetime import datetime
import os
import json
 
CONFIG_FILE = "config.json"


def save_config(data):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def load_config():
    if not os.path.exists(CONFIG_FILE):
        return {}
    with open(CONFIG_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


class MessageLogger(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.allowed_role_id = int(os.getenv("ALLOWED_ROLE_ID", "0"))
        self.config = load_config()

    # ============================================================
    # ⚙️ /setupmessage
    # ============================================================
    @app_commands.command(
        name="setupmessage",
        description="Set the channel for message edit/delete logs."
    )
    async def setup_message(self, interaction: discord.Interaction, channel: discord.TextChannel):
        member = interaction.user
        if not any(role.id == self.allowed_role_id for role in member.roles):
            return await interaction.response.send_message(
                "❌ You don’t have permission to use this command.",
                ephemeral=True
            )

        guild_id = str(interaction.guild.id)
        self.config[guild_id] = {"log_channel_id": channel.id}
        save_config(self.config)

        embed = discord.Embed(
            title="✅ Setup Completed",
            description=f"Message logs will be sent to {channel.mention}.",
            color=discord.Color.green(),
            timestamp=datetime.now()
        )
        footer_icon = (
            interaction.guild.icon.url if interaction.guild and interaction.guild.icon else None
        )
        embed.set_footer(text="DirtySixty: Assistance Zone", icon_url=footer_icon)

        await interaction.response.send_message(embed=embed, ephemeral=True)

    # ============================================================
    # ✏️ Message Edit Log
    # ============================================================
    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot or before.content == after.content:
            return

        guild_id = str(before.guild.id)
        log_channel_id = self.config.get(guild_id, {}).get("log_channel_id")
        if not log_channel_id:
            return

        log_channel = self.bot.get_channel(log_channel_id)
        if not log_channel:
            return

        def truncate(text):
            return text if len(text) <= 1024 else text[:1000] + "... *(truncated)*"

        msg_link = f"https://discord.com/channels/{before.guild.id}/{before.channel.id}/{before.id}"
        user_link = f"https://discord.com/users/{before.author.id}"
        local_time = datetime.now().strftime("%d %B %Y %H:%M:%S")

        embed = discord.Embed(
            description=(
                f"✏️ **Message edited in** {before.channel.mention}\n"
                f"🕒 **Time:** {local_time}\n\n"
                f"**Before**\n> {truncate(before.content) or '*[empty]*'}\n\n"
                f"**After**\n> {truncate(after.content) or '*[empty]*'}\n\n"
                f"[Message ID: {before.id}]({msg_link}) • [User ID: {before.author.id}]({user_link})"
            ),
            color=discord.Color.from_str("#3b82f6"),
            timestamp=datetime.now()
        )
        embed.set_author(
            name=f"{before.author}",
            icon_url=before.author.display_avatar.url
        )
        footer_icon = (
            before.guild.icon.url if before.guild and before.guild.icon else None
        )
        embed.set_footer(text="DirtySixty: Assistance Zone", icon_url=footer_icon)

        await log_channel.send(embed=embed)

    # ============================================================
    # 🗑️ Message Delete Log
    # ============================================================
    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot:
            return

        guild_id = str(message.guild.id)
        log_channel_id = self.config.get(guild_id, {}).get("log_channel_id")
        if not log_channel_id:
            return

        log_channel = self.bot.get_channel(log_channel_id)
        if not log_channel:
            return

        def truncate(text):
            return text if len(text) <= 1024 else text[:1000] + "... *(truncated)*"

        msg_link = f"https://discord.com/channels/{message.guild.id}/{message.channel.id}"
        user_link = f"https://discord.com/users/{message.author.id}"
        local_time = datetime.now().strftime("%d %B %Y %H:%M:%S")

        embed = discord.Embed(
            description=(
                f"🗑️ **Message deleted in** {message.channel.mention}\n"
                f"🕒 **Time:** {local_time}\n\n"
                f"**Content**\n> {truncate(message.content) or '*[empty]*'}\n"
            ),
            color=discord.Color.from_str("#ef4444"),
            timestamp=datetime.now()
        )
        embed.set_author(
            name=f"{message.author}",
            icon_url=message.author.display_avatar.url
        )

        image_preview = None
        if message.attachments:
            file_links = []
            for attachment in message.attachments:
                file_links.append(f"[📎 {attachment.filename}]({attachment.url})")
                if any(attachment.filename.lower().endswith(ext) for ext in (".png", ".jpg", ".jpeg", ".gif", ".webp")):
                    image_preview = attachment.url

            embed.add_field(
                name="Attachments",
                value="\n".join(file_links),
                inline=False
            )

        embed.add_field(
            name="Links",
            value=f"[Message ID: {message.id}]({msg_link}) • [User ID: {message.author.id}]({user_link})",
            inline=False
        )

        if image_preview:
            embed.set_image(url=image_preview)

        footer_icon = (
            message.guild.icon.url if message.guild and message.guild.icon else None
        )
        embed.set_footer(text="#D60sONTOP: Assistance Zone", icon_url=footer_icon)

        await log_channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(MessageLogger(bot))
