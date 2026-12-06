# cogs/streetfight.py
import discord
import json
import os
import random
import asyncio
from discord.ext import commands
from discord import app_commands

DATA_FILE = "fight_data.json"
CHANNEL_LOCKS = set()  # channel ids locked by active fights

# -------------------------
# Data helpers
# -------------------------
def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def ensure_user(data, uid):
    if uid not in data:
        data[uid] = {"cash": 1000, "respect": 0, "wins": 0, "losses": 0}
    return data[uid]

def hp_bar(hp):
    full = max(0, min(10, int(hp / 10)))
    return "❤️" * full + "🖤" * (10 - full)

# -------------------------
# Round view (collect 2 choices)
# -------------------------
class RoundView(discord.ui.View):
    def __init__(self, p1_id: int, p2_id: int, timeout: int = 12):
        super().__init__(timeout=timeout)
        self.players = {p1_id, p2_id}
        self.choices: dict[int, str] = {}
        self._done = asyncio.Event()

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id not in self.players:
            await interaction.response.send_message("❌ This fight isn't for you.", ephemeral=True)
            return False
        return True

    def _register(self, user_id: int, choice: str) -> bool:
        # only first choice counts
        if user_id in self.choices:
            return False
        self.choices[user_id] = choice
        # if both chose, set done and disable buttons
        if len(self.choices) >= 2:
            for c in self.children:
                c.disabled = True
            self._done.set()
        return True

    @discord.ui.button(label="🥊 Punch", style=discord.ButtonStyle.danger, custom_id="rf_punch")
    async def punch(self, interaction: discord.Interaction, button: discord.ui.Button):
        # defer to avoid ephemeral message spam
        await interaction.response.defer()
        self._register(interaction.user.id, "Punch")

    @discord.ui.button(label="🛡️ Block", style=discord.ButtonStyle.secondary, custom_id="rf_block")
    async def block(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        self._register(interaction.user.id, "Block")

    @discord.ui.button(label="🕶️ Dodge", style=discord.ButtonStyle.primary, custom_id="rf_dodge")
    async def dodge(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        self._register(interaction.user.id, "Dodge")

# -------------------------
# Challenge view (targeted)
# -------------------------
class ChallengeView(discord.ui.View):
    def __init__(self, bot: commands.Bot, starter: discord.User, target: discord.User, channel_id: int, timeout: int = 30):
        super().__init__(timeout=timeout)
        self.bot = bot
        self.starter = starter
        self.target = target
        self.channel_id = channel_id
        self.message: discord.Message | None = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        allowed = {self.starter.id, self.target.id}
        if interaction.user.id not in allowed:
            await interaction.response.send_message("❌ You're not part of this challenge.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Accept Fight", style=discord.ButtonStyle.danger, custom_id="accept_fight")
    async def accept(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.target.id:
            await interaction.response.send_message("❌ Only the challenged user can accept.", ephemeral=True)
            return
        if self.channel_id in CHANNEL_LOCKS:
            await interaction.response.send_message("❌ There's already an active fight in this channel.", ephemeral=True)
            return
        # lock channel and start fight
        CHANNEL_LOCKS.add(self.channel_id)
        for c in self.children:
            c.disabled = True
        try:
            await interaction.response.edit_message(content=f"🥊 **{self.starter.mention}** vs **{self.target.mention}** — Fight starting...", view=self)
        except Exception:
            await interaction.response.send_message(f"🥊 **{self.starter.mention}** vs **{self.target.mention}** — Fight starting...", ephemeral=False)
        await asyncio.sleep(0.8)
        handler = FightHandler(self.bot, self.starter, self.target, self.channel_id, parent_message=self.message)
        try:
            await handler.run_fight()
        finally:
            CHANNEL_LOCKS.discard(self.channel_id)
            self.stop()

    @discord.ui.button(label="Cancel Challenge", style=discord.ButtonStyle.secondary, custom_id="cancel_challenge")
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.starter.id:
            await interaction.response.send_message("❌ Only challenger can cancel.", ephemeral=True)
            return
        for c in self.children:
            c.disabled = True
        try:
            await interaction.response.edit_message(content="❌ Challenge cancelled by challenger.", view=self)
        except Exception:
            pass
        self.stop()

# -------------------------
# Fight handler (3-round logic)
# -------------------------
class FightHandler:
    def __init__(self, bot: commands.Bot, p1: discord.User, p2: discord.User, channel_id: int, parent_message: discord.Message | None = None):
        self.bot = bot
        self.p1 = p1
        self.p2 = p2
        self.channel_id = channel_id
        self.parent_message = parent_message

    async def run_fight(self):
        hp = {self.p1.id: 100, self.p2.id: 100}
        data = load_data()
        ensure_user(data, str(self.p1.id))
        ensure_user(data, str(self.p2.id))

        channel = self.bot.get_channel(self.channel_id)
        if not channel and self.parent_message:
            channel = self.parent_message.channel
        if channel is None:
            return

        # prepare initial message if none
        if self.parent_message is None:
            emb = discord.Embed(title="🥊 Street Fight", description=f"{self.p1.mention} vs {self.p2.mention}", color=discord.Color.dark_red())
            self.parent_message = await channel.send(embed=emb)

        max_rounds = 3
        for rnd in range(1, max_rounds + 1):
            if hp[self.p1.id] <= 0 or hp[self.p2.id] <= 0:
                break

            emb = discord.Embed(
                title=f"🔥 Street Fight — Round {rnd}",
                description=(f"{self.p1.mention}: {hp_bar(hp[self.p1.id])} ({hp[self.p1.id]})\n"
                             f"{self.p2.mention}: {hp_bar(hp[self.p2.id])} ({hp[self.p2.id]})\n\n"
                             "Choose your move! (12s)"),
                color=discord.Color.dark_red()
            )
            emb.set_footer(text="Select: 🥊 Punch | 🛡️ Block | 🕶️ Dodge")
            round_view = RoundView(self.p1.id, self.p2.id, timeout=12)

            # attach view (edit message). Fallback: send new message with view if edit fails.
            try:
                await self.parent_message.edit(embed=emb, view=round_view)
            except Exception:
                try:
                    self.parent_message = await channel.send(embed=emb, view=round_view)
                except Exception:
                    return

            # wait for choices or timeout
            try:
                await asyncio.wait_for(round_view._done.wait(), timeout=12)
            except asyncio.TimeoutError:
                # no choices from both -> cancel
                if len(round_view.choices) == 0:
                    try:
                        await self.parent_message.edit(embed=discord.Embed(description="⏳ Both fighters didn't pick — fight cancelled.", color=discord.Color.dark_red()), view=None)
                    except Exception:
                        await channel.send("⏳ Both fighters didn't pick — fight cancelled.")
                    return
                # else continue with available choices

            move1 = round_view.choices.get(self.p1.id, "NoAction")
            move2 = round_view.choices.get(self.p2.id, "NoAction")

            dmg = self.calc_damage(move1, move2)
            hp[self.p1.id] = max(0, hp[self.p1.id] - dmg.get('p1', 0))
            hp[self.p2.id] = max(0, hp[self.p2.id] - dmg.get('p2', 0))

            def pretty(m): return m if m != "NoAction" else "Did nothing"
            round_text = (f"**Round {rnd} Result:**\n"
                          f"{self.p1.mention} used **{pretty(move1)}**\n"
                          f"{self.p2.mention} used **{pretty(move2)}**\n\n"
                          f"💥 {self.p1.mention} took **{dmg.get('p1',0)}** dmg\n"
                          f"💥 {self.p2.mention} took **{dmg.get('p2',0)}** dmg\n\n"
                          f"{self.p1.mention}: {hp_bar(hp[self.p1.id])} ({hp[self.p1.id]})\n"
                          f"{self.p2.mention}: {hp_bar(hp[self.p2.id])} ({hp[self.p2.id]})"
                          )
            try:
                await self.parent_message.edit(embed=discord.Embed(description=round_text, color=discord.Color.dark_red()), view=None)
            except Exception:
                await channel.send(round_text)
            await asyncio.sleep(1.5)

        # decide winner
        if hp[self.p1.id] > hp[self.p2.id]:
            winner, loser = self.p1, self.p2
        elif hp[self.p2.id] > hp[self.p1.id]:
            winner, loser = self.p2, self.p1
        else:
            winner = loser = None

        if winner:
            w = ensure_user(data, str(winner.id))
            l = ensure_user(data, str(loser.id))
            reward = 500
            w['cash'] += reward
            w['respect'] += 3
            w['wins'] += 1
            l['respect'] += 1
            l['losses'] += 1
            save_data(data)
            final_emb = discord.Embed(
                title="💀 Fight Result",
                description=(f"💥 **{winner.mention} wins the fight!**\n"
                             f"+{reward}💵, +3🔥 Respect\n\n"
                             f"😢 {loser.mention} earned +1🔥 Respect"),
                color=discord.Color.gold()
            )
        else:
            ensure_user(data, str(self.p1.id))['respect'] += 1
            ensure_user(data, str(self.p2.id))['respect'] += 1
            save_data(data)
            final_emb = discord.Embed(
                title="🤝 Fight Result — Draw",
                description="The match ended in a draw. Both fighters gain +1🔥 Respect.",
                color=discord.Color.greyple()
            )

        try:
            await self.parent_message.edit(embed=final_emb, view=None)
        except Exception:
            await channel.send(embed=final_emb)

    def calc_damage(self, move1: str, move2: str) -> dict:
        r = random.random
        dmg_p1 = dmg_p2 = 0
        crit1 = r() < 0.12
        crit2 = r() < 0.12

        if move1 == "Punch" and move2 == "Punch":
            dmg_p1 = random.randint(10, 22) + (10 if crit2 else 0)
            dmg_p2 = random.randint(10, 22) + (10 if crit1 else 0)
        elif move1 == "Punch" and move2 == "Block":
            dmg_p1 = random.randint(3, 8)
            dmg_p2 = random.randint(6, 14) + (8 if crit1 else 0)
        elif move1 == "Block" and move2 == "Punch":
            dmg_p1 = random.randint(6, 14) + (8 if crit2 else 0)
            dmg_p2 = random.randint(3, 8)
        elif move1 == "Punch" and move2 == "Dodge":
            if random.random() < 0.6:
                dmg_p1 = random.randint(4, 9)
                dmg_p2 = 0
            else:
                dmg_p1 = 0
                dmg_p2 = random.randint(18, 30) + (10 if crit1 else 0)
        elif move1 == "Dodge" and move2 == "Punch":
            if random.random() < 0.6:
                dmg_p1 = 0
                dmg_p2 = random.randint(4, 9)
            else:
                dmg_p1 = random.randint(18, 30) + (10 if crit2 else 0)
                dmg_p2 = 0
        elif move1 == "Block" and move2 == "Block":
            dmg_p1 = dmg_p2 = 0
        elif move1 == "Dodge" and move2 == "Dodge":
            dmg_p1 = dmg_p2 = 0
        elif move1 == "NoAction" and move2 == "Punch":
            dmg_p1 = random.randint(15, 28) + (10 if crit2 else 0)
            dmg_p2 = 0
        elif move2 == "NoAction" and move1 == "Punch":
            dmg_p1 = 0
            dmg_p2 = random.randint(15, 28) + (10 if crit1 else 0)
        else:
            dmg_p1 = random.randint(5, 12)
            dmg_p2 = random.randint(5, 12)

        return {"p1": dmg_p1, "p2": dmg_p2}

# -------------------------
# Utility: choose random online member (exclude bots & starter)
# -------------------------
async def choose_random_online(guild: discord.Guild, exclude_ids: set[int]) -> discord.Member | None:
    # preference: members with status online/idle/dnd (requires presence intent)
    # fallback: choose among members who are not bots and not excluded
    try:
        members = [m for m in guild.members if not m.bot and m.id not in exclude_ids]
    except Exception:
        return None

    online = []
    for m in members:
        try:
            if hasattr(m, "status") and m.status in (discord.Status.online, discord.Status.idle, discord.Status.dnd):
                online.append(m)
        except Exception:
            # if presence not available, m.status might be unavailable; skip here
            pass

    candidates = online if online else members
    # filter out None and ensure we have at least someone
    candidates = [m for m in candidates if m is not None and m.id not in exclude_ids and not m.bot]
    if not candidates:
        return None
    return random.choice(candidates)

# -------------------------
# Cog
# -------------------------
class StreetFightCog(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @app_commands.command(name="streetfight", description="Start a fast 1v1 street fight. Optional: mention a user to challenge them.")
    @app_commands.describe(target="(optional) mention a user to challenge directly")
    async def streetfight(self, interaction: discord.Interaction, target: discord.User = None):
        channel_id = interaction.channel_id
        if channel_id in CHANNEL_LOCKS:
            await interaction.response.send_message("❌ There's already an active fight in this channel. Wait it out.", ephemeral=True)
            return

        starter = interaction.user
        data = load_data()
        ensure_user(data, str(starter.id))

        # If target supplied -> challenge flow
        if target:
            if target.id == starter.id:
                await interaction.response.send_message("You can't challenge yourself.", ephemeral=True)
                return
            if isinstance(target, discord.Member) and target.bot:
                await interaction.response.send_message("You can't challenge a bot.", ephemeral=True)
                return

            emb = discord.Embed(
                title="🥊 STREET FIGHT — Challenge",
                description=(f"{starter.mention} just challenged {target.mention} to a 1v1!\n"
                             f"{target.mention}, press **Accept Fight** to respond.\n"
                             "If you don't accept within 30s the challenge will expire."),
                color=discord.Color.dark_red()
            )
            emb.add_field(name="Starter Cash", value=f"💵 {data[str(starter.id)]['cash']}", inline=True)
            view = ChallengeView(self.bot, starter, target, channel_id, timeout=30)
            await interaction.response.send_message(embed=emb, view=view)
            view.message = await interaction.original_response()
            return

        # No target: pick random online member to fight (exclude bots & starter)
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message("This command must be used in a server.", ephemeral=True)
            return

        exclude = {starter.id}
        chosen = await choose_random_online(guild, exclude)
        if chosen is None:
            await interaction.response.send_message("😅 Couldn't find any online members to fight right now. Try again later.", ephemeral=True)
            return

        # if chosen found, start immediately (lock channel)
        if channel_id in CHANNEL_LOCKS:
            await interaction.response.send_message("❌ There's already an active fight in this channel. Wait it out.", ephemeral=True)
            return

        CHANNEL_LOCKS.add(channel_id)
        # announce and start fight
        emb = discord.Embed(
            title="🥊 STREET FIGHT — Random Challenger",
            description=(f"{starter.mention} didn't pick a target. A random challenger shows up: {chosen.mention}!\n"
                         "Fight will start now (3 rounds)."),
            color=discord.Color.dark_red()
        )
        emb.add_field(name="Starter Cash", value=f"💵 {data[str(starter.id)]['cash']}", inline=True)
        try:
            await interaction.response.send_message(embed=emb)
            parent_msg = await interaction.original_response()
        except Exception:
            await interaction.response.send_message(f"{starter.mention} vs {chosen.mention} — Fight starting...", ephemeral=False)
            parent_msg = None

        # run fight
        try:
            handler = FightHandler(self.bot, starter, chosen, channel_id, parent_message=parent_msg)
            await asyncio.sleep(0.8)
            await handler.run_fight()
        finally:
            CHANNEL_LOCKS.discard(channel_id)

# setup
async def setup(bot: commands.Bot):
    await bot.add_cog(StreetFightCog(bot))
