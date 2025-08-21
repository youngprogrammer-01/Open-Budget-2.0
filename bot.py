import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import Message
from aiogram.filters import Command
from main import router


TOKEN = "7490092414:AAG90uAMcuVc7BOU79G156yJ3mn8Wphofco"

bot = Bot(token=TOKEN)
dp = Dispatcher()
dp.include_router(router)




async def run_bot():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(run_bot())
