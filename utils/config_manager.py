import json
import os
import uuid
from typing import Any, List

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_FILE = os.path.join(_BASE, "livepilot_config.json")

DEFAULT_CONFIG: dict = {
    "obs": {"host": "localhost", "port": 4455, "password": ""},
    "youtube": {"credentials_file": "", "authenticated": False},
    "general": {
        "startup_with_windows": False,
        "theme": "dark",
        "auto_start_scheduler": True,
    },
    "schedule": [],
}


class ConfigManager:
    def __init__(self, config_path: str = CONFIG_FILE):
        self.config_path = config_path
        self.config = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                merged = {**DEFAULT_CONFIG, **data}
                return merged
            except Exception:
                pass
        return {k: v.copy() if isinstance(v, dict) else v for k, v in DEFAULT_CONFIG.items()}

    def save(self):
        os.makedirs(os.path.dirname(os.path.abspath(self.config_path)), exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    # --- OBS ---
    def get_obs(self) -> dict:
        return self.config.get("obs", DEFAULT_CONFIG["obs"])

    def set_obs(self, host: str, port: int, password: str):
        self.config["obs"] = {"host": host, "port": port, "password": password}
        self.save()

    # --- YouTube ---
    def get_youtube(self) -> dict:
        return self.config.get("youtube", DEFAULT_CONFIG["youtube"])

    def set_youtube_credentials(self, path: str):
        self.config.setdefault("youtube", {})["credentials_file"] = path
        self.save()

    # --- Schedule ---
    def get_schedule(self) -> List[dict]:
        return self.config.get("schedule", [])

    def add_live(self, live: dict) -> str:
        live_id = live.get("id") or str(uuid.uuid4())[:8]
        live["id"] = live_id
        self.config.setdefault("schedule", []).append(live)
        self.save()
        return live_id

    def update_live(self, live_id: str, live: dict):
        schedule = self.config.get("schedule", [])
        for i, item in enumerate(schedule):
            if item["id"] == live_id:
                live["id"] = live_id
                schedule[i] = live
                break
        self.save()

    def delete_live(self, live_id: str):
        self.config["schedule"] = [
            l for l in self.config.get("schedule", []) if l["id"] != live_id
        ]
        self.save()

    def toggle_live(self, live_id: str):
        for live in self.config.get("schedule", []):
            if live["id"] == live_id:
                live["enabled"] = not live.get("enabled", True)
                break
        self.save()

    # --- General ---
    def get_general(self) -> dict:
        return self.config.get("general", DEFAULT_CONFIG["general"])

    def set_general(self, key: str, value: Any):
        self.config.setdefault("general", {})[key] = value
        self.save()
