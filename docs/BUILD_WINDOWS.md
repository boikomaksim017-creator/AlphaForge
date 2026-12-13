# Windows build / Сборка Windows

EN: Install Python 3.11 x64 on the build computer only. Run `build.bat` from the repository. The portable ZIP appears in `release/`. Install Inno Setup 6 and open `installer/AlphaForge.iss`, then compile (F9). Alternatively push the source to GitHub and select Actions → Windows distribution → Run workflow; download the artifact from the completed run. No automatic public release is created.

RU: Установите Python 3.11 x64 только на компьютер сборки. Запустите `build.bat`. Портативный ZIP появится в `release/`. Для установщика установите Inno Setup 6, откройте `installer/AlphaForge.iss` и нажмите F9. Или загрузите исходники на GitHub, откройте Actions → Windows distribution → Run workflow и скачайте артефакт завершённой сборки. Публичный релиз автоматически не создаётся.

EN: Extract the entire portable folder; do not move the EXE alone. Models are not bundled; rembg downloads them on first use to its normal user cache. Test on clean Windows without Python, including all models, offline reuse, localization, project loading and export. Unsigned binaries may trigger SmartScreen. Dependency versions are recorded but not locked. Collected license files are preliminary; complete the license audit before public binary distribution.

RU: Распакуйте всю папку, не переносите EXE отдельно. Модели не включены; rembg загружает их при первом использовании в пользовательский кеш. Проверьте на чистой Windows без Python все модели, повторную работу без сети, локализацию, проекты и экспорт. Неподписанные файлы могут вызвать предупреждение SmartScreen. Версии зависимостей записываются, но не зафиксированы заранее. Сбор лицензий предварительный; перед публичным распространением завершите аудит.
