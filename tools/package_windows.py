"""Collect installed license metadata and create a portable archive."""
from importlib.metadata import distributions
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / 'dist' / 'AlphaForge'
RELEASE = ROOT / 'release'


def main():
    if not (BUNDLE / 'AlphaForge.exe').is_file():
        raise FileNotFoundError('Build AlphaForge.exe first')
    RELEASE.mkdir(exist_ok=True)
    for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md', 'README.md', 'README_RU.md'):
        shutil.copy2(ROOT / name, BUNDLE / name)
    notices = BUNDLE / 'third_party_licenses'
    notices.mkdir(exist_ok=True)
    for distribution in distributions():
        name = distribution.metadata['Name']
        for entry in distribution.files or ():
            if '.dist-info/' not in str(entry).replace('\\', '/'):
                continue
            if not any(word in entry.name.lower() for word in ('license', 'licence', 'notice', 'copying', 'copyright')):
                continue
            source = distribution.locate_file(entry)
            if source.is_file():
                target = notices / name / Path(str(entry)).name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
    with (BUNDLE / 'build-dependencies.txt').open('w', encoding='utf-8') as output:
        subprocess.run([sys.executable, '-m', 'pip', 'freeze'], stdout=output, check=True)
    shutil.make_archive(str(RELEASE / 'AlphaForge_0.39.0_Windows_x64_Portable'),
                        'zip', BUNDLE.parent, BUNDLE.name)


if __name__ == '__main__':
    main()
