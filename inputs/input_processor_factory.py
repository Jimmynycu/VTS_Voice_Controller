from typing import Dict, Any, TYPE_CHECKING
from loguru import logger
import os

from core.event_bus import EventBus
from core.interfaces import InputProcessor
from inputs.asr_processor import ASRProcessor
from inputs.vts_landmark_processor import VTSLandmarkProcessor
from inputs.utils.utils import ensure_model_downloaded_and_extracted

if TYPE_CHECKING:
    from core.config_loader import ConfigManager


class InputProcessorFactory:
    """
    A factory for creating input processors.

    This class is responsible for creating the appropriate input processor
    based on the configuration. This decouples the `ApplicationCore` from the
    specific input processor implementation, making it easy to add new input
    sources in the future.
    """
    @staticmethod
    def create(
        processor_type: str,
        event_bus: EventBus,
        config_manager: "ConfigManager",
        **kwargs: Any
    ) -> InputProcessor:
        """
        Creates an instance of an InputProcessor based on the given type.

        Args:
            processor_type: The type of the processor to create (e.g., "ASR").
            event_bus: The application's event bus.
            config_manager: The application's configuration manager.
            **kwargs: Additional keyword arguments for the processor.

        Returns:
            An instance of an InputProcessor.

        Raises:
            ValueError: If the processor_type is unknown or a model required
                        for it is not configured.
        """
        if processor_type.lower() == "asr":
            language = kwargs.get("language", "en")
            recognition_mode = kwargs.get("recognition_mode", "fast")

            selected_model = config_manager.models_config.get(language.lower())
            if not selected_model:
                raise ValueError(f"Language '{language}' not supported in models.yaml.")

            model_url = selected_model["url"]
            model_base_dir = os.path.join(config_manager.base_path, "models")

            actual_model_dir = ensure_model_downloaded_and_extracted(model_url, model_base_dir)

            return ASRProcessor(
                event_bus=event_bus,
                model_config=selected_model,
                model_dir=actual_model_dir,
                provider=kwargs.get("provider", "cpu"),
                recognition_mode=recognition_mode,
            )
        elif processor_type.lower() == "emotion":
            vts_agent = kwargs.get("vts_agent")
            if not vts_agent:
                raise ValueError("VTSWebSocketAgent instance is required for emotion processor.")
            return VTSLandmarkProcessor(
                event_bus=event_bus,
                vts_agent=vts_agent
            )

        raise ValueError(f"Unknown input processor type: {processor_type}")