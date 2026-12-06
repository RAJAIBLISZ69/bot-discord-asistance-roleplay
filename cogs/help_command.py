import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime

ALLOWED_ROLES = {1312019524555640862}

# 🎛️ View tombol interaktif
class HelpButtonView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="📋 Example Embed", style=discord.ButtonStyle.green)
    async def example_embed(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed_example = discord.Embed(
            title="📢 Important Announcement!",
            description="Hey everyone 👋\nThis is an example embed made using `/embed`.\nYou can add images, mentions, and colors however you like!",
            color=discord.Color.red(),
            timestamp=datetime.now(),
        )
        embed_example.set_footer(text="DirtySixty Example Embed | Auto Preview")
        embed_example.set_thumbnail(url=self.bot.user.display_avatar.url)
        await interaction.response.send_message(embed=embed_example, ephemeral=True)

    @discord.ui.button(label="📦 Example Warehouse", style=discord.ButtonStyle.blurple)
    async def example_warehouse(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed_warehouse = discord.Embed(
            title="📦 Warehouse Report — DIRTYSIXTY",
            color=discord.Color.green(),
            timestamp=datetime.now(),
        )
        embed_warehouse.add_field(
            name="💸 MONEY",
            value="> GREEN MONEY : 29,500\n> RED MONEY : -",
            inline=False,
        )
        embed_warehouse.add_field(
            name="💊 DRUGS",
            value="> CANABIS : -\n> MARIJUANA : 91\n> SEED CANABIS : -",
            inline=False,
        )
        embed_warehouse.add_field(
            name="🍱 EAT AND DRINK",
            value="> MAKAN : -\n> MINUM : -\n> BANDAGE : -",
            inline=False,
        )
        await interaction.response.send_message(embed=embed_warehouse, ephemeral=True)

    @discord.ui.button(label="📜 Example Message Log", style=discord.ButtonStyle.gray)
    async def example_log(self, interaction: discord.Interaction, button: discord.ui.Button):
        embed_log = discord.Embed(
            description=(
                "✏️ **Message edited in** <#123456789012345678> • <t:1730000000:f>\n\n"
                "**Before**\n> Hello everyone!\n\n"
                "**After**\n> Hello everyone!! 😄\n\n"
                "[Message ID: 123456789012345678](https://discord.com/channels/123/456/789) • "
                "[User ID: 987654321098765432](https://discord.com/users/987654321098765432)"
            ),
            color=discord.Color.from_str("#3b82f6"),
            timestamp=datetime.now()
        )
        embed_log.set_author(
            name=str(interaction.user),
            icon_url=interaction.user.display_avatar.url
        )
        embed_log.set_footer(
            text="DirtySixty: Assistance Zone",
            icon_url=interaction.guild.icon.url if interaction.guild and interaction.guild.icon else None
        )
        await interaction.response.send_message(embed=embed_log, ephemeral=True)


# 🧠 Main Help Command
class HelpCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show full help menu for DirtySixty Assistance Zone 🔥")
    async def help_command(self, interaction: discord.Interaction):
        embed = discord.Embed(
            title="🔥 DirtySixty Assistance Zone - Help Menu",
            description="Here’s a complete guide on how to use all DirtySixty bot features:",
            color=discord.Color.from_str("#00FF88"),
            timestamp=datetime.now(),
        )

        embed.add_field(
            name="💬 `/embed` - Create Embed",
            value="Create custom embed messages with title, content, image, and mentions.\n"
                  "**Example:** `/embed title: Announcement description: Hello world! channel: #general`\n"
                  "➡️ Preview before sending.",
            inline=False,
        )

        embed.add_field(
            name="🧹 `/clear` - Clear Slash Commands",
            value="Removes all slash commands in this server (admin only).",
            inline=False,
        )

        embed.add_field(
            name="📦 `/warehouse` - Warehouse System",
            value="Manage and monitor warehouse data.\n\n"
                  "💰 **Deposit** → Add item quantities\n"
                  "📊 **View Data** → Show the latest warehouse report\n"
                  "🔔 Updates auto-send to warehouse channel.",
            inline=False,
        )

        embed.add_field(
            name="🧾 **Message Logger**",
            value="Automatically logs **edited** and **deleted** messages like Carl-bot.\n"
                  "Use `/setupmessage` to set up the log channel.\n"
                  "Includes message preview, timestamps, and clickable links.",
            inline=False,
        )

        embed.add_field(
            name="🛡️ Role Access",
            value="Some commands like `/clear`, `/embed`, `/warehouse` require special roles.",
            inline=False,
        )

        embed.add_field(
            name="💡 Extra Tips",
            value="🔹 Use `@username` or `@RoleName` in descriptions for auto-mentions.\n"
                  "🔹 All slash commands are accessible via the `/` menu in Discord.\n"
                  "🔹 Click buttons below to preview **Embed**, **Warehouse**, or **Log Example!**",
            inline=False,
        )

        embed.set_thumbnail(url=self.bot.user.display_avatar.url)
        embed.set_footer(
            text=f"DirtySixty: Assistance Zone | Requested by {interaction.user.name}",
            icon_url=interaction.user.display_avatar.url,
        )

        await interaction.response.send_message(
            embed=embed,
            view=HelpButtonView(self.bot),
            ephemeral=True
        )


async def setup(bot):
    await bot.add_cog(HelpCommand(bot))
