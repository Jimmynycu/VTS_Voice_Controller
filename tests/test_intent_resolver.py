import asyncio
import unittest
from unittest.mock import MagicMock

from core.event_bus import EventBus
from core.intent_resolver import KeywordIntentResolver
from core.constants import TOPIC_HOTKEY_TRIGGERED, TOPIC_TRANSCRIPTION_RECEIVED

class TestIntentResolver(unittest.TestCase):

    def test_resolve_intent(self):
        async def run_test():
            event_bus = EventBus()
            expression_map = {
                "hello": {"hotkeyID": "hotkey_1", "cooldown_s": 10}
            }
            intent_resolver = KeywordIntentResolver(event_bus, expression_map)

            resolver_task = None
            try:
                # Get the queue for the hotkey_triggered event
                hotkey_queue = await event_bus.subscribe(TOPIC_HOTKEY_TRIGGERED)

                # Run the resolver in a background task
                resolver_task = asyncio.create_task(intent_resolver.run())
                await asyncio.sleep(0) # allow the task to start

                # Publish a transcription event
                await event_bus.publish(TOPIC_TRANSCRIPTION_RECEIVED, "hello world")

                # Wait for the event to be processed
                event = await asyncio.wait_for(hotkey_queue.get(), timeout=1.0)

                # Check that the correct hotkey was published
                self.assertEqual(event.payload, "hotkey_1")
            finally:
                if resolver_task:
                    resolver_task.cancel()
                    await asyncio.sleep(0) # allow task to cancel

        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()