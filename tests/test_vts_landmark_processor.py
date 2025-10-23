import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock

from core.event_bus import EventBus
from inputs.vts_landmark_processor import VTSLandmarkProcessor
from agents.vts_output_agent import VTSWebSocketAgent
from core.constants import TOPIC_EMOTION_DETECTED

@pytest.fixture
def event_bus():
    return EventBus()

@pytest.fixture
def mock_vts_agent():
    agent = MagicMock(spec=VTSWebSocketAgent)
    agent.get_blendshape_values = AsyncMock()
    return agent

@pytest.mark.asyncio
async def test_vts_landmark_processor_detects_happy(event_bus: EventBus, mock_vts_agent: VTSWebSocketAgent):
    processor = VTSLandmarkProcessor(event_bus, mock_vts_agent)
    emotion_queue = await event_bus.subscribe(TOPIC_EMOTION_DETECTED)

    # Mock blendshape data for "happy"
    mock_vts_agent.get_blendshape_values.return_value = {
        "mouthSmileLeft": 0.8,
        "mouthSmileRight": 0.8,
    }

    # Start the processor in a background task
    processor_task = asyncio.create_task(processor.process_input())

    try:
        detected_emotion = await asyncio.wait_for(emotion_queue.get(), timeout=2.0)
        assert detected_emotion.payload == "happy"
    except asyncio.TimeoutError:
        pytest.fail("Emotion 'happy' was not detected within the timeout.")

    # --- Cleanup ---
    processor_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await processor_task

@pytest.mark.asyncio
async def test_vts_landmark_processor_detects_angry(event_bus: EventBus, mock_vts_agent: VTSWebSocketAgent):
    processor = VTSLandmarkProcessor(event_bus, mock_vts_agent)
    emotion_queue = await event_bus.subscribe(TOPIC_EMOTION_DETECTED)

    # Mock blendshape data for "angry"
    mock_vts_agent.get_blendshape_values.return_value = {
        "browDownLeft": 0.8,
        "browDownRight": 0.8,
    }

    # Start the processor in a background task
    processor_task = asyncio.create_task(processor.process_input())

    try:
        detected_emotion = await asyncio.wait_for(emotion_queue.get(), timeout=2.0)
        assert detected_emotion.payload == "angry"
    except asyncio.TimeoutError:
        pytest.fail("Emotion 'angry' was not detected within the timeout.")

    # --- Cleanup ---
    processor_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await processor_task
