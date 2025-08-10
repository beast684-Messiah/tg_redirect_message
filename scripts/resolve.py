#!/usr/bin/env python3
import argparse
import asyncio
import os
import re
from pathlib import Path
from typing import Optional

from telethon import TelegramClient
from telethon.tl.functions.users import GetFullUserRequest
from telethon.tl.types import User, Channel, Chat
from dotenv import load_dotenv


def normalize_peer(peer: str) -> str:
    peer = peer.strip()
    peer = peer.replace("https://", "").replace("http://", "")
    peer = re.sub(r"^t\.me/", "", peer)
    peer = peer.lstrip("@")
    return peer


async def run(args: argparse.Namespace) -> None:
    load_dotenv()

    api_id = int(os.environ["API_ID"])  # fail fast if not set
    api_hash = os.environ["API_HASH"]
    session_name = os.getenv("SESSION_NAME", "myt_tg")

    session_dir = Path("session")
    session_dir.mkdir(exist_ok=True)
    session_path = session_dir / session_name

    async with TelegramClient(str(session_path), api_id, api_hash) as client:
        if args.list:
            dialogs = await client.get_dialogs(limit=200)
            for d in dialogs:
                ent = d.entity
                name = getattr(ent, "title", None) or getattr(ent, "first_name", "?")
                print(f"{name:<40} id={ent.id} username={getattr(ent, 'username', None)}")
            return

        if args.peer:
            peer = normalize_peer(args.peer)
            try:
                entity = await client.get_entity(peer)
            except Exception as e:
                print(f"Failed to resolve peer '{args.peer}': {e}")
                return

            if isinstance(entity, User):
                print(f"User: id={entity.id} username={entity.username} first_name={entity.first_name}")
            elif isinstance(entity, (Channel, Chat)):
                title = getattr(entity, "title", None)
                print(f"Chat: id={entity.id} title={title} username={getattr(entity, 'username', None)}")
            else:
                print(f"Resolved entity id={entity.id}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Resolve Telegram IDs or list dialogs")
    parser.add_argument("--peer", help="@username or t.me link or numeric id", default=None)
    parser.add_argument("--list", help="List recent dialogs", action="store_true")
    args = parser.parse_args()

    if not args.peer and not args.list:
        parser.print_help()
        return

    asyncio.run(run(args))


if __name__ == "__main__":
    main() 