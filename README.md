# Dirty Sixtys — Discord Roleplay Assistant

<p align="center">
  <img src="assets/logo/ds-removebg-preview.png" alt="Dirty Sixtys Logo" width="220">
</p>

A Python-powered Discord bot built to support the day-to-day operations of GTA Roleplay communities.

Dirty Sixtys brings recruitment workflows, warehouse inventory, community tools, moderation utilities, and interactive roleplay activities together in one Discord bot.

<p align="center">
  <a href="https://discord.gg/mRwwJAFc8U"><strong>Join the Dirty Sixtys Discord Community</strong></a>
</p>

---

## Features

| Feature | Description |
| --- | --- |
| 🎫 Recruitment & Approach Tickets | Interactive recruitment panel, roleplay quiz, and ticket workflow. |
| 📦 Warehouse Management | Manage inventory with deposit, withdrawal, item, and category controls. |
| 🥊 Street Fight | Interactive 1v1 mini-game with punch, block, and dodge mechanics. |
| 📝 Message Logger | Record message edits and deletions for server moderation. |
| 🌐 Social Hub | Share and manage community social links through interactive panels. |
| 🎨 Embed Builder | Create and publish custom Discord embeds. |
| 📖 Help Menu | Interactive guide to the bot's available features and commands. |
| 🤖 Bot Presence | Configure the bot's activity and support information. |
| 🛠️ Admin Utilities | Server utility commands with permission restrictions. |

## Tech Stack

- **Language:** Python
- **Discord library:** discord.py 2.7.1
- **Configuration:** python-dotenv
- **Data storage:** Local JSON files

## Requirements

- Python 3.10 or newer
- A Discord application and bot token
- A Discord server where you have permission to add and configure bots

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/RAJAIBLISZ69/bot-discord-asistance-roleplay.git
cd bot-discord-asistance-roleplay
```

### 2. Create and activate a virtual environment

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell)**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the repository root:

```env
DISCORD_TOKEN=your_bot_token

LOG_CHANNEL_ID=your_log_channel_id

STAFF_ROLE_ID=your_staff_role_id
STAFF_ROLE_ID_2=your_second_staff_role_id
STAFF_ROLE_ID_3=your_support_role_id

APPROACH_CATEGORY_ID=your_ticket_category_id
CATEGORY_ID_2=your_secondary_category_id

ALLOWED_ROLE_ID=your_allowed_role_id
```

Replace every placeholder with the corresponding ID from your Discord server.

> **Important:** Some modules may still contain server-specific role, channel, or user IDs directly in the source code. Review those values before deploying the bot to a different server.

### 5. Enable Discord privileged intents

In the [Discord Developer Portal](https://discord.com/developers/applications), open your application and enable the privileged intents required by the bot:

- **Server Members Intent**
- **Message Content Intent**

Also make sure the bot has the server permissions needed for the features you plan to use.

### 6. Run the bot

```bash
python main.py
```

## Project Structure

```text
bot-discord-asistance-roleplay/
├── assets/
│   └── logo/
│       └── ds-removebg-preview.png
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
├── config.json
├── fight_data.json
├── LICENSE
├── main.py
├── passed_users.json
├── README.md
├── requirements.txt
├── social_hub.json
└── warehouse_data.json
```

## Data Files

The bot stores several kinds of persistent data in local JSON files:

| File | Purpose |
| --- | --- |
| `config.json` | Configuration used by the message logger. |
| `fight_data.json` | Street Fight player statistics and records. |
| `passed_users.json` | Recruitment quiz pass records. |
| `social_hub.json` | Social Hub configuration and links. |
| `warehouse_data.json` | Warehouse inventory data and related message references. |

Keep backups of these files if you need to preserve server data. Do not commit private server data or secrets.

## Security Notes

- **Never commit your Discord bot token.** Keep it in `.env`.
- Do not share your `.env` file or publish credentials in issues, screenshots, or logs.
- Replace server-specific IDs before using the bot in another community.
- Review role checks and command permissions before inviting the bot to a server.
- Back up JSON data files before making changes or deploying updates.

## Community

Questions, feedback, or want to connect with the community?

**[Join the Dirty Sixtys Discord server](https://discord.gg/mRwwJAFc8U)**

## License

This project is licensed under the **MIT License**. See [LICENSE](LICENSE) for details.

<p align="center">
  <img src="assets/ds.jpeg" alt="Dirty Sixtys" width="320">
</p>

---

<p align="center">
  <strong>DIRTY SIXTYS</strong><br>
  Built for the community. Driven by roleplay.
</p>
