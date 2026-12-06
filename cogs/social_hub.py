import discord
from discord.ext import commands
import json
import os

CONFIG_FILE = "social_hub.json"

DEFAULT_CONFIG = {
    "embed": {
        "title": "𝕯𝖎𝖗𝖙𝖞 𝕾𝖎𝖝𝖙𝖞' 𝕾𝖔𝖈𝖎𝖆𝖑 𝕳𝖚𝖇",
        "description": """BEYOND THE SERVER. 🕸️
        Get to know Dirty Sixtys, follow our journey, and discover what happens beyond the circle.
        Take a look around.""",
        "color": 16711680
    },
    "links": [
        {
            "label": "Discord",
            "emoji": "🚀",
            "url": "https://discord.gg/mRwwJAFc8U"
        },
        {
            "label": "TikTok",
            "emoji": "🎵",
            "url": "https://tiktok.com/@your-tiktok"
        },
        {
            "label": "YouTube",
            "emoji": "▶️",
            "url": "https://youtube.com/@your-youtube"
        }
    ]
}

COLORS_MAP = {
    "red": {"value": 0xFF0000, "label": "Merah", "emoji": "🔴"},
    "orange": {"value": 0xFFA500, "label": "Orange", "emoji": "🟠"},
    "yellow": {"value": 0xFFFF00, "label": "Kuning", "emoji": "🟡"},
    "green": {"value": 0x00FF00, "label": "Hijau", "emoji": "🟢"},
    "cyan": {"value": 0x00FFFF, "label": "Cyan", "emoji": "🩵"},
    "blue": {"value": 0x0000FF, "label": "Biru", "emoji": "🔵"},
    "purple": {"value": 0x8000FF, "label": "Ungu", "emoji": "🟣"},
    "pink": {"value": 0xFF69B4, "label": "Pink", "emoji": "🩷"},
    "white": {"value": 0xFFFFFF, "label": "Putih", "emoji": "⚪"},
    "black": {"value": 0x000000, "label": "Hitam", "emoji": "⚫"}
}

def load_config():
    if not os.path.exists(CONFIG_FILE):
        save_config(DEFAULT_CONFIG)
        return DEFAULT_CONFIG.copy()
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading {CONFIG_FILE}: {e}")
        return DEFAULT_CONFIG.copy()

def save_config(config):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4)

def is_valid_url(url):
    return url.startswith("http://") or url.startswith("https://")

def build_public_hub(bot, config):
    embed_cfg = config.get("embed", {})
    title = embed_cfg.get("title", "")
    desc = embed_cfg.get("description", "")
    color = embed_cfg.get("color", 16711680)
    
    embed = discord.Embed(
        title=title, 
        description=desc, 
        color=discord.Color(color)
    )
    
    if bot.user and bot.user.display_avatar:
        embed.set_thumbnail(url=bot.user.display_avatar.url)

    view = discord.ui.View(timeout=None)
    links = config.get("links", [])
    
    for i, link in enumerate(links):
        label = link.get("label", "Link")
        url = link.get("url")
        emoji = link.get("emoji")
        
        if not url or not is_valid_url(url):
            continue
            
        row = i // 5
        if row > 4:
            break
            
        if emoji and not emoji.strip():
            emoji = None
            
        try:
            view.add_item(
                discord.ui.Button(
                    label=label, 
                    style=discord.ButtonStyle.link, 
                    url=url, 
                    emoji=emoji, 
                    row=row
                )
            )
        except Exception:
            try:
                view.add_item(
                    discord.ui.Button(
                        label=label, 
                        style=discord.ButtonStyle.link, 
                        url=url, 
                        row=row
                    )
                )
            except Exception:
                pass
                
    return embed, view

# --- MODALS ---

class AddLinkModal(discord.ui.Modal, title="Tambah Link Social Media"):
    def __init__(self):
        super().__init__()
        self.label_input = discord.ui.TextInput(label="Nama / Label", placeholder="Misal: Instagram")
        self.emoji_input = discord.ui.TextInput(label="Emoji (Opsional)", required=False, placeholder="Misal: 📸")
        self.url_input = discord.ui.TextInput(label="URL", placeholder="Misal: https://instagram.com/...")
        
        self.add_item(self.label_input)
        self.add_item(self.emoji_input)
        self.add_item(self.url_input)

    async def on_submit(self, interaction: discord.Interaction):
        url = self.url_input.value.strip()
        if not is_valid_url(url):
            return await interaction.response.send_message("❌ URL tidak valid. Harus menggunakan http:// atau https://", ephemeral=True)
            
        config = load_config()
        if len(config.get("links", [])) >= 25:
            return await interaction.response.send_message("❌ Maksimal 25 link social media.", ephemeral=True)
            
        new_link = {
            "label": self.label_input.value.strip(),
            "url": url
        }
        emoji = self.emoji_input.value.strip()
        if emoji:
            new_link["emoji"] = emoji
            
        config.setdefault("links", []).append(new_link)
        save_config(config)
        await interaction.response.send_message(f"✅ Link `{new_link['label']}` berhasil ditambahkan.", ephemeral=True)

