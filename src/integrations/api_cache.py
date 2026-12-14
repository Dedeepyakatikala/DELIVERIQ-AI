from pathlib import Path
import hashlib
import json
import time


class JsonCache:
    def __init__(self, directory: str = '.cache/api', ttl_seconds: int = 86400):
        self.directory = Path(directory)
        self.directory.mkdir(parents=True, exist_ok=True)
        self.ttl_seconds = ttl_seconds

    def get(self, key: str):
        path = self.directory / (hashlib.sha256(key.encode()).hexdigest() + '.json')
        if not path.exists() or time.time() - path.stat().st_mtime > self.ttl_seconds:
            return None
        try:
            return json.loads(path.read_text(encoding='utf-8'))
        except (OSError, json.JSONDecodeError):
            return None

    def set(self, key: str, value: dict) -> None:
        path = self.directory / (hashlib.sha256(key.encode()).hexdigest() + '.json')
        path.write_text(json.dumps(value), encoding='utf-8')
