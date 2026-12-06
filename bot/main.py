import asyncio
import logging
import os
import traceback
import discord
from discord.ext import commands
from dotenv import load_dotenv

load_dotenv()

from cogs.approach_ticket import (
    PanelView,
    TicketControlView,
    STAFF_ROLE_ID,
    STAFF_ROLE_ID_2,
    STAFF_ROLE_ID_3,
    ensure_ticket_category,
)
from cogs.warehouse_command import WarehouseMainView

TOKEN = os.getenv("DISCORD_TOKEN")
LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))

intents = discord.Intents.default()
intents.guilds = True
intents.messages = True
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)
tree = bot.tree

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ds_bot")

_persistent_views_registered = False


def register_persistent_views(bot: commands.Bot):
    global _persistent_views_registered
    if _persistent_views_registered:
        return

    # Persistent views must be re-added on startup so old message buttons keep working.
    # The guard prevents duplicate registration during reconnects in the same process.
    # Ticket panel/control views need the three Ticket staff-role IDs configured for the ticket system.
    bot.add_view(PanelView(bot, STAFF_ROLE_ID, STAFF_ROLE_ID_2, STAFF_ROLE_ID_3))
    bot.add_view(TicketControlView(bot, STAFF_ROLE_ID, STAFF_ROLE_ID_2, STAFF_ROLE_ID_3))
    bot.add_view(WarehouseMainView())
    _persistent_views_registered = True

    print(f"Persistent views: {len(bot.persistent_views)}")
    for view in bot.persistent_views:
        print(type(view).__name__)


@bot.event
async def on_ready():
    print(f"Bot is ready as {bot.user}")

    try:
        register_persistent_views(bot)
        print("Persistent views registered manually.")
    except Exception as e:
        print(f"Failed to register persistent views: {e}")

    try:
        for guild in bot.guilds:
            category = await ensure_ticket_category(guild)
            if category is not None:
                print(
                    f"[TICKET_CATEGORY] Startup ensured category for {guild.name}: {category.name} ({category.id})"
                )
            else:
                print(
                    f"[TICKET_CATEGORY] Startup could not resolve ticket category for guild {guild.name}."
                )
    except Exception as e:
        print(f"Failed to ensure ticket category on startup: {e}")

    try:
        synced = await bot.tree.sync()
        print(f"Synced {len(synced)} commands: {[cmd.name for cmd in synced]}")
    except Exception as e:
        print(f"Error syncing commands: {e}")


@bot.event
async def on_error(event_method, *args, **kwargs):
    print(f"Unhandled error in event {event_method}:")
    traceback.print_exc()


@bot.event
async def on_application_command_error(interaction: discord.Interaction, error: Exception):
    pass

@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: discord.app_commands.AppCommandError):
    try:
        print(f"App command error for {interaction.command.name if interaction.command else 'Unknown'}:")
        traceback.print_exc()

        err_msg = f"Terjadi error: `{str(error)}`. Cek terminal untuk detailnya."
        if interaction.response.is_done():
            await interaction.followup.send(err_msg, ephemeral=True)
        else:
            await interaction.response.send_message(err_msg, ephemeral=True)
    except Exception:
        traceback.print_exc()


async def load_cogs():
    for filename in os.listdir("./cogs"):
        if filename.endswith(".py"):
            try:
                await bot.load_extension(f"cogs.{filename[:-3]}")
                print(f"Loaded cog: {filename}")
            except Exception as e:
                print(f"Failed to load {filename}: {e}")


async def main():
    async with bot:
        await load_cogs()
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
