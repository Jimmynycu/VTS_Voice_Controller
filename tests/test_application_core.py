import asyncio
import unittest
from unittest.mock import MagicMock, AsyncMock, patch

from core.event_bus import EventBus
from core.config_loader import ConfigManager
from core.application_core import ApplicationCore
from core.constants import TOPIC_HOTKEY_TRIGGERED, TOPIC_TRANSCRIPTION_RECEIVED

class TestApplicationCore(unittest.TestCase):

    @patch('core.application_core.InputProcessorFactory.create')
    @patch('core.application_core.VTSWebSocketAgent')
    def test_application_run(self, mock_vts_agent, mock_input_processor_factory):
        async def run_test():
            # Setup components
            event_bus = EventBus()
            config_manager = ConfigManager()

            # Mock VTS Agent
            mock_vts_agent_instance = AsyncMock()
            mock_vts_agent.return_value = mock_vts_agent_instance
            mock_vts_agent_instance.synchronize_expressions.return_value = {
                'test_expression': {'hotkeyID': 'hotkey_1'}
            }

            # Mock Input Processor
            mock_input_processor_instance = AsyncMock()
            mock_input_processor_factory.return_value = mock_input_processor_instance

            # Initialize ApplicationCore
            app_core = ApplicationCore(config_manager, event_bus)

            # Subscribe to hotkey events to verify output
            hotkey_queue = await event_bus.subscribe(TOPIC_HOTKEY_TRIGGERED)

            # --- Start the application ---
            await app_core.start()
            await asyncio.sleep(0.1) # allow time for services to start

            # --- Send a transcription ---
            await event_bus.publish(TOPIC_TRANSCRIPTION_RECEIVED, "test_expression")

            # --- Wait for the hotkey event ---
            try:
                event = await asyncio.wait_for(hotkey_queue.get(), timeout=1.0)
                self.assertEqual(event.payload, 'hotkey_1')
            except asyncio.TimeoutError:
                self.fail("Hotkey trigger event was not received in time.")

            # --- Stop the application ---
            await app_core.stop()

        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()