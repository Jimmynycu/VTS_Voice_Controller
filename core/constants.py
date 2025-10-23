# core/constants.py

# --- Event Bus Topics ---
TOPIC_TRANSCRIPTION_RECEIVED = "transcription_received"
TOPIC_HOTKEY_TRIGGERED = "hotkey_triggered"
TOPIC_VTS_STATUS_UPDATE = "vts_status_update"
TOPIC_ASR_STATUS_UPDATE = "asr_status_update"
TOPIC_ASR_READY = "asr_ready"

# - Emotion Detection Events
TOPIC_EMOTION_DETECTED = "emotion_detected"

# --- UI Events ---
UI_START_CLICKED = "ui_start_clicked"
UI_STOP_CLICKED = "ui_stop_clicked"
UI_LANGUAGE_CHANGED = "ui_language_changed"
UI_RECOGNITION_MODE_CHANGED = "ui_recognition_mode_changed"

# --- Configuration File Paths ---
CONFIG_FILE_PATH = "vts_config.yaml"
MODELS_CONFIG_PATH = "config/models.yaml"
TRANSLATIONS_CONFIG_PATH = "config/translations.yaml"
VTS_TOKEN_PATH = "vts_token.txt"

# --- Logging ---
LOG_FILE_PATH = "logs/vts_controller.log"
LOG_ROTATION = "10 MB"
LOG_RETENTION = "7 days"
LOG_LEVEL = "INFO"

# --- Default VTS Settings ---
DEFAULT_VTS_HOST = "127.0.0.1"
DEFAULT_VTS_PORT = 8001

# --- ASR Settings ---
ASR_PROVIDER_CPU = "cpu"
ASR_PROVIDER_CUDA = "cuda"
DEFAULT_RECOGNITION_MODE = "fast"
DEFAULT_LANGUAGE = "en"
MODELS_BASE_DIR = "models"