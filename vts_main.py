import asyncio
import sys
import os
from loguru import logger
from qasync import QEventLoop
from PyQt6.QtWidgets import QApplication

from core.constants import LOG_FILE_PATH, LOG_ROTATION, LOG_RETENTION, LOG_LEVEL, UI_START_CLICKED, UI_STOP_CLICKED, UI_LANGUAGE_CHANGED, UI_RECOGNITION_MODE_CHANGED
from core.event_bus import EventBus
from core.config_loader import ConfigManager
from core.application_core import ApplicationCore
from ui.app_ui import AppUI

def setup_logging():
    """Configures the logger."""
    if not os.path.exists("logs"):
        os.mkdir("logs")
    logger.add(
        LOG_FILE_PATH,
        rotation=LOG_ROTATION,
        retention=LOG_RETENTION,
        level=LOG_LEVEL,
        backtrace=True,
        diagnose=True,
    )

def main():
    setup_logging()

    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

    app = QApplication.instance() or QApplication(sys.argv)
    loop = QEventLoop(app)
    asyncio.set_event_loop(loop)

    # --- Create main components ---
    event_bus = EventBus()
    config_manager = ConfigManager()

    app_core = ApplicationCore(config_manager, event_bus)
    app_ui = AppUI(event_bus, config_manager.translations)

    async def ui_event_handler():
        start_queue = await event_bus.subscribe(UI_START_CLICKED)
        stop_queue = await event_bus.subscribe(UI_STOP_CLICKED)
        language_queue = await event_bus.subscribe(UI_LANGUAGE_CHANGED)
        mode_queue = await event_bus.subscribe(UI_RECOGNITION_MODE_CHANGED)

        while True:
            start_task = asyncio.create_task(start_queue.get())
            stop_task = asyncio.create_task(stop_queue.get())
            language_task = asyncio.create_task(language_queue.get())
            mode_task = asyncio.create_task(mode_queue.get())

            done, pending = await asyncio.wait(
                {start_task, stop_task, language_task, mode_task},
                return_when=asyncio.FIRST_COMPLETED
            )

            for task in pending:
                task.cancel()

            if start_task in done:
                await app_core.start()
            elif stop_task in done:
                await app_core.stop()
            elif language_task in done:
                event = await language_task
                app_core.set_language(event.payload.get("language"))
            elif mode_task in done:
                event = await mode_task
                app_core.set_recognition_mode(event.payload.get("mode"))


    # --- Start the application ---
    ui_event_task = asyncio.create_task(ui_event_handler())

    try:
        with loop:
            loop.run_forever()
    except KeyboardInterrupt:
        logger.info("Program terminated by user.")
    finally:
        ui_event_task.cancel()
        # Cleanly shutdown asyncio loop
        tasks = asyncio.all_tasks(loop=loop)
        for task in tasks:
            task.cancel()
        group = asyncio.gather(*tasks, return_exceptions=True)
        loop.run_until_complete(group)
        loop.close()


if __name__ == "__main__":
    main()