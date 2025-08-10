from __future__ import annotations

import asyncio
import logging
from typing import Iterable, Union, List

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError
from telethon.tl.types import Message


class MessageForwarder:
    def __init__(
        self,
        client: TelegramClient,
        source_chats: Iterable[Union[int, str]],
        destination_peer: Union[int, str],
        forward_mode: str = "forward",
        skip_own_messages: bool = True,
    ) -> None:
        self.client = client
        self.source_chats: List[Union[int, str]] = list(source_chats)
        self.destination_peer = destination_peer
        self.forward_mode = forward_mode
        self.skip_own_messages = skip_own_messages

    def register(self) -> None:
        @self.client.on(events.NewMessage(chats=self.source_chats or None))
        async def handler(event: events.NewMessage.Event) -> None:  # type: ignore[no-redef]
            message: Message = event.message

            if self.skip_own_messages and message.out:
                return

            try:
                if self.forward_mode == "copy":
                    await self._copy_message(message)
                else:
                    await self._forward_message(message)
                logging.info(
                    "Forwarded message id=%s from chat=%s to %s",
                    message.id,
                    getattr(message.peer_id, "channel_id", getattr(message.peer_id, "chat_id", getattr(message.peer_id, "user_id", "?"))),
                    self.destination_peer,
                )
            except FloodWaitError as e:
                delay = int(getattr(e, "seconds", 5))
                logging.warning("FloodWait: sleeping %ss", delay)
                await asyncio.sleep(delay)
            except Exception as e:
                logging.exception("Failed to forward message: %s", e)

        @self.client.on(events.Album(chats=self.source_chats or None))
        async def album_handler(event: events.Album.Event) -> None:  # type: ignore[no-redef]
            if self.skip_own_messages and all(m.out for m in event.messages):
                return
            try:
                if self.forward_mode == "copy":
                    files = [m.media for m in event.messages if m.media]
                    caption = event.text or (event.messages[0].text or event.messages[0].message or "")
                    if files:
                        await self.client.send_file(
                            self.destination_peer,
                            file=files,
                            caption=caption,
                            link_preview=False,
                        )
                else:
                    await self.client.forward_messages(self.destination_peer, event.messages)
                logging.info(
                    "Forwarded album with %s items from chat=%s to %s",
                    len(event.messages),
                    getattr(event.original_update, "peer_id", "?"),
                    self.destination_peer,
                )
            except FloodWaitError as e:
                delay = int(getattr(e, "seconds", 5))
                logging.warning("FloodWait (album): sleeping %ss", delay)
                await asyncio.sleep(delay)
            except Exception as e:
                logging.exception("Failed to forward album: %s", e)

    async def _forward_message(self, message: Message) -> None:
        await self.client.forward_messages(self.destination_peer, message)

    async def _copy_message(self, message: Message) -> None:
        text = message.text or message.message or ""
        if message.document or message.photo or message.media:
            await self.client.send_file(
                self.destination_peer,
                file=message.media,
                caption=text,
                link_preview=False,
            )
        else:
            await self.client.send_message(
                self.destination_peer,
                message=text,
                link_preview=True,
            ) 