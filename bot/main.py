import asyncio
import logging
import os

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage

from database import init_db
from handlers import admin, apk_list, video_list, post_list, start

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    bot_token = os.environ.get("BOT_TOKEN")
    if not bot_token:
        raise ValueError("BOT_TOKEN muhit o'zgaruvchisi topilmadi!")

    init_db()
    logger.info("Ma'lumotlar bazasi tayyor.")

    bot = Bot(token=bot_token)
    dp = Dispatcher(storage=MemoryStorage())

    # Tartib muhim: admin → apk_list → video_list → post_list → start
    dp.include_router(admin.router)
    dp.include_router(apk_list.router)
    dp.include_router(video_list.router)
    dp.include_router(post_list.router)
    dp.include_router(start.router)

    logger.info("Bot ishga tushmoqda...")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
