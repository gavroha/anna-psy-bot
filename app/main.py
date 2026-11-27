import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiohttp import ClientSession, web

from handlers import router

log = logging.getLogger(__name__)


def load_env() -> None:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


async def start_health_server() -> web.AppRunner:
    port = int(os.environ.get("PORT", "8080"))

    async def healthz(request: web.Request) -> web.Response:
        return web.Response(text="ok")

    app = web.Application()
    app.router.add_get("/", healthz)
    app.router.add_get("/healthz", healthz)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", port).start()
    log.info("health server on :%d", port)
    return runner


async def keep_awake(url: str) -> None:
    while True:
        await asyncio.sleep(600)
        try:
            async with ClientSession() as session:
                async with session.get(url, timeout=30):
                    pass
        except Exception:
            log.warning("keep-awake ping failed", exc_info=True)


async def main() -> None:
    load_env()
    bot = Bot(
        token=os.environ["BOT_TOKEN"],
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    runner = None
    tasks = [dp.start_polling(bot)]
    if os.environ.get("PORT"):
        runner = await start_health_server()
    public_url = os.environ.get("RENDER_EXTERNAL_URL")
    if public_url:
        tasks.append(keep_awake(f"{public_url}/healthz"))
    try:
        await asyncio.gather(*tasks)
    finally:
        if runner:
            await runner.cleanup()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        pass
