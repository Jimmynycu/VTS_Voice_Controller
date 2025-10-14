import asyncio
import sounddevice as sd
import numpy as np
import onnxruntime
import webrtcvad
from loguru import logger
from typing import Dict, Any

from core.event_bus import EventBus, Event
from core.interfaces import InputProcessor
from core.constants import TOPIC_TRANSCRIPTION_RECEIVED, TOPIC_ASR_STATUS_UPDATE

class ASRProcessor(InputProcessor):
    """
    Processes audio input from the microphone and performs speech-to-text
    transcription using the Sherpa-ONNX library.
    """
    def __init__(
        self,
        event_bus: EventBus,
        model_config: Dict[str, Any],
        model_dir: str,
        provider: str = "cpu",
        recognition_mode: str = "fast"
    ) -> None:
        """
        Initializes the ASRProcessor.

        Args:
            event_bus: The application's event bus.
            model_config: The configuration for the ASR model.
            model_dir: The directory where the ASR model is located.
            provider: The ONNX runtime provider to use (e.g., "cpu", "cuda").
            recognition_mode: The recognition mode to use (e.g., "fast", "accurate").
        """
        self.event_bus: EventBus = event_bus
        self.model_config: Dict[str, Any] = model_config
        self.model_dir: str = model_dir
        self.provider: str = provider
        self.recognition_mode: str = recognition_mode
        self.is_running: bool = False
        self.vad: webrtcvad.Vad = webrtcvad.Vad(3)
        self.sample_rate: int = 16000

        self._init_asr_model()

    def _init_asr_model(self) -> None:
        """Initializes the Sherpa-ONNX ASR model."""
        try:
            import sherpa_onnx
            model_path = f"{self.model_dir}/{self.model_config[self.recognition_mode]['model']}"
            tokens_path = f"{self.model_dir}/{self.model_config['tokens']}"

            self.recognizer = sherpa_onnx.OnlineRecognizer.from_paraformer(
                tokens=tokens_path,
                paraformer=model_path,
                num_threads=2,
                sample_rate=self.sample_rate,
                feature_dim=80,
                decoding_method="greedy_search",
                provider=self.provider,
            )
            self.stream = self.recognizer.create_stream()
            logger.info("ASR model initialized successfully.")
            asyncio.create_task(self.event_bus.publish(TOPIC_ASR_STATUS_UPDATE, "ASR Initialized"))
        except Exception as e:
            logger.error(f"Failed to initialize ASR model: {e}")
            asyncio.create_task(self.event_bus.publish(TOPIC_ASR_STATUS_UPDATE, f"ASR Init Failed: {e}"))

    async def process_input(self) -> None:
        """
        Starts processing audio input from the microphone.
        """
        self.is_running = True
        logger.info("Starting audio processing...")
        await self.event_bus.publish(TOPIC_ASR_STATUS_UPDATE, "Listening...")

        loop = asyncio.get_event_loop()
        
        with sd.InputStream(
            samplerate=self.sample_rate,
            channels=1,
            dtype='int16',
            blocksize=int(0.05 * self.sample_rate),
            callback=lambda i, o, f, t: self.audio_callback(i, loop)
        ):
            while self.is_running:
                await asyncio.sleep(0.1)

    def audio_callback(self, indata: np.ndarray, loop: asyncio.AbstractEventLoop) -> None:
        """
        Callback function for the audio input stream.

        Args:
            indata: The audio data from the microphone.
            loop: The asyncio event loop.
        """
        audio_int16 = np.frombuffer(indata, dtype=np.int16)
        is_speech = self.vad.is_speech(audio_int16.tobytes(), self.sample_rate)

        if is_speech:
            asyncio.run_coroutine_threadsafe(self.handle_speech(audio_int16), loop)

    async def handle_speech(self, audio_int16: np.ndarray) -> None:
        """
        Handles a chunk of audio data that contains speech.

        Args:
            audio_int16: The audio data containing speech.
        """
        audio_float32 = (audio_int16 / 32768.0).astype(np.float32)
        self.stream.accept_waveform(self.sample_rate, audio_float32)

        while self.recognizer.is_ready(self.stream):
            self.recognizer.decode_stream(self.stream)

        result = self.recognizer.get_result(self.stream).text
        if result:
            logger.info(f"Transcription result: {result}")
            await self.event_bus.publish(TOPIC_TRANSCRIPTION_RECEIVED, result)
            self.recognizer.reset(self.stream)

    async def stop(self) -> None:
        """Stops processing audio input."""
        self.is_running = False
        logger.info("Stopping audio processing.")
        await self.event_bus.publish(TOPIC_ASR_STATUS_UPDATE, "Idle")