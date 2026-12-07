import os
import logging
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from handlers import router
from db import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)

load_dotenv()


async def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token or token == "paste_your_token_here":
        logger.error("BOT_TOKEN is missing. Copy .env.example to .env and paste your token.")
        raise SystemExit(1)

    init_db()

    bot = Bot(
        token=token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)

    logger.info("MeghaPips bot starting")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("MeghaPips bot stopped")


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
