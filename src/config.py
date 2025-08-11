from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import List, Union, Optional

from dotenv import load_dotenv


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


def _normalize_chat_token(token: str) -> str:
    token = token.strip()
    token = token.replace("https://", "").replace("http://", "")
    token = re.sub(r"^t\.me/", "", token)
    token = token.lstrip("@")
    return token


def _strip_inline_comment(value: str) -> str:
    # Remove inline comments starting with '#'
    # Only keep content before the first '#'
    if "#" in value:
        value = value.split("#", 1)[0]
    return value.strip()


def _parse_peers(raw: str | None) -> List[Union[int, str]]:
    if not raw:
        return []
    raw = _strip_inline_comment(raw)
    parts = [p for p in (x.strip() for x in raw.split(",")) if p]
    results: List[Union[int, str]] = []
    for p in parts:
        p = _strip_inline_comment(p)
        p = _normalize_chat_token(p)
        if re.fullmatch(r"-?\d+", p):
            try:
                results.append(int(p))
                continue
            except ValueError:
                pass
        results.append(p)
    return results


@dataclass
class AppConfig:
    api_id: int
    api_hash: str
    phone_number: str
    session_name: str
    session_string: Optional[str]
    source_chats: List[Union[int, str]]
    destination_peer: Union[int, str]
    forward_mode: str  # 'forward' or 'copy'
    skip_own_messages: bool
    log_level: str
    allow_urls_from_protected: bool
    allow_media_reupload: bool


def load_config() -> AppConfig:
    load_dotenv()

    api_id = int(os.environ["API_ID"])  # fail fast
    api_hash = os.environ["API_HASH"]
    phone_number = os.environ.get("PHONE_NUMBER", "")
    session_name = os.environ.get("SESSION_NAME", "myt_tg")
    session_string = os.environ.get("SESSION_STRING") or None

    source_chats = _parse_peers(os.environ.get("SOURCE_CHATS"))
    dest_raw = os.environ.get("DESTINATION_PEER")
    if not dest_raw:
        raise RuntimeError("DESTINATION_PEER must be set in .env")

    dest_tokens = _parse_peers(dest_raw)
    if not dest_tokens:
        raise RuntimeError("DESTINATION_PEER is empty after parsing")
    destination_peer = dest_tokens[0]

    forward_mode = os.environ.get("FORWARD_MODE", "forward").strip().lower()
    if forward_mode not in {"forward", "copy"}:
        raise RuntimeError("FORWARD_MODE must be 'forward' or 'copy'")

    skip_own = _parse_bool(os.environ.get("SKIP_OWN_MESSAGES"), True)

    log_level = os.environ.get("LOG_LEVEL", "INFO").upper()

    allow_urls_from_protected = _parse_bool(os.environ.get("ALLOW_URLS_FROM_PROTECTED"), True)
    allow_media_reupload = _parse_bool(os.environ.get("ALLOW_MEDIA_REUPLOAD"), True)

    return AppConfig(
        api_id=api_id,
        api_hash=api_hash,
        phone_number=phone_number,
        session_name=session_name,
        session_string=session_string,
        source_chats=source_chats,
        destination_peer=destination_peer,
        forward_mode=forward_mode,
        skip_own_messages=skip_own,
        log_level=log_level,
        allow_urls_from_protected=allow_urls_from_protected,
        allow_media_reupload=allow_media_reupload,
    ) 