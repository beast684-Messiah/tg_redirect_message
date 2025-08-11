## MYT_TG — Telegram Auto Forwarder

Forward new messages from one or more source channels/groups to a destination peer (your friend, yourself, or any dialog). Supports text, links, documents (e.g., PDF), photos, and albums. Works with your user account via MTProto, no bot is required.

### Features

- Listen to multiple source channels/groups
- Forward to a single destination peer
- Forward mode (preserve “Forwarded from”) or Copy mode (send as new)
- Skips your own outgoing messages (configurable)
- Safe fallbacks for protected sources:
  - Extract and resend URLs when forwarding/copying is disallowed
  - Optionally re-upload PDFs (application/pdf)
- String session support (no local DB files)

### Repository Structure

```
MYT_TG/
├── .env.example              # Environment template (no secrets)
├── .gitignore                # Ignores .env, session files, logs, etc.
├── LICENSE                   # MIT License
├── README.md                 # This document
├── requirements.txt          # Python dependencies
├── scripts/
│   ├── install.sh            # Create venv and install deps
│   ├── login.py              # First-time login, prints SESSION_STRING
│   ├── manage.sh             # start/stop/status/logs/cleanup-session
│   ├── resolve.py            # Resolve @username/t.me to IDs; list dialogs
│   └── run.sh                # Foreground runner (module mode)
└── src/
    ├── __init__.py
    ├── config.py             # .env loader and config parsing
    ├── forwarder.py          # Forward/copy logic and protected fallbacks
    └── main.py               # App entrypoint
```

### What you need (prepare yourself; do not commit secrets)

- API_ID / API_HASH: obtain from `https://my.telegram.org` → API Development Tools
- PHONE_NUMBER: your Telegram phone number (for first login only)
- SESSION_STRING (recommended): printed by `scripts/login.py` after first login
- SOURCE_CHATS: `@username`, `t.me/...`, or numeric ID (e.g., `-100xxxxxxxxxxxx`)
- DESTINATION_PEER: `@username` or numeric ID

No sensitive data is tracked:

- `.env` is git-ignored; keep your secrets only in your local `.env`
- Commit only `.env.example` and code

### Quick Start

1. Install deps

```bash
bash scripts/install.sh
```

2. Prepare environment

```bash
cp .env.example .env
# Fill API_ID, API_HASH, DESTINATION_PEER, SOURCE_CHATS, etc.
```

3. First login and get string session (no local DB files recommended)

```bash
source .venv/bin/activate
python scripts/login.py
# Copy the printed string into your .env as:
# SESSION_STRING=...  (then you can ignore on-disk session files)
```

### Run (foreground)

```bash
source .venv/bin/activate
python -m src.main
# Ctrl+C to stop
```

### Run (background) — single-instance manager

- Start/Status/Logs/Stop

```bash
bash scripts/manage.sh start
bash scripts/manage.sh status
bash scripts/manage.sh logs
bash scripts/manage.sh stop
```

- As per your main steps example (absolute path):

```bash
bash /Users/ringocheung/Desktop/Coding_Projects/MYT_TG/scripts/manage.sh stop
bash /Users/ringocheung/Desktop/Coding_Projects/MYT_TG/scripts/manage.sh start
```

- Logs location

```bash
/Users/ringocheung/Desktop/Coding_Projects/MYT_TG/logs/run.out
# or
tail -f /Users/ringocheung/Desktop/Coding_Projects/MYT_TG/logs/run.out
```

### Configuration (.env)

- SESSION_STRING: preferred; avoids any local DB .session files
- SESSION_NAME: fallback on-disk session filename (if SESSION_STRING is empty)
- SOURCE_CHATS: comma-separated list of `@username`, `t.me/...`, or numeric IDs
- DESTINATION_PEER: `@username` or numeric ID
- FORWARD_MODE: `forward` or `copy`
- SKIP_OWN_MESSAGES: `true/false`
- ALLOW_URLS_FROM_PROTECTED: `true/false` (send URLs when protected)
- ALLOW_MEDIA_REUPLOAD: `true/false` (attempt to re-upload PDFs)
- LOG_LEVEL: `DEBUG/INFO/WARNING/ERROR`

### Getting IDs and usernames

- Resolve any username or link

```bash
python scripts/resolve.py --peer @some_channel
python scripts/resolve.py --peer https://t.me/some_user
```

- List recent dialogs (first ~200)

```bash
python scripts/resolve.py --list
```

### Notes and Troubleshooting

- Protected sources: if forward/copy is disallowed, the app will send text + extracted URLs, and optionally re-upload PDFs.
- Channel IDs: if you have short negative IDs like `-2583434050`, the app normalizes them to `-100...` form. Using `@username` is the most reliable.
- “database is locked”: use `SESSION_STRING` to avoid local DB entirely. If you still use on-disk sessions, never run multiple instances; use `scripts/manage.sh stop` and `scripts/manage.sh cleanup-session`.
- Make sure your account has joined the source channels/groups and has met the destination peer (at least one chat message) so the dialog exists.

### License

MIT
