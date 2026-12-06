import discord
from discord import app_commands
from discord.ext import commands
import asyncio
import os
import json
from typing import List, Optional, Set
from datetime import datetime, timezone
import traceback
import re

LOG_CHANNEL_ID = int(os.getenv("LOG_CHANNEL_ID", "0"))
STAFF_ROLE_ID = int(os.getenv("STAFF_ROLE_ID", "0"))
STAFF_ROLE_ID_2 = int(os.getenv("STAFF_ROLE_ID_2", "0"))
STAFF_ROLE_ID_3 = int(os.getenv("STAFF_ROLE_ID_3", "0"))
APPROACH_CATEGORY_ID = int(os.getenv("APPROACH_CATEGORY_ID", "0"))
CATEGORY_ID_2 = int(os.getenv("CATEGORY_ID_2", "0"))
PASSED_USERS_FILE = "passed_users.json"
USERS_IN_PROGRESS: Set[int] = set()  # Track users currently being processed

# ==============================
# 📋 Utility: Track passed users
# ==============================
def load_passed_users():
    """Load users yang sudah pass test"""
    if os.path.exists(PASSED_USERS_FILE):
        try:
            with open(PASSED_USERS_FILE, 'r') as f:
                return json.load(f)
        except:
            return []
    return []

def save_passed_users(users):
    """Save users yang sudah pass test"""
    with open(PASSED_USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def add_passed_user(user_id: int):
    """Add user ke list passed users"""
    users = load_passed_users()
    if user_id not in users:
        users.append(user_id)
        save_passed_users(users)

def is_user_passed(user_id: int) -> bool:
    """Check if user sudah pass test"""
    return user_id in load_passed_users()


def active_ticket_channel_exists(guild: Optional[discord.Guild], user_id: int) -> bool:
    """Return True when a guild still has the user's active approach ticket channel."""
    if guild is None:
        return False

    for channel in guild.text_channels:
        if not channel.name.startswith("approach-"):
            continue
        match = re.search(r'-(\d{17,20})(?:-\d+)?$', channel.name)
        if match and int(match.group(1)) == user_id:
            return True
    return False


def remove_passed_user(user_id: int):
    """Remove user dari list passed users agar bisa buat ticket lagi"""
    users = load_passed_users()
    if user_id in users:
        users.remove(user_id)
        save_passed_users(users)


async def ensure_ticket_category(guild: Optional[discord.Guild]) -> Optional[discord.CategoryChannel]:
    """Resolve the persistent approach ticket category from configured IDs.

    The category is read-only from runtime config and is never created automatically.
    If the configured category IDs point to a missing guild object we log that fact
    and let the running bot continue without mis-creating a duplicate category.
    """
    if guild is None:
        return None

    resolved_category: Optional[discord.CategoryChannel] = None

    configured_candidates = []
    if APPROACH_CATEGORY_ID:
        configured_candidates.append(APPROACH_CATEGORY_ID)
    if CATEGORY_ID_2:
        configured_candidates.append(CATEGORY_ID_2)

    for category_id in configured_candidates:
        channel = guild.get_channel(category_id)
        if channel is None:
            print(
                f"[TICKET_CATEGORY] Configured category ID {category_id} for guild {guild.name} was not found; no replacement category is created."
            )
            continue
        if not isinstance(channel, discord.CategoryChannel):
            print(
                f"[TICKET_CATEGORY] Configured category ID {category_id} for guild {guild.name} resolves to a non-category channel; no category will be created."
            )
            continue

        resolved_category = channel
        break

    if resolved_category is None:
        print(
            f"[TICKET_CATEGORY] No persistent ticket category resolved for guild {guild.name}. "
            f"Configured APPROACH_CATEGORY_ID={APPROACH_CATEGORY_ID}, CATEGORY_ID_2={CATEGORY_ID_2}. "
            f"No duplicate category was created."
        )
        return None

    staff_role_3 = guild.get_role(STAFF_ROLE_ID_3) if STAFF_ROLE_ID_3 else None
    if staff_role_3 is not None:
        try:
            await resolved_category.set_permissions(staff_role_3, view_channel=True)
            print(
                f"[TICKET_CATEGORY] Ensured STAFF_ROLE_ID_3 can view persistent category {resolved_category.name} ({resolved_category.id})."
            )

            # Repair legacy ticket channels already inside this category.
            # This is a direct per-channel overwrite only for STAFF_ROLE_ID_3.
            # It does NOT call sync_permissions(), so the existing ticket owner
            # and role-specific overwrites on the channel remain intact.
            for existing_channel in resolved_category.text_channels:
                if not isinstance(existing_channel, discord.TextChannel):
                    continue
                await existing_channel.set_permissions(
                    staff_role_3,
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True,
                )
                print(
                    f"[TICKET_CATEGORY] Updated legacy text channel permission for STAFF_ROLE_ID_3: {existing_channel.name} ({existing_channel.id})"
                )
        except Exception as category_perm_error:
            print(
                f"[TICKET_CATEGORY] Failed to grant category visibility to STAFF_ROLE_ID_3 for {resolved_category.name}: {category_perm_error}"
            )

    return resolved_category

# ==============================
# 🧩 MAIN COG
# ==============================
class TicketSystem(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel):
        if not isinstance(channel, discord.TextChannel):
            return
        if not channel.name.startswith("approach-"):
            return
        
        # Extract user ID from channel name (e.g. approach-username-123456789012345678 or approach-username-123456789012345678-1)
        match = re.search(r'-(\d{17,20})(?:-\d+)?$', channel.name)
        if match:
            user_id = int(match.group(1))
            remove_passed_user(user_id)
            print(f"[CLEANUP] Removed user {user_id} from passed_users.json because channel {channel.name} was deleted.")

    @app_commands.command(
        name="ticket_panel",
        description="Buat panel perekrutan Approach Ticket (khusus staff)"
    )
    @app_commands.describe(channel="Channel tempat panel dikirim")
    async def ticket_panel(self, interaction: discord.Interaction, channel: discord.TextChannel):
        if STAFF_ROLE_ID == 0 and STAFF_ROLE_ID_2 == 0 and STAFF_ROLE_ID_3 == 0:
            await interaction.response.send_message("❌ STAFF_ROLE_ID / STAFF_ROLE_ID_2 / STAFF_ROLE_ID_3 belum diset di env.", ephemeral=True)
            return

        # STAFF_ROLE_ID_3 is operational ticket assistance, not an admin/panel-authoring role.
        # Only the two admin staff roles are authorized to publish the recruiting panel.
        user_has_staff_role = any(r.id == STAFF_ROLE_ID for r in interaction.user.roles)
        if STAFF_ROLE_ID_2:
            user_has_staff_role = user_has_staff_role or any(r.id == STAFF_ROLE_ID_2 for r in interaction.user.roles)

        if not user_has_staff_role:
            await interaction.response.send_message("🚫 Lo gak punya izin buat bikin panel ini!", ephemeral=True)
            return

        embed = discord.Embed(
            title="🎫 𝕯𝖎𝖗𝖙𝐲𝕾𝖎𝖝𝖙𝐲‘𝐬 Crew — Approach Recruitment",
            description=(
                "Mau jadi bagian dari 𝕯𝖎𝖗𝖙𝐲𝕾𝖎𝖝𝖙𝐲‘𝐬? Klik tombol **Open Approach Ticket** untuk memulai tes behavior RP (6 pertanyaan).\n"
                "⚠️ Kalau salah satu, tes akan diulang dari awal. Jika lulus, channel privat akan dibuat dan staff akan review."
            ),
            color=discord.Color.dark_grey()
        )
        embed.set_footer(text=interaction.guild.name)

        view = PanelView(self.bot, STAFF_ROLE_ID, STAFF_ROLE_ID_2, STAFF_ROLE_ID_3)
        await channel.send(embed=embed, view=view)
        await interaction.response.send_message(f"✅ Panel recruitment dikirim ke {channel.mention}", ephemeral=True)


# ==============================
# 🎫 PANEL VIEW (persistent)
# ==============================
class PanelView(discord.ui.View):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int):
        super().__init__(timeout=None)
        self.bot = bot
        self.staff_role_id = staff_role_id
        self.staff_role_id_2 = staff_role_id_2
        self.staff_role_id_3 = staff_role_id_3

    @discord.ui.button(label="🎫 Open Approach Ticket", style=discord.ButtonStyle.primary, custom_id="panel_open_ticket")
    async def open_ticket(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Prioritas pengecekan aktif ticket dulu, lalu quiz aktif, lalu baru mulai quiz.
        if is_user_passed(interaction.user.id):
            if interaction.guild is not None and not active_ticket_channel_exists(interaction.guild, interaction.user.id):
                remove_passed_user(interaction.user.id)
                print(f"[CLEANUP] Removed stale active ticket for user {interaction.user.id}; no corresponding channel was found.")
            else:
                await interaction.response.send_message(
                    "❌ Lo udah punya ticket. Tunggu staff review dulu!",
                    ephemeral=True
                )
                return

        # Prevent race condition: block if user is already in a quiz
        if interaction.user.id in USERS_IN_PROGRESS:
            await interaction.response.send_message(
                "⏳ Lo masih dalam proses tes. Selesaikan dulu!",
                ephemeral=True
            )
            return

        USERS_IN_PROGRESS.add(interaction.user.id)
        try:
            await interaction.response.send_message(
                embed=Question1.make_embed(),
                view=Question1(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, [], interaction.user.id),
                ephemeral=True
            )
        except Exception:
            USERS_IN_PROGRESS.discard(interaction.user.id)
            raise


# ==============================
# 🔁 RESTART HELPER
# ==============================
async def restart_quiz(
    interaction: discord.Interaction,
    bot: commands.Bot,
    staff_role_id: int,
    staff_role_id_2: int,
    staff_role_id_3: int,
    user_id: int
):
    try:
        if not interaction.response.is_done():
            await interaction.response.defer()

        new_view = Question1(
            bot,
            staff_role_id,
            staff_role_id_2,
            staff_role_id_3,
            [],
            user_id
        )

        await interaction.edit_original_response(
            content="❌ Jawaban salah — tes diulang dari awal...",
            embed=Question1.make_embed(),
            view=new_view
        )

        USERS_IN_PROGRESS.add(user_id)

    except discord.NotFound as e:
        USERS_IN_PROGRESS.discard(user_id)
        print(
            f"[RESTART_QUIZ] Interaction webhook invalid for {user_id}: {e}"
        )

    except Exception as e:
        USERS_IN_PROGRESS.discard(user_id)
        print(
            f"[RESTART_QUIZ] Failed to restart quiz for {user_id}: {e}"
        )

        try:
            if interaction.response.is_done():
                await interaction.followup.send(
                    "❌ Gagal memulai ulang quiz. "
                    "Silakan klik Open Approach Ticket lagi.",
                    ephemeral=True
                )
        except Exception as followup_error:
            print(
                f"[RESTART_QUIZ] Followup failed: {followup_error}"
            )


# ==============================
# ❓ QUESTIONS (1..6)
# ==============================
class BaseQuestion(discord.ui.View):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(timeout=60)
        self.bot = bot
        self.staff_role_id = staff_role_id
        self.staff_role_id_2 = staff_role_id_2
        self.staff_role_id_3 = staff_role_id_3
        self.answers = answers
        self.user_id = user_id

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "❌ Ini bukan quiz kamu.",
                ephemeral=True
            )
            return False

        if is_user_passed(interaction.user.id):
            await interaction.response.send_message(
                "❌ Kamu sudah memiliki ticket!",
                ephemeral=True
            )
            return False
        return True

    async def on_timeout(self):
        USERS_IN_PROGRESS.discard(self.user_id)
        print(f"[QUIZ_TIMEOUT] Cleaned up user {self.user_id} from USERS_IN_PROGRESS; view timed out.")

    @discord.ui.button(label="❌ Cancel Quiz", style=discord.ButtonStyle.danger, custom_id="cancel_quiz")
    async def cancel_quiz(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("❌ Ini bukan quiz kamu.", ephemeral=True)
            return

        USERS_IN_PROGRESS.discard(self.user_id)
        self.stop()
        await interaction.response.edit_message(
            content="❌ Quiz dibatalkan. Kamu bisa memulai Approach Ticket lagi kapan saja.",
            embed=None,
            view=None
        )


class Question1(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 1/6 — No RDM / Behavior Gangster",
            description=(
                "Lo lagi nongkrong di turf bersama crew. Tiba-tiba ada orang asing berdiri di depan turf dan terus memperhatikan kalian. "
                "Apa yang lo lakukan?\n"
            ),
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Langsung tembak karena dia mencurigakan.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="B. Dekati dan tanyakan keperluannya sambil tetap waspada.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.answers.append(True)
        self.stop()
        await i.response.edit_message(embed=Question2.make_embed(), view=Question2(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.answers, self.user_id))

    @discord.ui.button(label="C. Panggil semua crew untuk langsung mengeroyoknya", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)


class Question2(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 2/6 — No RDM",
            description="Ada warga sipil mengejek gang lo dengan kata-kata kasar. "
            "Apa respons yang paling masuk akal?",
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Langsung keluarkan senjata dan bunuh dia.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="B. Bangun alur RP terlebih dahulu dan selesaikan sesuai situasi.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.answers.append(True)
        self.stop()
        await i.response.edit_message(embed=Question3.make_embed(), view=Question3(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.answers, self.user_id))

    @discord.ui.button(label="C. Langsung SIKATT ga banyak bacot.", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)


class Question3(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 3/6 — No RP Fear",
            description="Lo sedang sendirian. Tiba-tiba empat anggota rival turun dari mobil dan semuanya mengarahkan senjata ke kepala lo. "
            "Apa yang seharusnya dilakukan?",
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Menghargai nyawa karakter, tetap tenang, and mengikuti situasi.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.answers.append(True)
        self.stop()
        await i.response.edit_message(embed=Question4.make_embed(), view=Question4(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.answers, self.user_id))

    @discord.ui.button(label="B. Lari zig-zag sambil menghina mereka.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="C. Mengeluarkan pistol dan menembak semuanya sendirian (asal patem)", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)


class Question4(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 4/6 — Metagaming",
            description="Teman lo di Discord bilang kalau rival sedang kumpul di sebuah rumah. Karakter lo sama sekali tidak mengetahui informasi itu. "
            "Apa yang harus lo lakukan?",
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Langsung datang ke lokasi tersebut.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="B. Abaikan informasi OOC sampai karakter mendapat informasi secara IC.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.answers.append(True)
        self.stop()
        await i.response.edit_message(embed=Question5.make_embed(), view=Question5(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.answers, self.user_id))

    @discord.ui.button(label="C. Datang diam-diam asalkan tidak ketahuan.", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)


class Question5(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 5/6 — Powergaming",
            description=(
                "Saat berkelahi, lo mengetik:\n\n"
                "/me memukul kepala lawan hingga pingsan.\n\n"
                "Apa yang salah dari RP tersebut?"
            ),
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Tidak ada yang salah.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="B. Tentukan hasil aksi lawan tanpa respon.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.answers.append(True)
        self.stop()
        await i.response.edit_message(embed=Question6.make_embed(), view=Question6(self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.answers, self.user_id))

    @discord.ui.button(label="C. Salah karena kurang detail.", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)


class Question6(BaseQuestion):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: int, staff_role_id_3: int, answers: List[bool], user_id: int):
        super().__init__(bot, staff_role_id, staff_role_id_2, staff_role_id_3, answers, user_id)

    @staticmethod
    def make_embed():
        return discord.Embed(
            title="📜 Pertanyaan 6/6 — Behavior & Loyalty",
            description=(
                "Seorang anggota baru ingin menembak seseorang hanya karena diejek.\n\n"
                "Sebagai anggota yang lebih senior, apa yang lo lakukan?"
            ),
            color=discord.Color.dark_grey()
        )

    @discord.ui.button(label="A. Menyuruhnya menembak agar nama gang ditakuti.", style=discord.ButtonStyle.secondary)
    async def a(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="B. Ikut memprovokasi dan mencari masalah.", style=discord.ButtonStyle.secondary)
    async def b(self, i, b):
        self.stop()
        await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    @discord.ui.button(label="C. Tahan anggota dan ajari alur RP benar.", style=discord.ButtonStyle.secondary)
    async def c(self, i, b):
        self.answers.append(True)
        self.stop()
        if len(self.answers) >= 6:
            await i.response.edit_message(content="⏳ Memproses pembuatan ticket...", embed=None, view=None)
            try:
                await self.create_ticket(i)
            finally:
                USERS_IN_PROGRESS.discard(self.user_id)
        else:
            await restart_quiz(i, self.bot, self.staff_role_id, self.staff_role_id_2, self.staff_role_id_3, self.user_id)

    async def create_ticket(self, interaction: discord.Interaction):
        user = interaction.user
        guild = interaction.guild
        channel = None

        try:
            if guild is None:
                await interaction.followup.send("❌ Guild tidak tersedia.", ephemeral=True)
                return

            required_perms = {
                "View Channels": guild.me.guild_permissions.view_channel,
                "Send Messages": guild.me.guild_permissions.send_messages,
                "Manage Channels": guild.me.guild_permissions.manage_channels,
                "Manage Roles": guild.me.guild_permissions.manage_roles,
                "Manage Permissions": guild.me.guild_permissions.manage_permissions,
            }
            missing_perms = [name for name, allowed in required_perms.items() if not allowed]
            if missing_perms:
                await interaction.followup.send(
                    f"❌ Bot kekurangan izin: {', '.join(missing_perms)}",
                    ephemeral=True,
                )
                return

            staff_role = guild.get_role(STAFF_ROLE_ID)
            staff_role_2 = guild.get_role(STAFF_ROLE_ID_2)
            staff_role_3 = guild.get_role(STAFF_ROLE_ID_3)
            if staff_role is None and staff_role_2 is None and staff_role_3 is None:
                await interaction.followup.send("❌ Staff role tidak ditemukan.", ephemeral=True)
                return
            # Gunakan staff_role yang tersedia
            if staff_role is None:
                staff_role = staff_role_2 or staff_role_3
            if staff_role_2 is None:
                staff_role_2 = staff_role_3

            safe_name = "".join(ch for ch in user.name.lower().replace(" ", "-") if ch.isalnum() or ch == "-")
            category = await ensure_ticket_category(guild)
            if category is None:
                await interaction.followup.send(
                    "❌ Category ticket tidak dapat ditemukan/dipakai. Cek konfigurasi APPROACH_CATEGORY_ID / CATEGORY_ID_2.",
                    ephemeral=True,
                )
                return

            base_name = f"approach-{safe_name}-{user.id}"
            channel_name = base_name
            counter = 1
            while discord.utils.get(guild.text_channels, name=channel_name):
                channel_name = f"{base_name}-{counter}"
                counter += 1

            overwrites = {
                guild.default_role: discord.PermissionOverwrite(view_channel=False),
                user: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
                staff_role: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True),
            }
            if staff_role_2 is not None:
                overwrites[staff_role_2] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True,
                )
            if staff_role_3 is not None:
                overwrites[staff_role_3] = discord.PermissionOverwrite(
                    view_channel=True,
                    send_messages=True,
                    read_message_history=True,
                )

            channel = await guild.create_text_channel(channel_name, category=category, overwrites=overwrites)

            embed = discord.Embed(
                title="🟣 𝕯𝖎𝖗𝖙𝐲𝕾𝖎𝖝𝖙𝐲‘𝐬 — Approach Ticket",
                description=(
                    f"Yo {user.mention}, selamat kamu lulus tes RP.\n"
                    f"Tulis alasan kenapa kamu layak bergabung. Staff {staff_role.mention} akan melakukan interview.\n\n"
                    "Rules: wajib voice saat interview dan beroleplay pun."
                ),
                color=discord.Color.dark_grey(),
                timestamp=datetime.now(timezone.utc)
            )
            embed.set_footer(text="𝕯𝖎𝖗𝖙𝐲𝕾𝖎𝖝𝖙𝐲‘𝐬 Recruitment")

            control_view = TicketControlView(self.bot, STAFF_ROLE_ID, STAFF_ROLE_ID_2, STAFF_ROLE_ID_3)
            await channel.send(embed=embed, view=control_view)
            # Add user to passed list only after the ticket message itself was created successfully.
            add_passed_user(user.id)

            # Edit original message to remove the question, answers (view), and congratulate the user
            try:
                await interaction.edit_original_response(
                    content=f"🎉 **Selamat!** Kamu lulus tes RP. Ticket kamu telah dibuat: {channel.mention}",
                    embed=None,
                    view=None
                )
            except Exception:
                pass

            if LOG_CHANNEL_ID:
                log = self.bot.get_channel(LOG_CHANNEL_ID)
                if log:
                    le = discord.Embed(title="✅ Approach Ticket Opened", color=discord.Color.green(), timestamp=datetime.now(timezone.utc))
                    le.add_field(name="User", value=f"{user} (`{user.id}`)", inline=False)
                    le.add_field(name="Channel", value=f"{channel.mention} (`{channel.id}`)", inline=False)
                    await log.send(embed=le)
        except Exception as e:
            traceback.print_exc()
            if channel is not None:
                try:
                    await channel.delete(reason=f"Approach ticket creation failed for {user.id}")
                except Exception as cleanup_e:
                    traceback.print_exc()
                    print(f"[CLEANUP] Failed to delete orphan channel {channel.id}: {cleanup_e}")
            await interaction.followup.send(
                f"❌ Error:\n```{e}```",
                ephemeral=True,
            )


# ==============================
# 🧨 TICKET CONTROL VIEW (persistent)
# ==============================
class TicketControlView(discord.ui.View):
    def __init__(self, bot: commands.Bot, staff_role_id: int, staff_role_id_2: Optional[int] = None, staff_role_id_3: Optional[int] = None):
        super().__init__(timeout=None)
        self.bot = bot
        self.staff_role_id = staff_role_id
        self.staff_role_id_2 = staff_role_id_2
        self.staff_role_id_3 = staff_role_id_3
        self.claimer_id: Optional[int] = None

    @discord.ui.button(label="🧨 Claim Ticket", style=discord.ButtonStyle.secondary, custom_id="ticket_claim")
    async def claim(self, i, b):
        # STAFF_ROLE_ID_3 is an operational ticket role. It is not an admin.
        # Claim authorization is therefore explicitly role-ID based for the three support roles.
        allowed_claim_roles = {self.staff_role_id}
        if self.staff_role_id_2:
            allowed_claim_roles.add(self.staff_role_id_2)
        if self.staff_role_id_3:
            allowed_claim_roles.add(self.staff_role_id_3)

        is_staff = any(r.id in allowed_claim_roles for r in i.user.roles)
        if not is_staff:
            await i.response.send_message("🚫 Hanya staff yang bisa claim ticket ini.", ephemeral=True)
            return

        if self.claimer_id:
            await i.response.send_message("❗ Sudah ada staff yang claim ticket ini.", ephemeral=True)
            return

        self.claimer_id = i.user.id
        await i.response.send_message(f"🔔 Ticket claimed oleh {i.user.mention}", ephemeral=True)
        await i.channel.send(f"🔔 Ticket ini telah di-claim oleh {i.user.mention}")

        if LOG_CHANNEL_ID:
            log = self.bot.get_channel(LOG_CHANNEL_ID)
            if log:
                le = discord.Embed(title="🧨 Ticket Claimed", color=discord.Color.gold(), timestamp=datetime.now(timezone.utc))
                le.add_field(name="Channel", value=f"{i.channel.mention} (`{i.channel.id}`)", inline=False)
                le.add_field(name="Claimer", value=f"{i.user} (`{i.user.id}`)", inline=False)
                await log.send(embed=le)

    @discord.ui.button(label="🔒 Close Ticket", style=discord.ButtonStyle.danger, custom_id="ticket_close")
    async def close(self, i, b):
        # Close authorization remains role-ID based for staff support roles only.
        # STAFF_ROLE_ID_3 can close, but is not granted any Discord admin permission.
        allowed_close_roles = {self.staff_role_id}
        if self.staff_role_id_2:
            allowed_close_roles.add(self.staff_role_id_2)
        if self.staff_role_id_3:
            allowed_close_roles.add(self.staff_role_id_3)

        is_staff = any(r.id in allowed_close_roles for r in i.user.roles)
        allowed = is_staff or (self.claimer_id == i.user.id)
        if not allowed:
            await i.response.send_message("🚫 Hanya staff atau claimer yang dapat menutup ticket.", ephemeral=True)
            return

        await i.response.send_message("⏳ Ticket akan ditutup dalam 5 detik...", ephemeral=True)
        await asyncio.sleep(5)

        ch_name = i.channel.name

        # Extract user ID from channel name (e.g. approach-username-123456789012345678 or approach-username-123456789012345678-1)
        match = re.search(r'-(\d{17,20})(?:-\d+)?$', ch_name)
        user_id = int(match.group(1)) if match else None

        # Close Ticket must be a channel-only lifecycle: this never deletes the parent category.
        # The category remains persistent so future tickets can reuse the same ticket category.
        parent = i.channel.category
        try:
            await i.channel.delete(reason=f"Closed by {i.user}")
        except Exception as e:
            traceback.print_exc()
            await i.followup.send(
                f"❌ Gagal menutup ticket `{ch_name}`. Active ticket state tetap dipertahankan. Error: `{e}`",
                ephemeral=True,
            )
            return

        print(f"[TICKET_CLOSE] Deleted ticket channel: {ch_name}")
        if parent is not None:
            print(f"[TICKET_CLOSE] Parent category preserved: {parent.name} ({parent.id})")
        else:
            print(f"[TICKET_CLOSE] Parent category preserved: <none>")

        if user_id is not None:
            remove_passed_user(user_id)

        if LOG_CHANNEL_ID:
            log = self.bot.get_channel(LOG_CHANNEL_ID)
            if log:
                le = discord.Embed(title="🔒 Ticket Closed", color=discord.Color.dark_grey(), timestamp=datetime.now(timezone.utc))
                le.add_field(name="Channel", value=ch_name, inline=False)
                le.add_field(name="Closed By", value=f"{i.user} (`{i.user.id}`)", inline=False)
                await log.send(embed=le)


async def setup(bot: commands.Bot):
    await bot.add_cog(TicketSystem(bot))
