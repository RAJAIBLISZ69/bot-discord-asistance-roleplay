import json
import os
import re
import traceback
from datetime import datetime, timedelta, timezone
import discord
from discord import app_commands
from discord.ext import commands


WAREHOUSE_FILE = "warehouse_data.json"
def env_id_set(name: str):
    return {
        int(value.strip())
        for value in os.getenv(name, "").split(",")
        if value.strip().isdigit()
    }


ALLOWED_ROLES = env_id_set("WAREHOUSE_ALLOWED_ROLE_IDS")
TAG_ROLE_ID = int(os.getenv("WAREHOUSE_TAG_ROLE_ID", "0"))
UPDATE_CHANNEL_ID = int(os.getenv("WAREHOUSE_UPDATE_CHANNEL_ID", "0"))
WIB = timezone(timedelta(hours=7))


def default_data():
    return {
        "warehouse_data": {},
        "last_updated_by": None,
        "last_updated_at": None,
        "message_id": None,
        "channel_id": None,
    }


def write_data(data):
    with open(WAREHOUSE_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


def load_data():
    if not os.path.exists(WAREHOUSE_FILE):
        data = default_data()
        write_data(data)
        return data

    try:
        with open(WAREHOUSE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError:
        data = default_data()
        write_data(data)
        return data

    if not isinstance(data, dict):
        data = default_data()
    data.setdefault("warehouse_data", {})
    if not isinstance(data["warehouse_data"], dict):
        data["warehouse_data"] = {}
    for key, value in default_data().items():
        data.setdefault(key, value)
    return data


def save_data(data):
    current = load_data()
    current["warehouse_data"] = data.get("warehouse_data", {})
    for key in ("last_updated_by", "last_updated_at", "message_id", "channel_id"):
        if key in data:
            current[key] = data[key]
    write_data(current)


def now_wib_text():
    return datetime.now(WIB).strftime("%d/%m/%y %H:%M:%S")


def normalize_name(value: str):
    return re.sub(r"\s+", " ", value.strip()).upper()


def is_number(value: str):
    return re.fullmatch(r"\d+", value.strip()) is not None


def color_icon_for_amount(amount: int):
    if amount <= 0:
        return "⚫"
    if amount < 10:
        return "🔴"
    if amount < 100:
        return "🟡"
    return "🟢"


def has_permission(member: discord.Member):
    return any(role.id in ALLOWED_ROLES for role in member.roles)


async def reject_without_permission(interaction: discord.Interaction):
    if has_permission(interaction.user):
        return False
    await interaction.response.send_message("❌ Kamu tidak punya izin.", ephemeral=True)
    return True


def make_options(values):
    return [discord.SelectOption(label=value[:100], value=value) for value in values[:25]]


def page_values(values, page: int):
    return values[page * 25 : page * 25 + 25]


def total_select_pages(values):
    return max(1, (len(values) + 24) // 25)


def clamp_page(page: int, total_pages: int):
    return max(0, min(page, total_pages - 1))


def total_modal_pages(values):
    return max(1, (len(values) + 4) // 5)


def set_last_updated(data, user):
    data["last_updated_by"] = user.name
    data["last_updated_at"] = now_wib_text()


def generate_embed(guild: discord.Guild):
    data = load_data()
    warehouse_data = data["warehouse_data"]
    tag_role = guild.get_role(TAG_ROLE_ID)

    embed = discord.Embed(
        title=f"📦 Laporan Gudang / Warehouse — {guild.name}",
        description="━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━",
        color=discord.Color.orange(),
        timestamp=datetime.now(WIB),
    )
    if guild.icon:
        embed.set_thumbnail(url=guild.icon.url)

    if not warehouse_data:
        embed.add_field(name="📁 Warehouse kosong", value="⚠️ Warehouse masih kosong.", inline=False)

    for category in sorted(warehouse_data):
        items = warehouse_data[category]
        lines = []
        for item in sorted(items):
            amount = int(items.get(item, 0))
            icon = color_icon_for_amount(amount)
            display_amount = f"{amount:,}" if amount > 0 else "-"
            if amount == 0:
                lines.append(f"{icon} **{item}** : *{display_amount}*")
            elif amount < 10:
                lines.append(f"{icon} **{item}** : **{display_amount}** ⚠️")
            else:
                lines.append(f"{icon} **{item}** : **{display_amount}**")

        embed.add_field(
            name=f"📁 **{category}**",
            value="\n".join(lines) or f"⚠️ Kategori **{category}** belum memiliki item.",
            inline=False,
        )

    embed.add_field(name="🏷️ TAG :", value=tag_role.mention if tag_role else "-", inline=False)
    embed.set_footer(
        text=f"📦 Warehouse | Last update: {data.get('last_updated_by') or '-'} • {data.get('last_updated_at') or '-'}",
        icon_url=guild.icon.url if guild.icon else None,
    )
    return embed


async def refresh_warehouse_message(guild: discord.Guild):
    data = load_data()
    message_id = data.get("message_id")
    channel_id = data.get("channel_id")
    if not message_id or not channel_id:
        return False, "Message warehouse belum tersimpan."

    channel = guild.get_channel(channel_id)
    if channel is None:
        print("Channel warehouse tidak ditemukan.")
        data["message_id"] = None
        data["channel_id"] = None
        save_data(data)
        return False, "Channel warehouse tidak ditemukan."

    try:
        message = await channel.fetch_message(message_id)
        await message.edit(embed=generate_embed(guild))
        return True, None
    except discord.NotFound:
        print("Message warehouse sudah dihapus.")
        data["message_id"] = None
        data["channel_id"] = None
        save_data(data)
        return False, "Message warehouse sudah dihapus."
    except Exception:
        traceback.print_exc()
        return False, "Gagal update message warehouse."


async def send_update_log(guild: discord.Guild, user, title: str, lines: list[str]):
    channel = guild.get_channel(UPDATE_CHANNEL_ID)
    if channel is None:
        print("Channel log warehouse tidak ditemukan.")
        return

    tag_role = guild.get_role(TAG_ROLE_ID)
    await channel.send(
        f"📦 **{title} {now_wib_text()}**\n"
        + "\n".join(lines)
        + f"\n📋 Oleh: {user.mention}\n📍 TAG: {tag_role.mention if tag_role else '-'}"
    )


async def after_mutation(interaction: discord.Interaction, data, log_title: str, log_lines: list[str]):
    set_last_updated(data, interaction.user)
    save_data(data)
    await refresh_warehouse_message(interaction.guild)
    await send_update_log(interaction.guild, interaction.user, log_title, log_lines)


class WarehouseAmountModal(discord.ui.Modal):
    def __init__(self, category: str, mode: str, page: int = 0):
        super().__init__(title=f"{mode} {category} (Page {page + 1})")
        self.category = category
        self.mode = mode
        self.inputs = {}

        items = sorted(load_data()["warehouse_data"].get(category, {}).keys())
        self.page = clamp_page(page, total_modal_pages(items))
        for item in items[self.page * 5 : self.page * 5 + 5]:
            field = discord.ui.TextInput(
                label=item[:45],
                placeholder=f"Masukkan jumlah {item}",
                required=False,
            )
            self.inputs[item] = field
            self.add_item(field)

    async def on_submit(self, interaction: discord.Interaction):
        if await reject_without_permission(interaction):
            return

        data = load_data()
        warehouse_data = data["warehouse_data"]
        if self.category not in warehouse_data:
            await interaction.response.send_message(f"❌ Kategori **{self.category}** tidak ditemukan.", ephemeral=True)
            return

        items = warehouse_data[self.category]
        updates = []
        for item, field in self.inputs.items():
            if item not in items:
                await interaction.response.send_message(f"❌ Item **{item}** tidak ditemukan.", ephemeral=True)
                return

            value = (field.value or "").strip()
            if not value:
                continue
            if not is_number(value):
                await interaction.response.send_message(f"❌ Input untuk **{item}** bukan angka.", ephemeral=True)
                return

            amount = int(value)
            current_amount = int(items.get(item, 0))
            if self.mode == "Deposit":
                items[item] = current_amount + amount
                action = "DITAMBAHKAN"
            else:
                if amount > current_amount:
                    await interaction.response.send_message(
                        f"⚠️ Stok **{item}** tidak cukup ({current_amount}).",
                        ephemeral=True,
                    )
                    return
                items[item] = current_amount - amount
                action = "DIKURANGI"
            updates.append(f"• **{item}** {action} `{amount}`")

        if not updates:
            await interaction.response.send_message("⚠️ Tidak ada input yang diisi.", ephemeral=True)
            return

        await after_mutation(interaction, data, f"UPDATE WAREHOUSE ({self.category})", updates)
        await interaction.response.send_message(
            f"✅ {len(updates)} item berhasil di-{self.mode.lower()}.",
            ephemeral=True,
        )


class AddCategoryModal(discord.ui.Modal):
    def __init__(self):
        super().__init__(title="Add Category")
        self.category_name = discord.ui.TextInput(
            label="Nama kategori",
            placeholder="Contoh: MONEY, WEAPON, MATERIAL",
            max_length=80,
        )
        self.add_item(self.category_name)

    async def on_submit(self, interaction: discord.Interaction):
        if await reject_without_permission(interaction):
            return

        category = normalize_name(self.category_name.value)
        if not category:
            await interaction.response.send_message("❌ Nama kategori tidak boleh kosong.", ephemeral=True)
            return

        data = load_data()
        warehouse_data = data["warehouse_data"]
        if category in warehouse_data:
            await interaction.response.send_message(f"⚠️ Kategori **{category}** sudah ada.", ephemeral=True)
            return

        warehouse_data[category] = {}
        await after_mutation(interaction, data, "CATEGORY DITAMBAHKAN", [f"• **{category}** dibuat"])
        await interaction.response.send_message(f"✅ Kategori **{category}** berhasil dibuat.", ephemeral=True)


class AddItemModal(discord.ui.Modal):
    def __init__(self, category: str):
        super().__init__(title=f"Add Item - {category}")
        self.category = category
        self.item_name = discord.ui.TextInput(
            label="Nama item",
            placeholder="Contoh: M4, UZI, RED MONEY",
            max_length=80,
        )
        self.add_item(self.item_name)

    async def on_submit(self, interaction: discord.Interaction):
        if await reject_without_permission(interaction):
            return

        item = normalize_name(self.item_name.value)
        if not item:
            await interaction.response.send_message("❌ Nama item tidak boleh kosong.", ephemeral=True)
            return

        data = load_data()
        warehouse_data = data["warehouse_data"]
        if self.category not in warehouse_data:
            await interaction.response.send_message(f"❌ Kategori **{self.category}** tidak ditemukan.", ephemeral=True)
            return

        items = warehouse_data[self.category]
        if item in items:
            await interaction.response.send_message(f"⚠️ Item **{item}** sudah ada.", ephemeral=True)
            return

        items[item] = 0
        await after_mutation(interaction, data, f"ITEM DITAMBAHKAN ({self.category})", [f"• **{item}** dibuat dengan stok `0`"])
        await interaction.response.send_message(f"✅ Item **{item}** berhasil ditambahkan ke **{self.category}**.", ephemeral=True)


class AmountPageView(discord.ui.View):
    def __init__(self, category: str, mode: str, page: int, total_pages: int):
        # Temporary context view: only useful for the current category/page flow.
        # It is not restored after restart; staff can reopen the persistent warehouse panel.
        super().__init__(timeout=300)
        self.category = category
        self.mode = mode
        items = sorted(load_data()["warehouse_data"].get(category, {}).keys())
        self.total_pages = total_modal_pages(items)
        self.page = clamp_page(page, self.total_pages)

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page <= 0:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(
            content=f"Buka halaman item {self.page}/{self.total_pages}:",
            view=AmountPageView(self.category, self.mode, self.page - 1, self.total_pages),
        )

    @discord.ui.button(label="Buka Page", style=discord.ButtonStyle.primary)
    async def open_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        data = load_data()
        if self.category not in data["warehouse_data"]:
            await interaction.response.send_message(f"❌ Kategori **{self.category}** tidak ditemukan.", ephemeral=True)
            return
        items = sorted(data["warehouse_data"][self.category].keys())
        if not items:
            await interaction.response.send_message(f"⚠️ Kategori **{self.category}** belum memiliki item.", ephemeral=True)
            return
        self.page = clamp_page(self.page, total_modal_pages(items))
        await interaction.response.send_modal(WarehouseAmountModal(self.category, self.mode, self.page))

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page + 1 >= self.total_pages:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(
            content=f"Buka halaman item {self.page + 2}/{self.total_pages}:",
            view=AmountPageView(self.category, self.mode, self.page + 1, self.total_pages),
        )


class CategorySelect(discord.ui.Select):
    def __init__(self, action: str, page: int = 0):
        categories = sorted(load_data()["warehouse_data"].keys())
        page = clamp_page(page, total_select_pages(categories))
        super().__init__(placeholder="Pilih kategori...", options=make_options(page_values(categories, page)))
        self.action = action

    async def callback(self, interaction: discord.Interaction):
        if await reject_without_permission(interaction):
            return

        category = self.values[0]
        data = load_data()
        warehouse_data = data["warehouse_data"]
        if category not in warehouse_data:
            await interaction.response.send_message(f"❌ Kategori **{category}** tidak ditemukan.", ephemeral=True)
            return

        items = warehouse_data[category]
        if self.action in {"Deposit", "Withdraw"}:
            if not items:
                await interaction.response.send_message(f"⚠️ Kategori **{category}** belum punya item.", ephemeral=True)
                return

            await interaction.response.send_modal(WarehouseAmountModal(category, self.action))
            total_pages = (len(items) + 4) // 5
            if total_pages > 1:
                await interaction.followup.send(
                    f"Buka halaman item 2/{total_pages}:",
                    view=AmountPageView(category, self.action, 1, total_pages),
                    ephemeral=True,
                )
            return

        if self.action == "Add Item":
            await interaction.response.send_modal(AddItemModal(category))
            return

        if self.action == "Remove Category":
            await interaction.response.edit_message(
                content=f"⚠️ Hapus kategori **{category}**?",
                embed=generate_embed(interaction.guild),
                view=ConfirmDeleteView(delete_type="category", category=category),
            )
            return

        if self.action == "Remove Item":
            if not items:
                await interaction.response.send_message(f"⚠️ Kategori **{category}** belum punya item.", ephemeral=True)
                return
            await interaction.response.edit_message(
                content=f"Pilih item yang ingin dihapus dari **{category}**:",
                embed=generate_embed(interaction.guild),
                view=ItemSelectView(category),
            )


class CategorySelectView(discord.ui.View):
    def __init__(self, action: str, page: int = 0):
        # Temporary context view: category choices depend on the current JSON state.
        # It is intentionally not persistent so stale menus disappear after a few minutes.
        super().__init__(timeout=300)
        categories = sorted(load_data()["warehouse_data"].keys())
        self.action = action
        self.total_pages = total_select_pages(categories)
        self.page = clamp_page(page, self.total_pages)
        if categories:
            self.add_item(CategorySelect(action, self.page))

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary, row=1)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page <= 0:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(view=CategorySelectView(self.action, self.page - 1))

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary, row=1)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page + 1 >= self.total_pages:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(view=CategorySelectView(self.action, self.page + 1))


class RemoveItemSelect(discord.ui.Select):
    def __init__(self, category: str, page: int = 0):
        self.category = category
        items = sorted(load_data()["warehouse_data"].get(category, {}).keys())
        page = clamp_page(page, total_select_pages(items))
        super().__init__(placeholder="Pilih item...", options=make_options(page_values(items, page)))

    async def callback(self, interaction: discord.Interaction):
        if await reject_without_permission(interaction):
            return

        item = self.values[0]
        data = load_data()
        items = data["warehouse_data"].get(self.category)
        if items is None:
            await interaction.response.send_message(f"❌ Kategori **{self.category}** tidak ditemukan.", ephemeral=True)
            return
        if item not in items:
            await interaction.response.send_message(f"❌ Item **{item}** tidak ditemukan.", ephemeral=True)
            return

        await interaction.response.edit_message(
            content=f"⚠️ Hapus item **{item}** dari kategori **{self.category}**?",
            embed=generate_embed(interaction.guild),
            view=ConfirmDeleteView(delete_type="item", category=self.category, item=item),
        )


class ItemSelectView(discord.ui.View):
    def __init__(self, category: str, page: int = 0):
        # Temporary context view: item choices depend on the selected category.
        # If the bot restarts, staff should reopen the persistent main panel.
        super().__init__(timeout=300)
        self.category = category
        items = sorted(load_data()["warehouse_data"].get(category, {}).keys())
        self.total_pages = total_select_pages(items)
        self.page = clamp_page(page, self.total_pages)
        if items:
            self.add_item(RemoveItemSelect(category, self.page))

    @discord.ui.button(label="◀", style=discord.ButtonStyle.secondary, row=1)
    async def previous_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page <= 0:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(view=ItemSelectView(self.category, self.page - 1))

    @discord.ui.button(label="▶", style=discord.ButtonStyle.secondary, row=1)
    async def next_page(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        if self.page + 1 >= self.total_pages:
            await interaction.response.defer()
            return
        await interaction.response.edit_message(view=ItemSelectView(self.category, self.page + 1))


class ConfirmDeleteView(discord.ui.View):
    def __init__(self, delete_type: str, category: str, item: str | None = None):
        # Temporary confirmation view: delete intent is context-specific and should not survive restart.
        super().__init__(timeout=300)
        self.delete_type = delete_type
        self.category = category
        self.item = item

    @discord.ui.button(label="✅ Ya", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return

        data = load_data()
        warehouse_data = data["warehouse_data"]
        if self.category not in warehouse_data:
            await interaction.response.edit_message(
                content=f"❌ Kategori **{self.category}** tidak ditemukan.",
                embed=generate_embed(interaction.guild),
                view=WarehouseMainView(),
            )
            return

        if self.delete_type == "category":
            removed = warehouse_data.pop(self.category)
            await after_mutation(
                interaction,
                data,
                "CATEGORY DIHAPUS",
                [f"• **{self.category}** dihapus beserta `{len(removed)}` item"],
            )
            await interaction.response.edit_message(
                content=f"✅ Kategori **{self.category}** berhasil dihapus.",
                embed=generate_embed(interaction.guild),
                view=WarehouseMainView(),
            )
            return

        items = warehouse_data[self.category]
        if self.item not in items:
            await interaction.response.edit_message(
                content=f"❌ Item **{self.item}** tidak ditemukan.",
                embed=generate_embed(interaction.guild),
                view=WarehouseMainView(),
            )
            return

        removed_amount = items.pop(self.item)
        await after_mutation(
            interaction,
            data,
            f"ITEM DIHAPUS ({self.category})",
            [f"• **{self.item}** dihapus dengan stok terakhir `{removed_amount}`"],
        )
        await interaction.response.edit_message(
            content=f"✅ Item **{self.item}** berhasil dihapus.",
            embed=generate_embed(interaction.guild),
            view=WarehouseMainView(),
        )

    @discord.ui.button(label="❌ Tidak", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await reject_without_permission(interaction):
            return
        await interaction.response.edit_message(
            content="❌ Proses hapus dibatalkan.",
            embed=generate_embed(interaction.guild),
            view=WarehouseMainView(),
        )


class WarehouseMainView(discord.ui.View):
    def __init__(self):
        # Persistent main panel: timeout=None plus fixed custom_id buttons allow Discord
        # interactions to keep working after bot restart when this view is re-registered.
        super().__init__(timeout=None)

    async def interaction_check(self, interaction: discord.Interaction):
        return not await reject_without_permission(interaction)

    async def show_category_picker(self, interaction: discord.Interaction, action: str, content: str):
        if not load_data()["warehouse_data"]:
            await interaction.response.edit_message(
                content="⚠️ Warehouse masih kosong. Buat kategori dulu dengan tombol Add Category.",
                embed=generate_embed(interaction.guild),
                view=WarehouseMainView(),
            )
            return

        await interaction.response.edit_message(
            content=content,
            embed=generate_embed(interaction.guild),
            view=CategorySelectView(action),
        )

    @discord.ui.button(label="📥 Deposit", style=discord.ButtonStyle.success, row=0, custom_id="warehouse_deposit")
    async def deposit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_category_picker(interaction, "Deposit", "Pilih kategori untuk deposit:")

    @discord.ui.button(label="📤 Withdraw", style=discord.ButtonStyle.danger, row=0, custom_id="warehouse_withdraw")
    async def withdraw(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_category_picker(interaction, "Withdraw", "Pilih kategori untuk withdraw:")

    @discord.ui.button(label="➕ Add Item", style=discord.ButtonStyle.primary, row=1, custom_id="warehouse_add_item")
    async def add_item(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_category_picker(interaction, "Add Item", "Pilih kategori untuk item baru:")

    @discord.ui.button(label="➖ Remove Item", style=discord.ButtonStyle.secondary, row=1, custom_id="warehouse_remove_item")
    async def remove_item(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_category_picker(interaction, "Remove Item", "Pilih kategori item yang ingin dihapus:")

    @discord.ui.button(label="➕ Add Category", style=discord.ButtonStyle.primary, row=2, custom_id="warehouse_add_category")
    async def add_category(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AddCategoryModal())

    @discord.ui.button(label="➖ Remove Category", style=discord.ButtonStyle.secondary, row=2, custom_id="warehouse_remove_category")
    async def remove_category(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.show_category_picker(interaction, "Remove Category", "Pilih kategori yang ingin dihapus:")

    @discord.ui.button(label="📋 Lihat Data", style=discord.ButtonStyle.secondary, row=3, custom_id="warehouse_view_data")
    async def view_data(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="📊 Data gudang terbaru:",
            embed=generate_embed(interaction.guild),
            view=WarehouseMainView(),
        )


class WarehouseCommand(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="warehouse", description="Kelola atau lihat data warehouse.")
    async def warehouse(self, interaction: discord.Interaction):
        if not has_permission(interaction.user):
            await interaction.response.send_message("❌ Kamu tidak punya izin.", ephemeral=True)
            return

        await interaction.response.send_message(
            "📦 Pilih aksi warehouse:",
            embed=generate_embed(interaction.guild),
            view=WarehouseMainView(),
            ephemeral=True,
        )


async def setup(bot):
    await bot.add_cog(WarehouseCommand(bot))
