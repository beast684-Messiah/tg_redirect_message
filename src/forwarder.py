from __future__ import annotations

import asyncio
import logging
import re
from io import BytesIO
from typing import Iterable, Union, List, Tuple

from telethon import TelegramClient, events
from telethon.errors import FloodWaitError, RPCError
from telethon.tl.types import Message, MessageEntityTextUrl, MessageEntityUrl, Document


class MessageForwarder:
    def __init__(
        self,
        client: TelegramClient,
        source_chats: Iterable[Union[int, str]],
        destination_peer: Union[int, str],
        forward_mode: str = "forward",
        skip_own_messages: bool = True,
        allow_urls_from_protected: bool = True,
        allow_media_reupload: bool = True,
    ) -> None:
        self.client = client
        self.source_chats: List[Union[int, str]] = list(source_chats)
        self.destination_peer = destination_peer
        self.forward_mode = forward_mode
        self.skip_own_messages = skip_own_messages
        self.allow_urls_from_protected = allow_urls_from_protected
        self.allow_media_reupload = allow_media_reupload

    def register(self) -> None:
        @self.client.on(events.NewMessage(incoming=True, chats=self.source_chats or None))
        async def handler(event: events.NewMessage.Event) -> None:  # type: ignore[no-redef]
            message: Message = event.message

            if self.skip_own_messages and message.out:
                return

            logging.debug(
                "New message received id=%s chat=%s text_preview=%r",
                message.id,
                getattr(message.peer_id, "channel_id", getattr(message.peer_id, "chat_id", getattr(message.peer_id, "user_id", "?"))),
                (message.text or message.message or "")[0:80],
            )

            try:
                if self.forward_mode == "copy":
                    await self._copy_message(message)
                else:
                    try:
                        await self._forward_message(message)
                    except RPCError as e:
                        logging.warning("Forward failed (RPCError: %s). Fallback to copy.", e)
                        try:
                            await self._copy_message(message)
                        except RPCError as e2:
                            logging.warning("Copy failed (RPCError: %s). Trying protected fallbacks.", e2)
                            await self._protected_fallbacks(message)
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
            logging.debug(
                "New album received items=%s caption_preview=%r",
                len(event.messages),
                (event.text or (event.messages[0].text or event.messages[0].message or ""))[0:80],
            )
            try:
                if self.forward_mode == "copy":
                    files = [m.media for m in event.messages if m.media]
                    caption = event.text or (event.messages[0].text or event.messages[0].message or "")
                    if files:
                        try:
                            await self.client.send_file(
                                self.destination_peer,
                                file=files,
                                caption=caption,
                                link_preview=False,
                            )
                        except RPCError as e:
                            logging.warning("Copy album failed (RPCError: %s). Fallback to caption/links only.", e)
                            await self._send_text_and_links(caption, event.messages[0])
                else:
                    try:
                        await self.client.forward_messages(self.destination_peer, event.messages)
                    except RPCError as e:
                        logging.warning("Forward album failed (RPCError: %s). Fallback to caption/links only.", e)
                        caption = event.text or (event.messages[0].text or event.messages[0].message or "")
                        await self._send_text_and_links(caption, event.messages[0])
                logging.info(
                    "Forwarded album with %s items to %s",
                    len(event.messages),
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
            try:
                await self.client.send_file(
                    self.destination_peer,
                    file=message.media,
                    caption=text,
                    link_preview=False,
                )
            except RPCError as e:
                logging.warning("Copy media failed (RPCError: %s). Trying protected fallbacks.", e)
                await self._protected_fallbacks(message)
        else:
            await self.client.send_message(
                self.destination_peer,
                message=text,
                link_preview=True,
            )

    async def _protected_fallbacks(self, message: Message) -> None:
        """For protected sources: try to re-upload PDFs or send URLs/text only."""
        text = message.text or message.message or ""
        # 1) Optional: reupload PDF only
        if self.allow_media_reupload and isinstance(message.document, Document):
            mime = getattr(message.document, "mime_type", "") or ""
            if mime.lower() == "application/pdf":
                try:
                    data = await self.client.download_media(message, file=bytes)
                    if data:
                        bio = BytesIO(data)
                        bio.name = "document.pdf"
                        await self.client.send_file(self.destination_peer, file=bio, caption=text, link_preview=False)
                        return
                except Exception as e:
                    logging.warning("PDF reupload failed: %s", e)
        # 2) Send text + URLs if allowed
        await self._send_text_and_links(text, message)

    async def _send_text_and_links(self, text: str, message: Message) -> None:
        urls = self._extract_urls(message) if self.allow_urls_from_protected else []
        payload_parts = []
        if text:
            payload_parts.append(text)
        if urls:
            # avoid duplicating URLs already in text
            missing = [u for u in urls if (not text or u not in text)]
            if missing:
                payload_parts.append("\n\nLinks:\n" + "\n".join(missing))
        payload = "\n".join(p for p in payload_parts if p)
        if payload:
            await self.client.send_message(self.destination_peer, message=payload, link_preview=True)

    def _extract_urls(self, message: Message) -> List[str]:
        urls: List[str] = []
        # From entities
        if message.entities:
            for ent in message.entities:
                if isinstance(ent, MessageEntityUrl):
                    segment = (message.message or "")[ent.offset : ent.offset + ent.length]
                    if segment:
                        urls.append(segment)
                elif isinstance(ent, MessageEntityTextUrl):
                    if getattr(ent, "url", None):
                        urls.append(ent.url)
        # Regex fallback
        text = message.message or ""
        for m in re.findall(r"https?://\S+", text):
            urls.append(m)
        # Deduplicate preserve order
        seen = set()
        deduped = []
        for u in urls:
            if u not in seen:
                deduped.append(u)
                seen.add(u)
        return deduped 