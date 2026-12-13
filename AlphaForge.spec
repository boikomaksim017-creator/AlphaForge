from pathlib import Path
from PyInstaller.utils.hooks import collect_all, copy_metadata

root = Path(SPECPATH)
datas = [(str(root / 'alphaforge' / name), 'alphaforge/' + name)
         for name in ('assets', 'locales', 'docs')]
binaries = []
hiddenimports = []
for package in ('rembg', 'onnxruntime', 'pymatting', 'pooch', 'numba', 'llvmlite'):
    package_data, package_binaries, package_imports = collect_all(package)
    datas += package_data
    binaries += package_binaries
    hiddenimports += package_imports
for distribution in ('rembg', 'onnxruntime', 'numpy', 'scipy', 'Pillow', 'PySide6'):
    datas += copy_metadata(distribution)
a = Analysis(['main.py'], pathex=[str(root)], binaries=binaries, datas=datas,
             hiddenimports=hiddenimports, excludes=['pytest', 'ruff'], noarchive=False)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='AlphaForge',
          console=False, icon=str(root / 'alphaforge/assets/icon.ico'),
          version=str(root / 'windows_version.txt'), upx=False)
coll = COLLECT(exe, a.binaries, a.datas, name='AlphaForge', upx=False)
