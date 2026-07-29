import json
from pathlib import Path

CONFIG_PATH = Path.home() / ".fish_audio_voice_maker" / "config.json"

DEFAULTS = {
    "api_key": "",
    "reference_id": "",
    "voice_title": "",
    "language": "",
    "self_only": False,
    "speed": "1.00x",
    "volume": "+0.0dB",
    "output_format": "mp3",
    "output_dir": str(Path.home() / "Downloads"),
    "theme": "dark",
}


class Settings:
    def __init__(self):
        self._data = dict(DEFAULTS)
        self._load()

    def _load(self):
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, encoding="utf-8") as f:
                    self._data.update(json.load(f))
            except (json.JSONDecodeError, OSError):
                pass

    def save(self):
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self._data, f, ensure_ascii=False, indent=2)

    def get(self, key: str):
        return self._data.get(key, DEFAULTS.get(key))

    def set(self, key: str, value):
        self._data[key] = value
