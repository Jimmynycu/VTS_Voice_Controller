import asyncio
import yaml
from loguru import logger
import pyvts
from typing import Dict, Any

from core.interfaces import VTSOutputAgent
from core.event_bus import EventBus, Event
from core.config_loader import ConfigManager
from core.constants import TOPIC_HOTKEY_TRIGGERED, TOPIC_VTS_STATUS_UPDATE

class VTSWebSocketAgent(VTSOutputAgent):
    """
    Agent to interact with the VTube Studio API via WebSocket.

    This class handles connecting to VTube Studio, authenticating, triggering hotkeys,
    and synchronizing expressions from the configuration file.
    """

    def __init__(self, event_bus: EventBus, host: str, port: int, token_file: str) -> None:
        """
        Initializes the VTSWebSocketAgent.

        Args:
            event_bus: The application's event bus.
            host: The VTube Studio API host.
            port: The VTube Studio API port.
            token_file: The path to the VTube Studio authentication token file.
        """
        self.event_bus: EventBus = event_bus
        self.host: str = host
        self.port: int = port
        self.token_file: str = token_file
        self.vts: pyvts.vts = pyvts.vts(plugin_info={
            "plugin_name": "VTS Voice Controller",
            "developer": "Gemini",
            "authentication_token_path": self.token_file,
        })
        self.request_lock: asyncio.Lock = asyncio.Lock()

    async def connect(self, max_retries: int = 5, retry_delay: int = 5) -> None:
        """
        Connects to VTube Studio with a retry mechanism.

        Args:
            max_retries: The maximum number of connection attempts.
            retry_delay: The delay in seconds between connection attempts.
        """
        await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Connecting...")
        for attempt in range(max_retries):
            try:
                await self.vts.connect()
                logger.info("Connected to VTube Studio.")
                await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Connected")
                return
            except Exception as e:
                logger.warning(f"Connection attempt {attempt + 1} of {max_retries} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay)
                else:
                    logger.error("Could not connect to VTube Studio. Please ensure it's running.")
                    await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Connection Failed")
                    raise

    async def authenticate(self) -> None:
        """Authenticates with VTube Studio."""
        try:
            async with self.request_lock:
                await self.vts.request_authenticate_token()
                authenticated = await self.vts.request_authenticate()
            if authenticated:
                logger.info("Authenticated successfully with VTube Studio.")
                await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Authenticated")
            else:
                logger.warning("Authentication failed. Please allow the plugin in VTube Studio.")
                await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Authentication Failed")
        except Exception as e:
            logger.error(f"Authentication error: {e}")
            await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Authentication Error")
            raise

    async def trigger_hotkey(self, hotkey_id: str) -> None:
        """
        Triggers a hotkey in VTube Studio.

        Args:
            hotkey_id: The ID of the hotkey to trigger.
        """
        request = self.vts.vts_request.requestTriggerHotKey(hotkey_id)
        try:
            response = await self.vts.request(request)
            if "hotkeyID" not in response.get("data", {}):
                logger.warning(f"Failed to trigger hotkey {hotkey_id}. Response: {response}")
        except Exception as e:
            logger.error(f"Failed to trigger hotkey '{hotkey_id}': {e}")

    async def get_hotkey_list(self) -> Dict[str, Any]:
        """Gets a list of all hotkeys for the current model."""
        logger.info("Requesting hotkey list from VTube Studio...")
        request = self.vts.vts_request.requestHotKeyList()
        try:
            async with self.request_lock:
                return await self.vts.request(request)
        except Exception as e:
            logger.error(f"Failed to get hotkey list: {e}")
            raise

    async def get_blendshape_values(self) -> Dict[str, float]:
        """Gets the current blendshape values from VTube Studio."""
        request = self.vts.vts_request.requestInputParameterList()
        try:
            async with self.request_lock:
                response = await self.vts.request(request)

            if response and 'data' in response and 'defaultParameters' in response['data']:
                blendshapes = {param['name']: param['value'] for param in response['data']['defaultParameters']}
                return blendshapes
            else:
                logger.warning("Could not retrieve blendshape values.")
                return {}
        except Exception as e:
            logger.error(f"Failed to get blendshape values: {e}")
            return {}

    async def synchronize_expressions(self, config_manager: ConfigManager) -> Dict[str, Any]:
        """
        Synchronizes expressions from the configuration file with VTube Studio.

        Args:
            config_manager: The application's configuration manager.

        Returns:
            A dictionary mapping keywords to VTS hotkey data.
        """
        logger.info("Synchronizing expressions with VTube Studio...")
        try:
            hotkey_response = await self.get_hotkey_list()
            if not hotkey_response or 'data' not in hotkey_response:
                logger.warning("Malformed hotkey data from VTS.")
                return {}

            vts_expressions = [
                h for h in hotkey_response['data'].get('availableHotkeys', [])
                if h.get('type') == 'ToggleExpression'
            ]

            yaml_expressions = config_manager.vts_config.get('expressions', {})
            file_to_hotkey_id_map = {exp.get('file'): exp.get('hotkeyID') for exp in vts_expressions}

            new_yaml_expressions, updated = self._merge_expressions(vts_expressions, yaml_expressions)

            if updated:
                config_manager.vts_config['expressions'] = new_yaml_expressions
                config_manager.save_vts_config(config_manager.vts_config)
                logger.info("Configuration file updated with new expressions.")

            return self._build_session_map(new_yaml_expressions, file_to_hotkey_id_map)

        except Exception as e:
            logger.error(f"Failed to synchronize expressions: {e}")
            return {}

    async def synchronize_emotions(self, config_manager: ConfigManager) -> Dict[str, Any]:
        """
        Builds a map of emotions to hotkeys from the configuration file.

        Args:
            config_manager: The application's configuration manager.

        Returns:
            A dictionary mapping emotions to VTS hotkey data.
        """
        logger.info("Building emotion map...")
        try:
            hotkey_response = await self.get_hotkey_list()
            if not hotkey_response or 'data' not in hotkey_response:
                logger.warning("Malformed hotkey data from VTS.")
                return {}

            vts_expressions = {h['file']: h['hotkeyID'] for h in hotkey_response['data'].get('availableHotkeys', []) if h.get('type') == 'ToggleExpression'}
            yaml_emotions = config_manager.vts_config.get('emotions', {})

            emotion_map = {}
            for emotion, data in yaml_emotions.items():
                expression_file = data.get('expression_file')
                if expression_file in vts_expressions:
                    emotion_map[emotion] = {
                        "hotkeyID": vts_expressions[expression_file],
                        "cooldown_s": data.get('cooldown_s', 10)
                    }

            logger.info(f"Emotion map created with {len(emotion_map)} emotions.")
            return emotion_map
        except Exception as e:
            logger.error(f"Failed to build emotion map: {e}")
            return {}

    def _merge_expressions(self, vts_exps: list, yaml_exps: dict) -> tuple[dict, bool]:
        """
        Merges expressions from VTube Studio with expressions from the YAML file.

        Args:
            vts_exps: A list of expressions from VTube Studio.
            yaml_exps: A dictionary of expressions from the YAML file.

        Returns:
            A tuple containing the new expressions and a boolean indicating if the
            expressions were updated.
        """
        new_exps = {}
        updated = False
        vts_exp_files = {exp.get('file') for exp in vts_exps}

        for exp in vts_exps:
            exp_file = exp.get('file')
            if not exp_file: continue

            if exp_file in yaml_exps:
                new_exps[exp_file] = yaml_exps[exp_file]
            else:
                updated = True
                exp_name = exp.get('name', 'Unknown').replace(' ', '_')
                new_exps[exp_file] = {
                    'name': exp.get('name'),
                    'keywords': [f"KEYWORD_{exp_name}"],
                    'cooldown_s': 60
                }

        if set(new_exps.keys()) != set(yaml_exps.keys()):
            updated = True

        return new_exps, updated

    def _build_session_map(self, expressions: dict, file_to_hotkey_id_map: dict) -> dict:
        """
        Builds a session map from the given expressions.

        Args:
            expressions: A dictionary of expressions.
            file_to_hotkey_id_map: A dictionary mapping expression files to hotkey IDs.

        Returns:
            A dictionary mapping keywords to VTS hotkey data.
        """
        session_map = {}
        for file, data in expressions.items():
            hotkey_id = file_to_hotkey_id_map.get(file)
            if hotkey_id:
                trigger = {"hotkeyID": hotkey_id, "cooldown_s": data.get('cooldown_s', 60)}
                for keyword in data.get('keywords', []):
                    session_map[keyword.lower()] = trigger
        logger.info(f"Expression map created with {len(session_map)} keywords.")
        return session_map

    async def disconnect(self) -> None:
        """Disconnects from VTube Studio."""
        if self.vts.get_connection_status():
            await self.vts.close()
            logger.info("Disconnected from VTube Studio.")
            await self.event_bus.publish(TOPIC_VTS_STATUS_UPDATE, "Disconnected")

    async def run(self) -> None:
        """Listens for hotkey trigger events on the event bus."""
        trigger_queue = await self.event_bus.subscribe(TOPIC_HOTKEY_TRIGGERED)
        logger.info("VTS agent is listening for hotkey triggers.")
        while True:
            try:
                event = await trigger_queue.get()
                logger.debug(f"VTS agent received trigger event for hotkey: {event.payload}")
                await self.trigger_hotkey(event.payload)
                trigger_queue.task_done()
            except asyncio.CancelledError:
                logger.info("VTS agent run task cancelled.")
                break