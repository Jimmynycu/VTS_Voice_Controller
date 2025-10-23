import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List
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
        self._subscribers: Dict[str, List[asyncio.Queue]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def subscribe(self, event_type: str) -> asyncio.Queue:
        """
        Subscribes to an event type and returns a new queue for it.

        Args:
            event_type: The type of the event to subscribe to.

        Returns:
            A new asyncio.Queue for the given event type.
        """
        async with self._lock:
            queue = asyncio.Queue()
            self._subscribers[event_type].append(queue)
            logger.debug(f"New subscription to '{event_type}'. Total subscribers: {len(self._subscribers[event_type])}")
            return queue

    async def publish(self, event_type: str, payload: Any) -> None:
        """
        Publishes an event to all subscribers of that event type.

        Args:
            event_type: The type of the event to publish.
            payload: The data to send with the event.
        """
        event = Event(event_type=event_type, payload=payload)
        logger.debug(f"Publishing event '{event_type}' with payload: {payload}")
        async with self._lock:
            queues = self._subscribers.get(event_type, [])
            logger.debug(f"Found {len(queues)} subscribers for '{event_type}'")
            for queue in queues:
                await queue.put(event)