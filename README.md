

# Dirty Sixtys — Discord Roleplay Assistant

A feature-rich Discord bot built with Python and discord.py, designed to support the daily operations of GTA Roleplay communities.

From recruitment management and warehouse inventory to interactive mini-games and community utilities, everything is integrated into one Discord bot.

\<p align="center">   \<a href="[https://discord.gg/mRwwJAFc8U](https://discord.gg/mRwwJAFc8U)">     \<strong>Join Our Discord Community\</strong>   \</a> \</p>

## Features

| Module                  | Description                                                                               |
| ----------------------- | ----------------------------------------------------------------------------------------- |
| 🎫 Recruitment System   | Interactive recruitment panel, six-question roleplay quiz, and automated ticket creation. |
| 📦 Warehouse Management | Inventory management with deposit, withdraw, item and category controls.                  |
| 🥊 Street Fight         | Interactive 1v1 fighting mini-game with punch, block, and dodge mechanics.                |
| 📝 Message Logger       | Automatically records edited and deleted messages.                                        |
| 🌐 Social Hub           | Interactive community social media links and customization panel.                         |
| 🎨 Embed Builder        | Create, preview, and publish custom Discord embeds.                                       |
| 📖 Help Menu            | Interactive guide to available bot features and commands.                                 |
| 🤖 Bot Presence         | Custom bot activity and support information.                                              |
| 🛠️ Admin Utilities     | Restricted server management commands.                                                    |

## Tech Stack

- Python
- discord.py 2.7.1
- python-dotenv
- JSON-based data storage

## Installation

### Requirements

- Python 3.10+
- Discord Bot Application
- Discord Server with appropriate bot permissions

### 1. Clone the Repository

\`\`\`bash
git clone [https://github.com/RAJAIBLISZ69/bot-discord-asistance-roleplay.git](https://github.com/RAJAIBLISZ69/bot-discord-asistance-roleplay.git)

cd bot-discord-asistance-roleplay
\`\`\`

### 2. Create Virtual Environment

Linux / macOS:

\`\`\`bash
python3 -m venv .venv
source .venv/bin/activate
\`\`\`

Windows:

\`\`\`powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
\`\`\`

### 3. Install Dependencies

\`\`\`bash
python -m pip install -r requirements.txt
\`\`\`

### 4. Configure Environment Variables

Create a `.env` file in the root directory.

\`\`\`env
DISCORD_TOKEN=your_bot_token

LOG_CHANNEL_ID=your_log_channel_id

STAFF_ROLE_ID=your_staff_role_id
STAFF_ROLE_ID_2=your_second_staff_role_id
STAFF_ROLE_ID_3=your_support_role_id

APPROACH_CATEGORY_ID=your_ticket_category_id
CATEGORY_ID_2=your_secondary_category_id

ALLOWED_ROLE_ID=your_allowed_role_id
\`\`\`

Replace the placeholder values with your own Discord server IDs.

**Important:** Some modules currently contain hard-coded Discord role, channel, and user IDs. Review and update these values before deploying the bot to another server.

### 5. Configure Discord Intents

Enable the following privileged gateway intents in the Discord Developer Portal:

- Server Members Intent
- Message Content Intent

Make sure the bot has the permissions required by the features you intend to use.

### 6. Start the Bot

\`\`\`bash
python main.py
\`\`\`

## Project Structure

\`\`\`text
bot-discord-asistance-roleplay/
├── assets/
│   └── dirty-sixtys-logo.webp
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
├── main.py
├── requirements.txt
├── config.json
├── fight_data.json
├── passed_users.json
├── social_hub.json
├── warehouse_data.json
├── .env
├── .gitignore
└── LICENSE
\`\`\`

## Data Storage

The bot uses JSON files for persistent local storage.

| File                  | Purpose                                     |
| --------------------- | ------------------------------------------- |
| `fight_data.json`     | Player statistics and fighting records.     |
| `passed_users.json`   | Recruitment quiz pass records.              |
| `social_hub.json`     | Social Hub configuration and links.         |
| `warehouse_data.json` | Warehouse inventory and message references. |
| `config.json`         | Message logger configuration.               |

## Security

- Never expose your Discord bot token.
- Keep your `.env` file private.
- Replace server-specific IDs before deployment.
- Review permission restrictions before using the bot in another community.
- Back up JSON data files regularly.

## Community

Want to connect with the community or learn more about Dirty Sixtys?

**Discord:** [https://discord.gg/mRwwJAFc8U](https://discord.gg/mRwwJAFc8U)

## License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

\<p align="center">   \<strong>DIRTY SIXTYS\</strong>\<br>   Built for the community. Driven by roleplay. \</p>
