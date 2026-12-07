import os
import asyncio
import time
from collections import defaultdict
from aiohttp import web
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# Берем данные из настроек Render (раздел Environment Variables)
API_ID = int(os.environ.get("API_ID"))
API_HASH = os.environ.get("API_HASH")
SESSION_STRING = os.environ.get("SESSION_STRING")

# Настройки таймеров
COOLDOWN_SECONDS = 3600  # 1 час (3600 секунд) между автоответами одному человеку
SPAM_WINDOW = 10         # Окно в 10 секунд для проверки на спам
SPAM_LIMIT = 4           # Сколько сообщений за 10 секунд считать спамом

# Тексты автоответов (можете отредактировать под себя)
WELCOME_TEXT = """Привет! ⭐️ Рад видеть в магазине звёзд. Скоро освобожусь и всё оформлю.

Чтобы всё прошло максимально быстро, напиши одним сообщением:
1. Сколько звёзд нужно
2. Кому отправляем (юзернейм через @)"""

SPAM_TEXT = """⛔️ Стоп, не спамь!
Из-за кучи сообщений подряд диалог улетает вниз, и я увижу его в последнюю очередь. За продолжение флуда придётся кинуть в бан. Напиши всё одним сообщением и просто подожди."""

# Временная память для хранения таймеров
last_reply_time = {}
spam_warned_time = {}
user_msg_timestamps = defaultdict(list)

# Инициализация клиента Telegram (маскировка под iPhone для защиты аккаунта США)
client = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH,
    device_model="iPhone 15 Pro",
    system_version="iOS 17.4",
    app_version="10.12"
)

# Обработчик всех входящих личных сообщений
@client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
async def handle_private_message(event):
    sender = await event.get_sender()
    
    # Игнорируем других ботов и системные уведомления Telegram (777000)
    if not sender or sender.bot or sender.id == 777000:
        return

    user_id = sender.id
    now = time.time()

    # 1. Записываем время сообщения и оставляем только те, что пришли за последние 10 секунд
    user_msg_timestamps[user_id].append(now)
    user_msg_timestamps[user_id] = [
        t for t in user_msg_timestamps[user_id] if now - t <= SPAM_WINDOW
    ]

    # 2. Проверка на спам (если прилетело 4 и более сообщений за 10 секунд)
    if len(user_msg_timestamps[user_id]) >= SPAM_LIMIT:
        if now - spam_warned_time.get(user_id, 0) >= COOLDOWN_SECONDS:
            spam_warned_time[user_id] = now
            last_reply_time[user_id] = now  # Сбрасываем общий таймер, чтобы после спама не шло приветствие
            await asyncio.sleep(1)          # Имитация задержки перед ответом живого человека
            await event.respond(SPAM_TEXT)
        return

    # 3. Обычный автоответ (срабатывает 1 раз в час на одного человека)
    if now - last_reply_time.get(user_id, 0) >= COOLDOWN_SECONDS:
        last_reply_time[user_id] = now
        await asyncio.sleep(1)
        await event.respond(WELCOME_TEXT)

# Мини-вебсервер, чтобы бесплатный хостинг Render не усыплял скрипт
async def health_check(request):
    return web.Response(text="Userbot is alive and running!")

async def start_web_server():
    app = web.Application()
    app.router.add_get("/", health_check)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

# Главная функция запуска
async def main():
    await start_web_server()
    await client.start()
    print("Юзербот успешно запущен и слушает личные сообщения!")
    await client.run_until_disconnected()

if __name__ == "__main__":
    asyncio.run(main())
