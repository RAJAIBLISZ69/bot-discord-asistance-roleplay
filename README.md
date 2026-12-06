# Discord Roleplay Assistant Bot

A Discord bot built with **Python** and **discord.py** to support the daily operations of GTA Roleplay communities.

The bot combines recruitment management, staff utilities, warehouse inventory, message logging, social media integration, and interactive roleplay mini-games in one application.

## Features

| Feature | Description |
|---|---|
| 🎫 Recruitment Ticket System | Interactive recruitment panel with a six-question roleplay behavior quiz, automatic ticket creation, and staff controls. |
| 📦 Warehouse Management | Manage inventory with deposit, withdraw, add item, remove item, and category management. |
| 🥊 Street Fight | Interactive 1v1 fighting mini-game with punch, block, and dodge mechanics. |
| 📝 Message Logger | Automatically logs edited and deleted messages to a configured Discord channel. |
| 🌐 Social Hub | Displays community social media links through an interactive embed panel. |
| 🎨 Embed Builder | Create, customize, preview, and publish Discord embeds. |
| 📖 Help Menu | Interactive guide to available bot commands and features. |
| 🤖 Bot Presence | Custom Discord activity and community support command. |
| 🛠️ Admin Utilities | Restricted commands for server management. |

## Tech Stack

- Python
- discord.py 2.7.1
- python-dotenv
- JSON-based local data storage

## Project Structure

```text
bot-discord-asistance-roleplay/
│
├── main.py
├── requirements.txt
│
├── cogs/
│   ├── approach_ticket.py
│   ├── clear_command.py
│   ├── embed_command.py
│   ├── help_command.py
│   ├── message_logger.py
│   ├── presence.py
│   ├── social_hub.py
│   ├── streetfight.py
│   └── warehouse_command.py
│
├── config.json
├── fight_data.json
├── passed_users.json
├── social_hub.json
└── warehouse_data.json
```

## Requirements

- Python 3.10 or newer
- A Discord account
- A Discord application and bot token
- A Discord server with the necessary bot permissions

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/RAJAIBLISZ69/bot-discord-asistance-roleplay.git

cd bot-discord-asistance-roleplay
```

### 2. Create a virtual environment

**Linux / macOS**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

**Windows**

```powershell
py -m venv .venv

.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory.

```env
DISCORD_TOKEN=your_discord_bot_token

LOG_CHANNEL_ID=your_log_channel_id

# Recruitment Ticket Configuration
STAFF_ROLE_ID=your_staff_role_id
STAFF_ROLE_ID_2=your_second_staff_role_id
STAFF_ROLE_ID_3=your_support_role_id

APPROACH_CATEGORY_ID=your_ticket_category_id
CATEGORY_ID_2=your_secondary_category_id

# Message Logger
ALLOWED_ROLE_ID=your_allowed_role_id
```

Replace the placeholder values with the corresponding IDs from your own Discord server.

**Important:** Some modules also contain hard-coded Discord role IDs, channel IDs, and user IDs. Review and replace those values before deploying the bot to another server.

### 5. Configure Discord Bot Intents

Open the Discord Developer Portal and enable the following privileged gateway intents:

- Server Members Intent
- Message Content Intent

Make sure the bot has the necessary permissions for the features you intend to use, including managing channels, viewing messages, sending messages, and reading message history.

### 6. Run the bot

```bash
python main.py
```

The bot will load its extensions from the `cogs/` directory, register persistent interactive views, and synchronize application commands.

## Available Commands

| Command | Description |
|---|---|
| `/ticket_panel` | Create a recruitment ticket panel. |
| `/warehouse` | Open the warehouse management panel. |
| `/streetfight` | Start or challenge someone to a 1v1 fight. |
| `/setupmessage` | Configure the message logging channel. |
| `/socialhub` | View or configure the Social Hub. |
| `/embed` | Create and preview custom embeds. |
| `/help` | Display the bot help menu. |
| `/clear` | Clear slash commands from the current server. |
| `support` | Display community support information. |

Access to certain commands is restricted by configured staff roles or user permissions.

## Data Storage

The bot uses JSON files to store its application data.

| File | Purpose |
|---|---|
| `fight_data.json` | Player statistics, cash, respect, wins, and losses. |
| `passed_users.json` | Users who passed the recruitment quiz. |
| `social_hub.json` | Social Hub configuration and community links. |
| `warehouse_data.json` | Warehouse inventory and message references. |
| `config.json` | Message logger configuration. |

Back up these files regularly to avoid losing stored application data.

## Security Notes

- Never share or commit your Discord bot token.
- Keep your `.env` file private.
- Replace server-specific IDs before deploying the bot to another community.
- Review hard-coded permission checks before using the bot in a different server.
- Avoid running multiple instances against the same JSON data files.

Recommended `.gitignore`:

```gitignore
.env
.venv/
__pycache__/
*.py[cod]
```

## License

No license is currently provided. Please contact the repository owner for permission before reusing or redistributing this project.

---

**Built for GTA Roleplay communities.**
