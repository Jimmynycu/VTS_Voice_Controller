import asyncio
import time
from typing import Dict, Any
from loguru import logger

from core.event_bus import EventBus, Event
from core.interfaces import IntentResolver
from core.constants import TOPIC_HOTKEY_TRIGGERED, TOPIC_TRANSCRIPTION_RECEIVED

class KeywordIntentResolver(IntentResolver):
    """
    Resolves intents by matching keywords in transcribed text.

    This class listens for transcription events, checks the text for keywords
    defined in the expression map, and triggers the corresponding VTS hotkey
    if a keyword is found and not on cooldown.
    """
    def __init__(self, event_bus: EventBus, expression_map: Dict[str, Any]) -> None:
        """
        Initializes the KeywordIntentResolver.

        Args:
            event_bus: The application's event bus.
            expression_map: A dictionary mapping keywords to VTS hotkey data.
        """
        self.event_bus: EventBus = event_bus
        self.expression_map: Dict[str, Any] = expression_map
        self.cooldowns: Dict[str, float] = {}  # Tracks cooldowns for hotkeys

    async def run(self) -> None:
        """
        Starts the intent resolver, listening for transcription events.
        """
        transcription_queue = await self.event_bus.subscribe(TOPIC_TRANSCRIPTION_RECEIVED)
        while True:
            try:
                event = await transcription_queue.get()
                await self.resolve_intent(event)
                transcription_queue.task_done()
            except asyncio.CancelledError:
                logger.info("Intent resolver run task cancelled.")
                break

    async def resolve_intent(self, event: Event) -> None:
        """
        Resolves the intent of a transcribed text.

        Args:
            event: The event containing the transcribed text.
        """
        transcribed_text = event.payload.lower()
        logger.debug(f"Resolving intent for: '{transcribed_text}'")

        for keyword, trigger_data in self.expression_map.items():
            if keyword.lower() in transcribed_text:
                hotkey_id = trigger_data["hotkeyID"]
                cooldown_s = trigger_data.get("cooldown_s", 60)

                if self._is_on_cooldown(hotkey_id):
                    logger.info(f"Hotkey '{hotkey_id}' for keyword '{keyword}' is on cooldown. Skipping.")
                    continue

                logger.info(f"Keyword '{keyword}' detected. Triggering hotkey: {hotkey_id}")
                await self.event_bus.publish(TOPIC_HOTKEY_TRIGGERED, hotkey_id)
                self._start_cooldown(hotkey_id, cooldown_s)
                return  # Resolve only the first keyword found

    def _is_on_cooldown(self, hotkey_id: str) -> bool:
        """
        Checks if a hotkey is currently on cooldown.

        Args:
            hotkey_id: The ID of the hotkey to check.

        Returns:
            True if the hotkey is on cooldown, False otherwise.
        """
        return hotkey_id in self.cooldowns and time.time() < self.cooldowns[hotkey_id]

    def _start_cooldown(self, hotkey_id: str, cooldown_s: int) -> None:
        """
        Starts a cooldown timer for a given hotkey.

        Args:
            hotkey_id: The ID of the hotkey to start the cooldown for.
            cooldown_s: The duration of the cooldown in seconds.
        """
        self.cooldowns[hotkey_id] = time.time() + cooldown_s
        logger.debug(f"Started {cooldown_s}s cooldown for hotkey '{hotkey_id}'.")