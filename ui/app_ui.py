import asyncio
from typing import Any, Dict
from loguru import logger
from core.event_bus import Event, EventBus
from ui.main_window import MainWindow
from core.constants import (
    TOPIC_TRANSCRIPTION_RECEIVED,
    TOPIC_HOTKEY_TRIGGERED,
    TOPIC_VTS_STATUS_UPDATE,
    TOPIC_EMOTION_DETECTED,
    TOPIC_ASR_STATUS_UPDATE,
    TOPIC_ASR_READY,
    UI_START_CLICKED,
    UI_STOP_CLICKED,
    UI_LANGUAGE_CHANGED,
    UI_RECOGNITION_MODE_CHANGED,
    DEFAULT_LANGUAGE,
)

class AppUI:
    def __init__(self, event_bus: EventBus, translations: Dict[str, Any]):
        self.event_bus = event_bus
        self.translations = translations
        self.main_window = MainWindow(translations)
        self.current_language = DEFAULT_LANGUAGE

        self._connect_signals()
        self._subscribe_to_events()

        self.main_window.show()

    def _connect_signals(self):
        """Connects UI element signals to their corresponding handlers."""
        self.main_window.start_button.clicked.connect(self._on_start_clicked)
        self.main_window.stop_button.clicked.connect(self._on_stop_clicked)
        self.main_window.language_selector.currentTextChanged.connect(self._on_language_changed)
        self.main_window.mode_selector.currentTextChanged.connect(self._on_mode_changed)

    def _subscribe_to_events(self):
        """Subscribes to events from the application core."""
        asyncio.create_task(self._listen_for_events(TOPIC_TRANSCRIPTION_RECEIVED, self._handle_transcription_event))
        asyncio.create_task(self._listen_for_events(TOPIC_EMOTION_DETECTED, self._handle_emotion_event))
        asyncio.create_task(self._listen_for_events(TOPIC_HOTKEY_TRIGGERED, self._handle_hotkey_event))
        asyncio.create_task(self._listen_for_events(TOPIC_VTS_STATUS_UPDATE, self._handle_vts_status_event))
        asyncio.create_task(self._listen_for_events(TOPIC_ASR_STATUS_UPDATE, self._handle_asr_status_event))
        asyncio.create_task(self._listen_for_events(TOPIC_ASR_READY, self._handle_asr_ready_event))

    async def _listen_for_events(self, event_type: str, handler):
        queue = await self.event_bus.subscribe(event_type)
        while True:
            event = await queue.get()
            await handler(event)

    def _on_start_clicked(self):
        logger.info("--- UI: Start button clicked ---")
        self.main_window.set_status(app="Starting...")
        self.main_window.set_controls_enabled(False)
        asyncio.create_task(self.event_bus.publish(UI_START_CLICKED, None))

    def _on_stop_clicked(self):
        logger.info("--- UI: Stop button clicked ---")
        self.main_window.set_status(app="Stopping...")
        asyncio.create_task(self.event_bus.publish(UI_STOP_CLICKED, None))

    def _on_language_changed(self, language_code: str):
        logger.info(f"--- UI: Language set to {language_code} for next run ---")
        self.current_language = language_code
        self.main_window.retranslate_ui(language_code)
        event_payload = {"language": language_code}
        asyncio.create_task(self.event_bus.publish(UI_LANGUAGE_CHANGED, event_payload))

    def _on_mode_changed(self, mode: str):
        logger.info(f"--- UI: Recognition mode set to {mode} ---")
        event_payload = {"mode": mode}
        asyncio.create_task(self.event_bus.publish(UI_RECOGNITION_MODE_CHANGED, event_payload))

    async def _handle_transcription_event(self, event: Event):
        self.main_window.append_log(f"Heard: {event.payload}")

    async def _handle_emotion_event(self, event: Event):
        self.main_window.append_log(f"Detected Emotion: {event.payload}")

    async def _handle_hotkey_event(self, event: Event):
        self.main_window.append_log(f">>> Triggered: {event.payload}")

    async def _handle_vts_status_event(self, event: Event):
        self.main_window.set_status(vts=event.payload)

    async def _handle_asr_status_event(self, event: Event):
        self.main_window.set_status(asr=event.payload)

    async def _handle_asr_ready_event(self, event: Event):
        if event.payload.get("status") == "ready":
            self.main_window.set_status(app="Running")
        elif event.payload.get("status") == "stopped":
            self.main_window.set_status(app="Stopped", vts="Disconnected", asr="Idle")
            self.main_window.set_controls_enabled(True)
        elif "error" in event.payload:
            self.main_window.append_log(f"[ERROR] {event.payload['error']}")
            self.main_window.set_status(app="Error", asr="Error")
            self.main_window.set_controls_enabled(True)