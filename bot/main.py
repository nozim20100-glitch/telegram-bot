import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from handlers import start

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot_token = os.environ.get("BOT_TOKEN")
    if not bot_token:
        raise ValueError("BOT_TOKEN muhit o'zgaruvchisi topilmadi!")

    bot = Bot(token=bot_token)
    dp = Dispatcher()

    # Handlerlarni ro'yxatdan o'tkazish
    dp.include_router(start.router)

    logger.info("Bot ishga tushmoqda...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
