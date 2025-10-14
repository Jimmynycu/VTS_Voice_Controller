import yaml
import os
import sys
from typing import Any, Dict, Optional
from loguru import logger

from core.constants import (
    CONFIG_FILE_PATH,
    MODELS_CONFIG_PATH,
    TRANSLATIONS_CONFIG_PATH,
    VTS_TOKEN_PATH,
    DEFAULT_VTS_HOST,
    DEFAULT_VTS_PORT,
)

class ConfigManager:
    """
    Manages loading, validation, and access to all application configurations.

    This class is responsible for loading YAML files, creating default
    configurations if they don't exist, and validating the main VTS config.
    """
    def __init__(self, base_path: Optional[str] = None) -> None:
        """
        Initializes the ConfigManager, loads all configs, and validates them.

        Args:
            base_path: The base path for configuration files. If not provided,
                       it's determined automatically based on the execution context.
        """
        if base_path:
            self.base_path: str = base_path
        elif getattr(sys, 'frozen', False):
            self.base_path = os.path.dirname(sys.executable)
        else:
            self.base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        self.vts_config: Dict[str, Any] = self._load_vts_config()
        self.models_config: Dict[str, Any] = self._load_yaml(MODELS_CONFIG_PATH)
        self.translations: Dict[str, Any] = self._load_yaml(TRANSLATIONS_CONFIG_PATH)

        self._validate_vts_config()

    def _get_full_path(self, relative_path: str) -> str:
        """Constructs the full path to a configuration file."""
        return os.path.join(self.base_path, relative_path)

    def _load_yaml(self, file_path: str) -> Dict[str, Any]:
        """
        Loads a YAML file and returns its content as a dictionary.

        Args:
            file_path: The relative path to the YAML file.

        Returns:
            A dictionary with the file's content, or an empty dictionary on error.
        """
        full_path = self._get_full_path(file_path)
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f) or {}
        except FileNotFoundError:
            logger.warning(f"Configuration file not found: {full_path}")
            return {}
        except yaml.YAMLError as e:
            logger.error(f"Error parsing YAML file {full_path}: {e}")
            return {}

    def _load_vts_config(self) -> Dict[str, Any]:
        """
        Loads the main VTS configuration, creating a default if not found.
        """
        config_path = self._get_full_path(CONFIG_FILE_PATH)
        if not os.path.exists(config_path):
            logger.warning(f"VTS config not found at {config_path}. Creating default.")
            return self._create_default_vts_config(config_path)
        return self._load_yaml(CONFIG_FILE_PATH)

    def _create_default_vts_config(self, config_path: str) -> Dict[str, Any]:
        """
        Creates a default vts_config.yaml file.

        Args:
            config_path: The full path where the file should be created.

        Returns:
            The default configuration dictionary.
        """
        default_config = {
            'vts_settings': {
                'host': DEFAULT_VTS_HOST,
                'port': DEFAULT_VTS_PORT,
                'token_file': self._get_full_path(VTS_TOKEN_PATH)
            },
            'expressions': {
                'DefaultExpression.exp3.json': {
                    'name': 'DefaultExpression',
                    'keywords': ['hello'],
                    'cooldown_s': 60
                }
            }
        }
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.safe_dump(default_config, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"Default configuration created at {config_path}")
            return default_config
        except Exception as e:
            logger.error(f"Error creating default configuration at {config_path}: {e}")
            return {}

    def save_vts_config(self, config_data: Dict[str, Any]) -> None:
        """
        Saves the VTube Studio configuration to its file.

        Args:
            config_data: The configuration data to save.
        """
        config_path = self._get_full_path(CONFIG_FILE_PATH)
        try:
            with open(config_path, 'w', encoding='utf-8') as f:
                yaml.dump(config_data, f, default_flow_style=False, allow_unicode=True)
            logger.info(f"Successfully saved VTS configuration to {config_path}")
        except Exception as e:
            logger.error(f"Error saving VTS configuration to {config_path}: {e}")

    def _validate_vts_config(self) -> None:
        """
        Validates the structure and content of the VTS configuration.

        Raises:
            ValueError: If the configuration is missing or malformed.
        """
        if not self.vts_config:
            raise ValueError("VTS configuration is missing or empty.")

        if 'vts_settings' not in self.vts_config:
            raise ValueError("`vts_settings` section is missing in vts_config.yaml.")

        required_settings = ['host', 'port', 'token_file']
        for setting in required_settings:
            if setting not in self.vts_config['vts_settings']:
                raise ValueError(f"`{setting}` is missing in the `vts_settings` section.")

        if 'expressions' not in self.vts_config:
            logger.warning("`expressions` section is missing in vts_config.yaml. The application will run but no hotkeys will be triggered.")