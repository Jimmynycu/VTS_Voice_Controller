import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict
from loguru import logger

@dataclass
class Event:
    """
    Represents an event that can be published on the event bus.

    Attributes:
        event_type: The type of the event (e.g., "transcription_received").
        payload: The data associated with the event.
    """
    event_type: str
    payload: Any = field(default=None)

class EventBus:
    """
    A simple asynchronous event bus using asyncio queues.

    This class allows different parts of the application to communicate
    asynchronously by publishing events and subscribing to them.
    """
    def __init__(self) -> None:
        """Initializes the EventBus."""
        self._queues: Dict[str, asyncio.Queue] = {}

    def get_queue(self, event_type: str) -> asyncio.Queue:
        """
        Gets the queue for a specific event type, creating it if it doesn't exist.

        Args:
            event_type: The type of the event.

        Returns:
            The asyncio.Queue for the given event type.
        """
        if event_type not in self._queues:
            self._queues[event_type] = asyncio.Queue()
        return self._queues[event_type]

    async def publish(self, event_type: str, payload: Any) -> None:
        """
        Publishes an event to all subscribers of that event type.

        Args:
            event_type: The type of the event to publish.
            payload: The data to send with the event.
        """
        logger.debug(f"Publishing event '{event_type}' with payload: {payload}")
        event = Event(event_type=event_type, payload=payload)
        if event_type in self._queues:
            await self._queues[event_type].put(event)

    async def subscribe(self, event_type: str) -> asyncio.Queue:
        """
        Subscribes to an event type and returns the queue for it.

        Args:
            event_type: The type of the event to subscribe to.

        Returns:
            The asyncio.Queue for the given event type.
        """
        return self.get_queue(event_type)