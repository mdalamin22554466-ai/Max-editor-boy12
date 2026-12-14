import asyncio
import importlib
import logging
import os

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.types import BotCommand, ErrorEvent

from config import config
from admin import admin_log


MODULES = (
    "moderation", "service", "publisher", "autopost", "footer", "panel", "welcome", "tools",
    "catalog", "feedback", "about", "faq", "ai",
)


async def start_web_server():
    # কিছু হোস্টিং Web Service-এর জন্য HTTP port চায়; এটি ২৪/৭ uptime নিশ্চিত করে না।
    app = web.Application()
    app.router.add_get("/", lambda request: web.Response(text="OK"))
    app.router.add_get("/health", lambda request: web.Response(text="OK"))
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", int(os.getenv("PORT") or 10000)).start()
    return runner


async def supervise(name: str, job, bot: Bot):
    """ব্যাকগ্রাউন্ড কাজ কোনো কারণে থেমে গেলে লগ করে আবার চালু করে।"""
    while True:
        try:
            await job(bot)
            return
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logging.exception("ব্যাকগ্রাউন্ড কাজ থেমে গেছে: %s", name)
            await admin_log(bot, f"⚠️ {name}: {type(e).__name__}: {e}\n৩০ সেকেন্ড পর আবার চালু হবে।")
            await asyncio.sleep(30)


async def main():
    logging.basicConfig(level=logging.INFO)
    runner = await start_web_server()
    bot, dp = Bot(config.bot_token), Dispatcher()
    modules = [importlib.import_module(name) for name in MODULES]
    modules.sort(key=lambda m: getattr(m, "PRIORITY", 50))
    tasks = []
    for module in modules:
        dp.include_router(module.router)
        if hasattr(module, "background"):  # ঐচ্ছিক ব্যাকগ্রাউন্ড কাজ
            tasks.append(asyncio.create_task(supervise(module.__name__, module.background, bot)))

    @dp.errors()
    async def on_error(event: ErrorEvent):
        logging.error("হ্যান্ডলার ত্রুটি", exc_info=event.exception)
        await admin_log(bot, f"⚠️ ত্রুটি: {type(event.exception).__name__}: {event.exception}")

    try:
        me = await bot.get_me()  # টোকেন ভুল হলে এখানেই পরিষ্কার ত্রুটি
        logging.info("বট চালু: @%s", me.username)
        await bot.delete_webhook(drop_pending_updates=False)  # আগে ওয়েবহুক থাকলে পোলিং আটকায়
        await bot.set_my_commands([BotCommand(command=c, description=d) for c, d in (
            ("start", "মেনু"), ("search", "কন্টেন্ট খুঁজুন"), ("feedback", "মতামত পাঠান"),
            ("ask", "এআইকে প্রশ্ন"), ("faq", "প্রশ্নোত্তর"), ("rules", "নিয়ম"),
            ("about", "বট সম্পর্কে"), ("myid", "আমার আইডি"))])
        await admin_log(bot, f"✅ বট চালু হয়েছে (@{me.username})। মেনু: /panel · পরীক্ষা: /check")
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        for task in tasks:
            task.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
