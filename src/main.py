from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from telethon import TelegramClient

from .config import load_config
from .forwarder import MessageForwarder


async def async_main() -> None:
    cfg = load_config()

    # Prepare session path
    session_dir = Path("session")
    session_dir.mkdir(exist_ok=True)
    session_path = session_dir / cfg.session_name

    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(message)s",
    )

    async with TelegramClient(str(session_path), cfg.api_id, cfg.api_hash) as client:
        forwarder = MessageForwarder(
            client=client,
            source_chats=cfg.source_chats,
            destination_peer=cfg.destination_peer,
            forward_mode=cfg.forward_mode,
            skip_own_messages=cfg.skip_own_messages,
        )
        forwarder.register()

        who = await client.get_me()
        logging.info("Client started as %s (id=%s)", who.first_name, who.id)
        logging.info("Listening on %s -> %s", cfg.source_chats or "ALL_DIALOGS", cfg.destination_peer)

        await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(async_main()) 