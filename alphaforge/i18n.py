"""Load UI strings once at startup; Russian is the fallback language."""
import json
import os
import re
from pathlib import Path

LOCALES = Path(__file__).with_name('locales')

def load_catalog(language):
    base = json.loads((LOCALES / 'ru.json').read_text(encoding='utf-8'))
    if language != 'ru' and re.fullmatch(r'[A-Za-z0-9_-]+', language):
        try:
            extra = json.loads((LOCALES / (language + '.json')).read_text(encoding='utf-8'))
            if isinstance(extra, dict):
                base.update({k:v for k,v in extra.items() if k in base and isinstance(v,str) and v.strip()})
        except (OSError, ValueError):
            pass
    return base

from PySide6.QtCore import QSettings
LANGUAGE = QSettings('AlphaForge','Language').value('language', os.environ.get('ALPHAFORGE_LANGUAGE','en'), type=str)
_RU = load_catalog('ru')
_TEXT = load_catalog(LANGUAGE)

def tr(key, **values):
    text = _TEXT.get(key, _RU.get(key, key))
    if not values:
        return text
    try:
        return text.format(**values)
    except (KeyError, ValueError, IndexError, AttributeError):
        return _RU.get(key, key).format(**values)
