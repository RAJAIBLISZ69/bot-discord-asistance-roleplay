import discord
from discord.ext import commands

class Presence(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_ready(self):
        await self.bot.change_presence(
            activity=discord.Activity(
                type=discord.ActivityType.watching,
            name="Dirty Sixtys Discord Server! | /support"
        )
    )

    @commands.hybrid_command(
        name="support",
        description="Show support server information."
    )
    async def support(self, ctx):
        embed = discord.Embed(
            title="SUPPORT THE FAMILY. 🩸",
            description=(
                "Your support helps us grow and keep Dirty Sixtys moving forward.\n"
                "Every bit counts."
            ),
            color=discord.Color.red()
        )

        # Ambil avatar bot sebagai logo
        embed.set_thumbnail(url=self.bot.user.display_avatar.url)

        # Footer
        embed.set_footer(
            text=f"Requested by {ctx.author}",
            icon_url=ctx.author.display_avatar.url
        )

        # Tombol external link support
        view = discord.ui.View()
        view.add_item(
            discord.ui.Button(
                label="Discord",
                emoji="🚀",
                style=discord.ButtonStyle.link,
                url="https://discord.gg/mRwwJAFc8U"
            )
        )
        view.add_item(
            discord.ui.Button(
                label="TikTok",
                emoji="🎵",
                style=discord.ButtonStyle.link,
                url="https://tiktok.com/@your-tiktok"
            )
        )
        view.add_item(
            discord.ui.Button(
                label="YouTube",
                emoji="▶️",
                style=discord.ButtonStyle.link,
                url="https://youtube.com/@your-youtube"
            )
        )

        await ctx.send(
            embed=embed,
            view=view
        )

async def setup(bot):
    await bot.add_cog(Presence(bot))
