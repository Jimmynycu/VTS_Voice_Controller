import asyncio
from loguru import logger
from typing import Dict, Any

from core.event_bus import EventBus
from core.constants import TOPIC_EMOTION_DETECTED, TOPIC_HOTKEY_TRIGGERED

class EmotionIntentResolver:
    """
    Resolves intents from detected emotions and triggers VTS hotkeys.
    """
    def __init__(self, event_bus: EventBus, emotion_map: Dict[str, Any]):
        """
        Initializes the EmotionIntentResolver.

        Args:
            event_bus: The application's event bus.
            emotion_map: A dictionary mapping emotions to VTS hotkey data.
        """
        self.event_bus = event_bus
        self.emotion_map = emotion_map
        self.last_triggered_emotion = None
        self.cooldown_task = None

    async def run(self) -> None:
        """
        Listens for emotion detection events and triggers hotkeys.
        """
        emotion_queue = await self.event_bus.subscribe(TOPIC_EMOTION_DETECTED)
        logger.info("Emotion intent resolver is running.")
        while True:
            try:
                event = await emotion_queue.get()
                emotion = event.payload
                logger.debug(f"Emotion resolver received emotion: {emotion}")

                if emotion in self.emotion_map and emotion != self.last_triggered_emotion:
                    hotkey_id = self.emotion_map[emotion]["hotkeyID"]
                    cooldown = self.emotion_map[emotion].get("cooldown_s", 10)

                    await self.event_bus.publish(TOPIC_HOTKEY_TRIGGERED, hotkey_id)
                    logger.info(f"Triggering hotkey for emotion: {emotion}")

                    self.last_triggered_emotion = emotion
                    if self.cooldown_task:
                        self.cooldown_task.cancel()
                    self.cooldown_task = asyncio.create_task(self._cooldown(cooldown))

            except asyncio.CancelledError:
                logger.info("Emotion intent resolver task cancelled.")
                raise

    async def _cooldown(self, seconds: int):
        """
        Prevents the same emotion from being triggered too frequently.
        """
        await asyncio.sleep(seconds)
        self.last_triggered_emotion = None
