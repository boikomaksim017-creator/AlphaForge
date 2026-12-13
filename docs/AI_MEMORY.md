# AI memory / Память ИИ (0.39.0)

Low memory is the default for new users; saved preferences are preserved. It disables ONNX CPU memory arena and memory pattern, uses two intra-op threads and one inter-op thread, and releases the worker after a job. Balanced retains the worker for 60 seconds; Performance retains it until recycling. Workers recycle after 3/3/12 uncached inferences or when sampled RSS after inference reaches 6144/8192/12288 MiB respectively. These thresholds are not hard limits during inference. The journal reports current and peak child working set in MiB (sampled peak on platforms without a native peak counter). Model download and initialization are combined because rembg handles both internally. Model resolution, alpha composition and result caches remain unchanged. Stop waits for the current frame.

Экономичный режим по умолчанию для новых пользователей; сохранённый выбор не меняется. CPU memory arena и memory pattern отключены, используются два внутриоперационных потока и один межоперационный. Выгрузка после задания. Сбалансированный режим сохраняет процесс 60 секунд, производительный — до перезапуска. Перезапуск после 3/3/12 обработок без кеша или при RSS после обработки от 6144/8192/12288 МиБ соответственно. Это не жёсткие лимиты во время вычислений. Журнал показывает текущую и пиковую память дочернего процесса (на системах без счётчика пика — максимум выборок). Скачивание и инициализация объединены, поскольку выполняются внутри rembg. Разрешение, композиция альфа и кеши не изменены. Остановка ожидает текущий кадр.

## Verification / Проверка

Run install.bat to install psutil, then start.bat. Compare uncached processing of the same six images in each mode, recording journal memory and elapsed time. Rebuild with build.bat and repeat on Windows. Real inference and frozen execution require verification.

Запустите install.bat для установки psutil, затем start.bat. Сравните шесть одинаковых изображений без кеша в каждом режиме по журналу памяти и времени. Пересоберите build.bat и повторите на Windows. Реальный inference и EXE требуют проверки.
