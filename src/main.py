from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Union

from telethon import TelegramClient

from .config import load_config
from .forwarder import MessageForwarder


async def resolve_entity(client: TelegramClient, peer: Union[int, str]):
    try:
        entity = await client.get_entity(peer)
        return entity
    except Exception as e:
        logging.error("Failed to resolve peer '%s': %s", peer, e)
        raise


async def async_main() -> None:
    cfg = load_config()

    session_dir = Path("session")
    session_dir.mkdir(exist_ok=True)
    session_path = session_dir / cfg.session_name

    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(message)s",
    )

    async with TelegramClient(str(session_path), cfg.api_id, cfg.api_hash) as client:
        who = await client.get_me()
        logging.info("Client started as %s (id=%s)", who.first_name, who.id)

        # Resolve destination first
        dest_entity = await resolve_entity(client, cfg.destination_peer)
        logging.info("Destination resolved: id=%s username=%s", getattr(dest_entity, 'id', '?'), getattr(dest_entity, 'username', None))

        # Resolve sources (if provided)
        resolved_sources = []
        if cfg.source_chats:
            for src in cfg.source_chats:
                try:
                    ent = await resolve_entity(client, src)
                    resolved_sources.append(getattr(ent, 'id', src))
                except Exception:
                    logging.error("Skip invalid source: %s", src)
        else:
            logging.warning("SOURCE_CHATS is empty. Listening to ALL dialogs. Consider specifying explicit sources.")

        forwarder = MessageForwarder(
            client=client,
            source_chats=resolved_sources or cfg.source_chats,
            destination_peer=dest_entity,  # pass entity for robustness
            forward_mode=cfg.forward_mode,
            skip_own_messages=cfg.skip_own_messages,
        )
        forwarder.register()

        listening_on = resolved_sources or cfg.source_chats or "ALL_DIALOGS"
        logging.info("Listening on %s -> %s", listening_on, getattr(dest_entity, 'id', cfg.destination_peer))

        await client.run_until_disconnected()


if __name__ == "__main__":
    asyncio.run(async_main()) 