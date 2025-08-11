from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Union

from telethon import TelegramClient
from telethon.sessions import SQLiteSession, StringSession

from .config import load_config
from .forwarder import MessageForwarder


async def resolve_entity(client: TelegramClient, peer: Union[int, str]):
    try:
        entity = await client.get_entity(peer)
        return entity
    except Exception as e:
        logging.error("Failed to resolve peer '%s': %s", peer, e)
        raise


async def _run() -> None:
    cfg = load_config()

    session_dir = Path("session")
    session_dir.mkdir(exist_ok=True)
    session_path = session_dir / cfg.session_name

    logging.basicConfig(
        level=getattr(logging, cfg.log_level, logging.INFO),
        format="%(asctime)s %(levelname)s %(message)s",
    )

    # Pick session: prefer StringSession if provided, else SQLiteSession
    if cfg.session_string:
        session = StringSession(cfg.session_string)
    else:
        session = SQLiteSession(str(session_path))
        try:
            conn = session._conn  # type: ignore[attr-defined]
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=60000")
        except Exception as e:
            logging.debug("SQLite tuning skipped: %s", e)

    async with TelegramClient(session, cfg.api_id, cfg.api_hash) as client:
        who = await client.get_me()
        logging.info("Client started as %s (id=%s)", who.first_name, who.id)

        dest_entity = await resolve_entity(client, cfg.destination_peer)
        logging.info("Destination resolved: id=%s username=%s", getattr(dest_entity, 'id', '?'), getattr(dest_entity, 'username', None))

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
            destination_peer=dest_entity,
            forward_mode=cfg.forward_mode,
            skip_own_messages=cfg.skip_own_messages,
            allow_urls_from_protected=cfg.allow_urls_from_protected,
            allow_media_reupload=cfg.allow_media_reupload,
        )
        forwarder.register()

        listening_on = resolved_sources or cfg.source_chats or "ALL_DIALOGS"
        logging.info("Listening on %s -> %s", listening_on, getattr(dest_entity, 'id', cfg.destination_peer))

        await client.run_until_disconnected()


def main() -> None:
    try:
        asyncio.run(_run())
    except Exception as e:
        msg = str(e)
        if "database is locked" in msg:
            logging.error("Session SQLite locked. Likely another instance is running or previous crash left a journal file.")
            logging.error("Stop other instances (scripts/manage.sh stop) or cleanup journal (scripts/manage.sh cleanup-session) then restart.")
        raise


if __name__ == "__main__":
    main() 