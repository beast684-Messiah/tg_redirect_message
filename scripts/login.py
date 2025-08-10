#!/usr/bin/env python3
import asyncio
import os
from pathlib import Path

from telethon import TelegramClient
from telethon.sessions import StringSession
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()

    api_id_str = os.getenv("API_ID")
    api_hash = os.getenv("API_HASH")
    phone = os.getenv("PHONE_NUMBER")
    session_name = os.getenv("SESSION_NAME", "myt_tg")
    twofa = os.getenv("TG_2FA_PASSWORD")

    if not api_id_str or not api_hash or not phone:
        raise SystemExit("Please set API_ID, API_HASH, PHONE_NUMBER in .env")

    api_id = int(api_id_str)

    session_dir = Path("session")
    session_dir.mkdir(exist_ok=True)
    session_path = session_dir / session_name

    async def login() -> None:
        async with TelegramClient(str(session_path), api_id, api_hash) as client:
            if not await client.is_user_authorized():
                await client.send_code_request(phone)
                code = input("Enter the login code you received in Telegram: ").strip()
                try:
                    if twofa:
                        await client.sign_in(phone=phone, code=code, password=twofa)
                    else:
                        await client.sign_in(phone=phone, code=code)
                except Exception as e:
                    raise SystemExit(f"Login failed: {e}")
            me = await client.get_me()
            print(f"Logged in as: {me.first_name} (id={me.id})")

            # Export string session
            s = StringSession.save(client.session)
            print("\nSESSION_STRING (copy and put into .env):\n")
            print(s)
            print("\nAdd to your .env as: SESSION_STRING=above_string\n")
            print(f"Session file (fallback) saved to: {session_path}")

    asyncio.run(login())


if __name__ == "__main__":
    main() 