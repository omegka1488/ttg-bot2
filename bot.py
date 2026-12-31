# monitor_jz1ured.py
# Полный детектор сеансов @jz1ured по was_online / Online.
# Запуск: python monitor_jz1ured.py

import asyncio
import time
from telethon import TelegramClient
from telethon.tl.types import (
    UserStatusOnline,
    UserStatusOffline,
    UserStatusRecently,
    UserStatusEmpty,
)
from aiogram import Bot

# ================== ПАРАМЕТРЫ СИНТЕЗА ==================
API_ID = 9011464
API_HASH = "1bd8c1b908500677102bd5fb8cdf2be4"
SESSION_NAME = "monitor_session"
TARGET = "jz1ured"
BOT_TOKEN = "9298983345:AAEdThLlG8zo613fKQf1tj-5pgoyJDJkyn8"
ADMIN_ID = 8970159382
POLL = 5  # секунд между опросами
# =======================================================

bot = Bot(token=BOT_TOKEN)
client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

state = {
    "last_was_online": None,
    "online": False,
    "online_since": None,
    "warned_hidden": False,
}


def fmt(ts) -> str:
    return time.strftime("%d.%m.%Y %H:%M:%S", time.localtime(ts))


async def notify(text: str):
    try:
        await bot.send_message(ADMIN_ID, text)
    except Exception as e:
        print(f"[notify error] {e}")


async def check():
    user = await client.get_entity(TARGET)
    st = user.status

    # --- Он сейчас в сети ---
    if isinstance(st, UserStatusOnline):
        if not state["online"]:
            state["online"] = True
            state["online_since"] = time.time()
            state["warned_hidden"] = False
            await notify(
                f"@{TARGET} В СЕТИ. Начало сеанса: {fmt(state['online_since'])}"
            )
        return

    # --- Он вышел, известна метка was_online ---
    if isinstance(st, UserStatusOffline):
        was = st.was_online

        if state["online"]:
            state["online"] = False
            started = state["online_since"] or was
            dur = max(0, int(was - started))
            await notify(
                f"@{TARGET} ВЫШЕЛ. Был в сети с {fmt(started)} до {fmt(was)} "
                f"({dur} с)."
            )
            state["last_was_online"] = was
            return

        if state["last_was_online"] is None:
            state["last_was_online"] = was
            await notify(
                f"@{TARGET}: старт слежения. Последний выход: {fmt(was)}."
            )
            return

        if was != state["last_was_online"]:
            state["last_was_online"] = was
            await notify(
                f"@{TARGET}: зафиксирован новый сеанс. Вышел: {fmt(was)}."
            )
        return

    # --- Статус скрыт: «был недавно» ---
    if isinstance(st, UserStatusRecently):
        if not state["warned_hidden"]:
            state["warned_hidden"] = True
            await notify(
                f"@{TARGET}: статус «был недавно» — точное время скрыто "
                f"приватностью. Ловлю только момент Online."
            )
        return

    # --- Статус пуст / скрыт полностью ---
    if isinstance(st, UserStatusEmpty):
        if not state["warned_hidden"]:
            state["warned_hidden"] = True
            await notify(
                f"@{TARGET}: статус полностью скрыт (UserStatusEmpty). "
                f"Точное время недоступно."
            )
        return


async def main():
    await client.start()
    await notify(f"Детектор сеансов @{TARGET} запущен. Цикл: {POLL} с.")
    while True:
        try:
            await check()
        except Exception as e:
            await notify(f"Ошибка слежения за @{TARGET}: {e}")
        await asyncio.sleep(POLL)


if __name__ == "__main__":
    asyncio.run(main())
