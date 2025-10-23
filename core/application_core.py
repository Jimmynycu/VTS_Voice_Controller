import asyncio
from loguru import logger
from typing import List, Optional

from core.event_bus import EventBus
from core.config_loader import ConfigManager
from agents.vts_output_agent import VTSWebSocketAgent
from core.intent_resolver import KeywordIntentResolver
from core.emotion_intent_resolver import EmotionIntentResolver
from core.interfaces import InputProcessor
from inputs.input_processor_factory import InputProcessorFactory
from core.constants import (
    DEFAULT_LANGUAGE,
    DEFAULT_RECOGNITION_MODE,
    TOPIC_ASR_READY,
)

class ApplicationCore:
    """
    The main orchestrator of the application. It manages the lifecycle of all
    core components, including the VTS agent, input processor, and intent resolver.
    """
    def __init__(self, config_manager: ConfigManager, event_bus: EventBus):
        """
        Initializes the ApplicationCore.

        Args:
            config_manager: The application's configuration manager.
            event_bus: The application's event bus.
        """
        self.config_manager: ConfigManager = config_manager
        self.event_bus: EventBus = event_bus
        self.vts_agent: Optional[VTSWebSocketAgent] = None
        self.intent_resolver: Optional[KeywordIntentResolver] = None
        self.emotion_resolver: Optional[EmotionIntentResolver] = None
        self.input_processor: Optional[InputProcessor] = None
        self.running_tasks: List[asyncio.Task] = []

        self.current_language: str = DEFAULT_LANGUAGE
        self.recognition_mode: str = DEFAULT_RECOGNITION_MODE

    async def start(self) -> None:
        """
        Initializes and starts all necessary services, including the VTS agent,
        intent resolver, and the appropriate input processor.
        """
        logger.info("--- Core: Start command received ---")
        if self.running_tasks:
            logger.warning("Start command received, but application is already running.")
            return

        try:
            # 1. Initialize VTS Agent
            vts_settings = self.config_manager.vts_config.get('vts_settings', {})
            self.vts_agent = VTSWebSocketAgent(
                event_bus=self.event_bus,
                host=vts_settings.get('host'),
                port=vts_settings.get('port'),
                token_file=vts_settings.get('token_file')
            )
            await self.vts_agent.connect()
            await self.vts_agent.authenticate()

            # 2. Synchronize expressions and create Intent Resolver
            if self.recognition_mode.lower() == "emotion":
                emotion_map = await self.vts_agent.synchronize_emotions(self.config_manager)
                self.emotion_resolver = EmotionIntentResolver(self.event_bus, emotion_map)
            else:
                expression_map = await self.vts_agent.synchronize_expressions(self.config_manager)
                self.intent_resolver = KeywordIntentResolver(self.event_bus, expression_map)

            # 3. Initialize Input Processor using the factory
            processor_type = "emotion" if self.recognition_mode.lower() == "emotion" else "asr"
            self.input_processor = InputProcessorFactory.create(
                processor_type,
                event_bus=self.event_bus,
                config_manager=self.config_manager,
                language=self.current_language,
                recognition_mode=self.recognition_mode,
                vts_agent=self.vts_agent
            )

            # 4. Announce that ASR is ready
            await self.event_bus.publish(TOPIC_ASR_READY, {"status": "ready"})
            logger.info("All services started successfully.")

            # 5. Run all components concurrently
            tasks = [self.vts_agent.run(), self.input_processor.process_input()]
            if self.intent_resolver:
                tasks.append(self.intent_resolver.run())
            if self.emotion_resolver:
                tasks.append(self.emotion_resolver.run())

            self.running_tasks = [asyncio.create_task(task) for task in tasks]

            if not all(self.running_tasks):
                raise Exception("One or more core components failed to initialize.")

        except Exception as e:
            logger.error(f"An error occurred while starting services: {e}")
            await self.event_bus.publish(TOPIC_ASR_READY, {"status": "error", "error": str(e)})
            await self.stop()

    async def stop(self) -> None:
        """Stops all running services and performs cleanup."""
        logger.info("--- Core: Stop command received ---")
        for task in self.running_tasks:
            task.cancel()

        await asyncio.gather(*self.running_tasks, return_exceptions=True)

        await self._cleanup_services()
        logger.info("All services have been cleaned up.")
        await self.event_bus.publish(TOPIC_ASR_READY, {"status": "stopped"})
        self.running_tasks = []

    async def _cleanup_services(self) -> None:
        """Stops and cleans up all running services."""
        logger.info("Cleaning up services...")
        if self.input_processor and hasattr(self.input_processor, 'stop'):
            await self.input_processor.stop()
        if self.vts_agent:
            await self.vts_agent.disconnect()
        
        self.input_processor = None
        self.intent_resolver = None
        self.emotion_resolver = None
        self.vts_agent = None
        logger.info("Cleanup complete.")

    def set_language(self, language: str) -> None:
        """Sets the language for the ASR processor."""
        self.current_language = language
        
    def set_recognition_mode(self, mode: str) -> None:
        """Sets the recognition mode for the ASR processor."""
        self.recognition_mode = mode