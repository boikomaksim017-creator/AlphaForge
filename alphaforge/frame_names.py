"""Portable frame names and collision-safe export paths."""
from pathlib import Path
import re


def validate_name(value: str) -> str:
    name = value.strip()
    if name.lower().endswith('.png'):
        name = name[:-4]
    reserved = {'CON', 'PRN', 'AUX', 'NUL', 'CONIN$', 'CONOUT$'}
    reserved.update(f'{prefix}{number}' for prefix in ('COM', 'LPT') for number in '123456789¹²³')
    if (not name or len(name) > 120 or name.endswith(('.', ' '))
            or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
            or name.split('.')[0].upper() in reserved):
        raise ValueError('Invalid frame name')
    return name


def export_stem(path: str, names: dict[str, str]) -> str:
    if path in names:
        return validate_name(names[path])
    return Path(path).stem + '_processed'


def save_unique_png(image, folder: str, stem: str) -> Path:
    """Reserve the destination exclusively, including concurrent exports."""
    number = 1
    while True:
        suffix = '' if number == 1 else f'_{number}'
        destination = Path(folder) / f'{stem}{suffix}.png'
        try:
            stream = destination.open('xb')
        except FileExistsError:
            number += 1
            continue
        try:
            with stream:
                image.save(stream, format='PNG')
        except Exception:
            destination.unlink(missing_ok=True)
            raise
        return destination
