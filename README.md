# Momo

Random Discord bot, just for fun.

## Setup

1. `python -m venv .venv && source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. Create a `.env` file:

       DISCORD_TOKEN=your_token
       # Optional, defaults are in the code
       BIRTHDAY_CHANNEL_ID=1236356278184448030
       ALLOWED_CHANNEL_IDS=1295483149169459311,1236356278184448030,1236385552698183854

4. `python bot.py` (run it under systemd or Docker with automatic restart in production)

## Features

- Daily birthday message at 07:00 (Europe/Brussels). Members register with `!anniv JJ/MM`.
- Greeting auto-responses and a twitch.tv ad filter in allowed channels.
- Honeypot auto-ban (`/set-honeypot-role`, `/remove-honeypot-role`, `/check-honeypot`).
- Admins and moderators: `!send <channel_id> <message>`, `!reload_responses`.
- Owner only: `!sync`, `!test_birthday_check [JJ/MM]`.

## Data

Runtime data lives in `data/` (gitignored): `birthdays.json` and `honeypot_config.json`. Back it up.