import json
import os
from pathlib import Path
from typing import Dict, Any

class ConfigLoader:
    """Helper to load tactical configuration with defaults and validation"""
    
    _config = None
    BASE_PATH = Path(__file__).parent.absolute()
    CONFIG_NAME = "tactical_config.json"
    
    @classmethod
    def get_config(cls) -> Dict[str, Any]:
        if cls._config is None:
            cls.load()
        return cls._config

    @classmethod
    def load(cls):
        config_path = cls.BASE_PATH / cls.CONFIG_NAME
        
        if not config_path.exists():
            print(f"⚠️ Warning: Config file {cls.CONFIG_NAME} not found. Using emergency defaults.")
            cls._config = cls._get_emergency_defaults()
            return

        try:
            with open(config_path, 'r') as f:
                cls._config = json.load(f)
        except Exception as e:
            print(f"❌ Error: Failed to parse config file: {e}")
            cls._config = cls._get_emergency_defaults()

    @staticmethod
    def _get_emergency_defaults():
        return {
            "ai_agent": {
                "hyperparameters": {"learning_rate": 0.1, "discount_factor": 0.95, "exploration_rate": 0.05}
            },
            "system_config": {
                "auto_approve_threshold": 95.0, # High safety default
                "max_detections_history": 20
            }
        }
