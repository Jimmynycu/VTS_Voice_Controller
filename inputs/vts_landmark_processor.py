import asyncio
from loguru import logger
from typing import Dict, Any

from core.event_bus import EventBus
from core.interfaces import InputProcessor
from agents.vts_output_agent import VTSWebSocketAgent
from core.constants import TOPIC_EMOTION_DETECTED

class VTSLandmarkProcessor(InputProcessor):
    """
    Processes facial landmark data from VTube Studio to detect emotions.
    """
    def __init__(
        self,
        event_bus: EventBus,
        vts_agent: VTSWebSocketAgent,
        threshold: float = 0.7
    ) -> None:
        """
        Initializes the VTSLandmarkProcessor.

        Args:
            event_bus: The application's event bus.
            vts_agent: The VTSWebSocketAgent to communicate with VTube Studio.
            threshold: The threshold for blendshape activation.
        """
        self.event_bus = event_bus
        self.vts_agent = vts_agent
        self.threshold = threshold
        self.is_running = False
        self.last_emotion = None
        self.emotion_hold_count = 0

    async def process_input(self) -> None:
        """
        Starts processing facial landmark data from VTube Studio.
        """
        self.is_running = True
        logger.info("Starting emotion detection from VTube Studio landmarks...")

        while self.is_running:
            try:
                blendshapes = await self.vts_agent.get_blendshape_values()

                if blendshapes:
                    emotion = self._detect_emotion(blendshapes)
                    if emotion:
                        if emotion == self.last_emotion:
                            self.emotion_hold_count += 1
                        else:
                            self.last_emotion = emotion
                            self.emotion_hold_count = 0

                        # Only trigger if the emotion is held for a few frames
                        if self.emotion_hold_count > 2:
                            logger.info(f"Detected emotion: {emotion}")
                            await self.event_bus.publish(TOPIC_EMOTION_DETECTED, emotion)

                await asyncio.sleep(0.5)
            except asyncio.CancelledError:
                logger.info("VTS Landmark processor task cancelled.")
                raise
            except Exception as e:
                logger.error(f"Error in VTS Landmark processor: {e}")
                await asyncio.sleep(1)

    def _detect_emotion(self, blendshapes: Dict[str, float]) -> str | None:
        """
        Detects the current emotion based on blendshape values.

        Args:
            blendshapes: A dictionary of blendshape values.

        Returns:
            The detected emotion as a string, or None if no emotion is detected.
        """
        # Happy
        if blendshapes.get("mouthSmileLeft", 0.0) > self.threshold and \
           blendshapes.get("mouthSmileRight", 0.0) > self.threshold:
            return "happy"

        # Angry
        if blendshapes.get("browDownLeft", 0.0) > self.threshold and \
           blendshapes.get("browDownRight", 0.0) > self.threshold:
            return "angry"

        # Sad
        if blendshapes.get("browInnerUp", 0.0) > self.threshold and \
           (blendshapes.get("mouthFrownLeft", 0.0) > self.threshold or \
            blendshapes.get("mouthFrownRight", 0.0) > self.threshold):
            return "sad"

        # Surprised
        if blendshapes.get("eyeWideLeft", 0.0) > self.threshold and \
           blendshapes.get("eyeWideRight", 0.0) > self.threshold and \
           blendshapes.get("jawOpen", 0.0) > self.threshold:
            return "surprised"

        return None

    async def stop(self) -> None:
        """Stops processing landmark data."""
        self.is_running = False
        logger.info("Stopping VTS landmark processing.")