class EditLinkModal(discord.ui.Modal, title="Edit Link"):
    def __init__(self, index, config):
        super().__init__()
        self.index = index
        self.config = config
        link = config["links"][index]
        
        self.label_input = discord.ui.TextInput(label="Nama / Label", default=link.get("label", ""))
        self.emoji_input = discord.ui.TextInput(label="Emoji (Opsional)", required=False, default=link.get("emoji", ""))
        self.url_input = discord.ui.TextInput(label="URL", default=link.get("url", ""))
        
        self.add_item(self.label_input)
        self.add_item(self.emoji_input)
        self.add_item(self.url_input)

    async def on_submit(self, interaction: discord.Interaction):
        url = self.url_input.value.strip()
        if not is_valid_url(url):
            return await interaction.response.send_message("❌ URL tidak valid.", ephemeral=True)
            
        link = self.config["links"][self.index]
        link["label"] = self.label_input.value.strip()
        link["url"] = url
        
        emoji = self.emoji_input.value.strip()
        if emoji:
            link["emoji"] = emoji
        elif "emoji" in link:
            del link["emoji"]
            
        save_config(self.config)
        await interaction.response.send_message(f"✅ Link `{link['label']}` berhasil diubah.", ephemeral=True)

class EditEmbedModal(discord.ui.Modal, title="Edit Embed"):
    def __init__(self, config):
        super().__init__()
        self.config = config
        
        self.title_input = discord.ui.TextInput(
            label="Title", 
            default=config.get("embed", {}).get("title", "")
        )
        self.desc_input = discord.ui.TextInput(
            label="Description", 
            style=discord.TextStyle.paragraph,
            default=config.get("embed", {}).get("description", "")
        )
        
        self.add_item(self.title_input)
        self.add_item(self.desc_input)

    async def on_submit(self, interaction: discord.Interaction):
        if "embed" not in self.config:
            self.config["embed"] = DEFAULT_CONFIG["embed"].copy()
            
        self.config["embed"]["title"] = self.title_input.value.strip()
        self.config["embed"]["description"] = self.desc_input.value.strip()
        save_config(self.config)
        await interaction.response.send_message("✅ Embed berhasil diubah.", ephemeral=True)


# --- VIEWS (Select Menus) ---

class EditLinkSelect(discord.ui.Select):
    def __init__(self, config):
        self.config = config
        options = []
        for i, link in enumerate(config.get("links", [])):
            emoji = link.get("emoji")
            if emoji and not emoji.strip(): emoji = None
            try:
                options.append(discord.SelectOption(label=link["label"], value=str(i), emoji=emoji))
            except Exception:
                options.append(discord.SelectOption(label=link["label"], value=str(i)))
                
        super().__init__(placeholder="Pilih link yang mau diedit...", options=options)

    async def callback(self, interaction: discord.Interaction):
        idx = int(self.values[0])
        await interaction.response.send_modal(EditLinkModal(idx, self.config))

class EditLinkSelectView(discord.ui.View):
    def __init__(self, config):
        super().__init__(timeout=120)
        self.add_item(EditLinkSelect(config))

class RemoveLinkSelect(discord.ui.Select):
    def __init__(self, config):
        self.config = config
        options = []
        for i, link in enumerate(config.get("links", [])):
            emoji = link.get("emoji")
            if emoji and not emoji.strip(): emoji = None
            try:
                options.append(discord.SelectOption(label=link["label"], value=str(i), emoji=emoji))
            except Exception:
                options.append(discord.SelectOption(label=link["label"], value=str(i)))
                
        super().__init__(placeholder="Pilih link yang mau dihapus...", options=options)

    async def callback(self, interaction: discord.Interaction):
        idx = int(self.values[0])
        link = self.config["links"][idx]
        await interaction.response.edit_message(
            content=f"⚠️ Apakah kamu yakin ingin menghapus: **{link['label']}**?", 
            view=RemoveConfirmView(idx, self.config)
        )

class RemoveLinkSelectView(discord.ui.View):
    def __init__(self, config):
        super().__init__(timeout=120)
        self.add_item(RemoveLinkSelect(config))

