import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock
from typing import Dict, Any

from core.event_bus import EventBus
from core.emotion_intent_resolver import EmotionIntentResolver
from core.constants import TOPIC_EMOTION_DETECTED, TOPIC_HOTKEY_TRIGGERED

@pytest.fixture
def event_bus():
    return EventBus()

@pytest.fixture
def emotion_map():
    return {
        "happy": {"hotkeyID": "hotkey_happy", "cooldown_s": 1},
        "angry": {"hotkeyID": "hotkey_angry", "cooldown_s": 1},
    }

@pytest.mark.asyncio
async def test_emotion_intent_resolver(event_bus: EventBus, emotion_map: Dict[str, Any]):
    resolver = EmotionIntentResolver(event_bus, emotion_map)
    hotkey_queue = await event_bus.subscribe(TOPIC_HOTKEY_TRIGGERED)

    # Start the resolver in a background task
    resolver_task = asyncio.create_task(resolver.run())
    await asyncio.sleep(0)  # Allow the resolver to start and subscribe

    # --- Test 1: Trigger "happy" emotion ---
    await event_bus.publish(TOPIC_EMOTION_DETECTED, "happy")

    try:
        triggered_hotkey = await asyncio.wait_for(hotkey_queue.get(), timeout=1.0)
        assert triggered_hotkey.payload == "hotkey_happy"
    except asyncio.TimeoutError:
        pytest.fail("Hotkey for 'happy' was not triggered within the timeout.")

    # --- Test 2: Ensure cooldown prevents immediate re-trigger ---
    await event_bus.publish(TOPIC_EMOTION_DETECTED, "happy")
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(hotkey_queue.get(), timeout=0.1)

    # --- Test 3: Trigger "angry" emotion ---
    await event_bus.publish(TOPIC_EMOTION_DETECTED, "angry")
    try:
        triggered_hotkey = await asyncio.wait_for(hotkey_queue.get(), timeout=1.0)
        assert triggered_hotkey.payload == "hotkey_angry"
    except asyncio.TimeoutError:
        pytest.fail("Hotkey for 'angry' was not triggered within the timeout.")

    # --- Test 4: Wait for cooldown and re-trigger "happy" ---
    await asyncio.sleep(1.1)
    await event_bus.publish(TOPIC_EMOTION_DETECTED, "happy")
    try:
        triggered_hotkey = await asyncio.wait_for(hotkey_queue.get(), timeout=1.0)
        assert triggered_hotkey.payload == "hotkey_happy"
    except asyncio.TimeoutError:
        pytest.fail("Hotkey for 'happy' was not re-triggered after cooldown.")

    # --- Cleanup ---
    resolver_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await resolver_task
