"""Одноразовый вход в Telegram-аккаунт для Telethon.

Запрашивает код по SMS (force_sms), поддерживает повторный ввод кода
и пароль двухфакторной аутентификации. Создаёт файл сессии tg_user.session,
после чего app.py запускается уже без запроса телефона и кода.
"""

import asyncio
import getpass
import re

from telethon import TelegramClient
from telethon.errors import (
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    SessionPasswordNeededError,
)

from channel_finder.config import settings

API_ID = settings.api_id
API_HASH = settings.api_hash
# Use the same absolute session path as app.py, even if login.py is launched
# from another working directory.
SESSION_NAME = settings.session_name

CODE_TYPES = {
    "SentCodeTypeSms": "SMS",
    "SentCodeTypeApp": "сообщение в приложении Telegram (служебный чат «Telegram»)",
    "SentCodeTypeCall": "телефонный звонок",
    "SentCodeTypeFlashCall": "флэш-звонок",
    "SentCodeTypeMissedCall": "пропущенный звонок",
    "SentCodeTypeEmailCode": "письмо на e-mail",
    "SentCodeTypeFragmentSms": "SMS",
}


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"[^\d]", "", raw)
    if raw.strip().startswith("00"):
        digits = digits[2:]
    return "+" + digits


def describe_code_type(sent) -> str:
    name = type(getattr(sent, "type", None)).__name__
    return CODE_TYPES.get(name, name)


async def main() -> None:
    if not API_ID or not API_HASH:
        raise SystemExit("В .env не заполнены API_ID/API_HASH.")

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)
    await client.connect()
    try:
        if await client.is_user_authorized():
            me = await client.get_me()
            print(f"Аккаунт уже авторизован: {me.first_name or ''} (@{me.username or 'без username'}).")
            return

        print("Введите номер телефона в международном формате, например +10000000000")
        phone = normalize_phone(input("Телефон: "))

        try:
            sent = await client.send_code_request(phone, force_sms=True)
        except FloodWaitError as exc:
            minutes = exc.seconds // 60
            print(
                f"Telegram временно запретил запрос кода: подождите примерно "
                f"{exc.seconds} сек ({minutes} мин) и запустите снова."
            )
            return
        except Exception as exc:
            print(f"Не удалось отправить код: {exc}")
            return

        print(f"Код отправлен. Способ доставки: {describe_code_type(sent)}.")

        for attempt in range(1, 4):
            code = input("Введите код: ").strip().replace(" ", "")
            try:
                await client.sign_in(phone=phone, code=code)
                break
            except SessionPasswordNeededError:
                password = getpass.getpass("Включена 2FA. Пароль Telegram: ")
                try:
                    await client.sign_in(password=password)
                except PasswordHashInvalidError:
                    print("Неверный пароль 2FA.")
                    return
                break
            except PhoneCodeInvalidError:
                print(f"Неверный код (попытка {attempt} из 3).")
                if attempt == 3:
                    return
            except PhoneCodeExpiredError:
                print("Код истёк. Запустите login.py снова, чтобы запросить новый.")
                return

        if await client.is_user_authorized():
            me = await client.get_me()
            print(f"Готово: вход выполнен как {me.first_name or ''} (@{me.username or 'без username'}).")
        else:
            print("Вход не завершён.")
    finally:
        await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
