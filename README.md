# AlphaForge — 2D Asset Studio

[Русский](README_RU.md) · [Changelog](CHANGELOG.md) · [Contributing](CONTRIBUTING.md)

![AlphaForge logo](alphaforge/assets/logo.png)

A local desktop editor for preparing 2D game assets. Created by **Blindboy007**.
Version 0.39.0 prepares the first public Windows distribution. Windows binaries require final validation.

## Features

- AI and color-based background removal; manual alpha correction.
- Frame cropping, transforms, reference overlays and pivot guides.
- Animation preview, frame ordering, PNG export and sprite atlases.
- Project archives, undo/redo, English and Russian UI and offline help.

## Windows distribution

After publication, download the installer or portable ZIP from [GitHub Releases](https://github.com/boikomaksim017-creator/AlphaForge/releases). Extract the entire portable folder before running AlphaForge.exe. Python is not required for the packaged application. AI models download separately on first use.

## Run from source (Windows)

Install 64-bit Python 3.11 from python.org, then run `install.bat` and `start.bat`.
Alternatively, in Command Prompt:

```bat
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe main.py
```

CPU inference is used by the declared rembg dependency. Internet access is needed to obtain model weights on first use; subsequent inference uses local files. Models are not bundled. English is the default for new settings; language preferences persist. Session data is stored under `%LOCALAPPDATA%/AlphaForge/Session` on Windows. The launcher writes `startup.log` locally.

## Development

Install `requirements-dev.txt` in the same environment and run `python -m pytest -q` and `python -m compileall -q main.py alphaforge tests`.
See [architecture](docs/ARCHITECTURE.md), [coding standards](CODING_STANDARDS.md), [user guide](alphaforge/docs/user_manual_en.html), and [release checklist](docs/RELEASE_CHECKLIST.md).

## License

Original AlphaForge code: [MIT](LICENSE). Dependencies and downloaded model weights have separate terms; see [third-party notices](THIRD_PARTY_NOTICES.md). No Windows executable is included in this source archive.

## Windows builds
See [build instructions](docs/BUILD_WINDOWS.md).
