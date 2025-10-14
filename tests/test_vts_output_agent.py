import asyncio
import unittest
from unittest.mock import MagicMock, AsyncMock, patch

from core.event_bus import EventBus
from agents.vts_output_agent import VTSWebSocketAgent
from core.constants import TOPIC_HOTKEY_TRIGGERED

class TestVTSOutputAgent(unittest.TestCase):

    @patch('pyvts.vts')
    def test_trigger_hotkey(self, mock_vts):
        async def run_test():
            event_bus = EventBus()

            # Mock the pyvts instance and its request method
            mock_vts_instance = MagicMock()
            mock_vts_instance.request = AsyncMock(return_value={'data': {'hotkeyID': 'hotkey_1'}})
            mock_vts_instance.vts_request.requestTriggerHotKey.return_value = "hotkey_1_request"
            mock_vts.return_value = mock_vts_instance

            # Correctly instantiate the agent
            agent = VTSWebSocketAgent(event_bus=event_bus, host="host", port=1234, token_file="token_file")

            # Run the agent in a background task
            agent_task = asyncio.create_task(agent.run())
            await asyncio.sleep(0) # allow the task to start

            # Publish a hotkey trigger event
            await event_bus.publish(TOPIC_HOTKEY_TRIGGERED, "hotkey_1")

            # Give the agent time to process the event
            await asyncio.sleep(0.1)

            # Check that the vts request was called
            mock_vts_instance.request.assert_called_once_with("hotkey_1_request")


            # Clean up
            agent_task.cancel()
            await asyncio.sleep(0)


        asyncio.run(run_test())

if __name__ == '__main__':
    unittest.main()