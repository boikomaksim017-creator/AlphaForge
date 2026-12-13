import os
import json
from pathlib import Path

DATA=Path(os.environ.get("LOCALAPPDATA") or Path.home()/".local"/"share")/"AlphaForge"/"Session"
DATA.mkdir(parents=True,exist_ok=True)
AI_CACHE=DATA/"ai_cache"
AI_CACHE.mkdir(exist_ok=True)

class SessionStore:
    def __init__(self, directory=DATA):
        self.directory = directory
    def exists(self):
        return (self.directory / 'session.json').exists()
    def load(self):
        return json.loads((self.directory / 'session.json').read_text(encoding='utf-8'))
    def save(self, data):
        tmp = self.directory / 'session.tmp'
        tmp.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
        os.replace(tmp, self.directory / 'session.json')