class RemoveConfirmView(discord.ui.View):
    def __init__(self, index, config):
        super().__init__(timeout=60)
        self.index = index
        self.config = config

    @discord.ui.button(label="Ya, Hapus", style=discord.ButtonStyle.danger)
    async def btn_yes(self, interaction: discord.Interaction, button: discord.ui.Button):
        link = self.config["links"].pop(self.index)
        save_config(self.config)
        await interaction.response.edit_message(content=f"✅ Link `{link['label']}` berhasil dihapus.", view=None)

    @discord.ui.button(label="Batal", style=discord.ButtonStyle.secondary)
    async def btn_no(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="❌ Penghapusan dibatalkan.", view=None)

class ColorSelect(discord.ui.Select):
    def __init__(self, config):
        self.config = config
        options = []
        for key, data in COLORS_MAP.items():
            options.append(discord.SelectOption(
                label=data["label"],
                emoji=data["emoji"],
                value=key
            ))
        super().__init__(placeholder="🎨 Pilih warna embed...", options=options)

    async def callback(self, interaction: discord.Interaction):
        key = self.values[0]
        data = COLORS_MAP[key]
        
        if "embed" not in self.config:
            self.config["embed"] = DEFAULT_CONFIG["embed"].copy()
            
        self.config["embed"]["color"] = data["value"]
        save_config(self.config)
        
        await interaction.response.edit_message(
            content=f"✅ Warna Social Hub berhasil diubah menjadi {data['emoji']} {data['label']}.",
            view=None
        )

class ColorSelectView(discord.ui.View):
    def __init__(self, config):
        super().__init__(timeout=60)
        self.add_item(ColorSelect(config))

# --- MAIN SETUP PANEL VIEW ---

class SetupPanelView(discord.ui.View):
    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    @discord.ui.button(label="Tambah Link", emoji="➕", style=discord.ButtonStyle.primary, row=0)
    async def btn_add(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AddLinkModal())

    @discord.ui.button(label="Edit Link", emoji="✏️", style=discord.ButtonStyle.secondary, row=0)
    async def btn_edit(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        if not config.get("links"):
            return await interaction.response.send_message("❌ Tidak ada link yang tersimpan.", ephemeral=True)
        await interaction.response.send_message("Pilih link yang akan diedit:", view=EditLinkSelectView(config), ephemeral=True)

    @discord.ui.button(label="Hapus Link", emoji="🗑️", style=discord.ButtonStyle.danger, row=0)
    async def btn_remove(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        if not config.get("links"):
            return await interaction.response.send_message("❌ Tidak ada link yang tersimpan.", ephemeral=True)
        await interaction.response.send_message("Pilih link yang akan dihapus:", view=RemoveLinkSelectView(config), ephemeral=True)

    @discord.ui.button(label="Ganti Warna", emoji="🎨", style=discord.ButtonStyle.secondary, row=1)
    async def btn_color(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        await interaction.response.send_message("🎨 Pilih warna untuk embed Social Hub:", view=ColorSelectView(config), ephemeral=True)

    @discord.ui.button(label="Edit Embed", emoji="📝", style=discord.ButtonStyle.secondary, row=1)
    async def btn_embed(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        await interaction.response.send_modal(EditEmbedModal(config))

    @discord.ui.button(label="Preview", emoji="👀", style=discord.ButtonStyle.secondary, row=1)
    async def btn_preview(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        embed, view = build_public_hub(self.bot, config)
        await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    @discord.ui.button(label="Send Social Hub", emoji="📤", style=discord.ButtonStyle.success, row=2)
    async def btn_send(self, interaction: discord.Interaction, button: discord.ui.Button):
        config = load_config()
        embed, view = build_public_hub(self.bot, config)
        await interaction.channel.send(embed=embed, view=view)
        await interaction.response.send_message("✅ Social Hub berhasil dikirim ke channel.", ephemeral=True)


# --- COG ---

class SocialHub(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.hybrid_command(
        name="socialhub",
        description="Show social hub or open configuration panel (Admin)."
    )
    async def socialhub(self, ctx):
        is_admin = False
        if ctx.guild and isinstance(ctx.author, discord.Member):
            is_admin = ctx.author.guild_permissions.administrator
            
        if is_admin:
            embed = discord.Embed(
                title="SOCIAL HUB SETUP",
                description=(
                    "Kelola Social Hub bot kamu.\n"
                    "Tambahkan link, ubah embed, warna, dan lihat preview."
                ),
                color=discord.Color.blue()
            )
            await ctx.send(embed=embed, view=SetupPanelView(self.bot), ephemeral=True)
        else:
            config = load_config()
            embed, view = build_public_hub(self.bot, config)
            await ctx.send(embed=embed, view=view)

async def setup(bot):
    await bot.add_cog(SocialHub(bot))
