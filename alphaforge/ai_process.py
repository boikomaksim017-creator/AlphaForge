"""Isolate native inference allocations in a recyclable spawned process."""
import atexit
import logging
import multiprocessing
import threading
from contextlib import contextmanager

from PIL import Image

LOGGER = logging.getLogger(__name__)


MEMORY_LIMIT_MIB = {'low': 6144, 'balanced': 8192, 'performance': 12288}


def configure_session_options(options, mode):
    """Use conservative CPU allocation settings in low-memory mode."""
    options.enable_cpu_mem_arena = mode != 'low'
    options.enable_mem_pattern = mode != 'low'
    if mode == 'low':
        options.intra_op_num_threads = 2
        options.inter_op_num_threads = 1
    return options


def create_session(model, mode):
    """Construct the rembg session with explicit ONNX options."""
    import onnxruntime
    from rembg.sessions import sessions_class

    options = configure_session_options(onnxruntime.SessionOptions(), mode)
    for session_class in sessions_class:
        if session_class.name() == model:
            return session_class(model, options, providers=['CPUExecutionProvider'])
    raise ValueError(f'Unknown AI model: {model}')


def inference_worker(connection):
    """Only this process imports and owns the native model session."""
    session = None
    active_model = None
    try:
        while True:
            model, size, pixels, mode = connection.recv()
            try:
                if active_model != model:
                    session = None
                    active_model = None
                    connection.send(('loading', None))
                    from rembg import remove
                    connection.send(('initializing', None))
                    session = create_session(model, mode)
                    active_model = model
                connection.send(('processing', None))
                image = Image.frombytes('RGB', size, pixels)
                result = remove(image, session=session).convert('RGBA')
                connection.send(('preparing_result', None))
                connection.send(('result', (result.size, result.tobytes())))
                del image, result
            except Exception as error:
                connection.send(('error', str(error)))
                return
    except (EOFError, BrokenPipeError):
        pass
    finally:
        connection.close()


class AIProcess:
    """Serialize inference, recycle after a bounded number of uncached calls."""

    def __init__(self, target=inference_worker, idle_seconds=60):
        self.target = target
        self.idle_seconds = idle_seconds
        self.mode = 'low'
        self.lock = threading.RLock()
        self.process = None
        self.connection = None
        self.timer = None
        self.calls = 0
        self.peak_mib = 0.0
        self.model = None
        self.batch_depth = 0
        atexit.register(self.release)

    def _cancel_timer(self):
        if self.timer is not None:
            self.timer.cancel()
            self.timer = None

    def release(self):
        with self.lock:
            self._cancel_timer()
            if self.connection is not None:
                self.connection.close()
                self.connection = None
            if self.process is not None:
                self.process.join(0.2)
                if self.process.is_alive():
                    self.process.terminate()
                    self.process.join(2)
                if self.process.is_alive():
                    self.process.kill()
                    self.process.join()
                self.process.close()
                self.process = None
            self.calls = 0
            self.model = None

    def set_mode(self, mode):
        if mode not in ('low', 'balanced', 'performance'):
            raise ValueError('Unknown AI memory mode')
        with self.lock:
            self.release()
            self.mode = mode

    def _idle(self):
        if self.batch_depth:
            return
        if self.mode == 'low':
            self.release()
        elif self.mode == 'balanced' and self.process is not None:
            timer = threading.Timer(self.idle_seconds, self._expire)
            timer.daemon = True
            self.timer = timer
            timer.start()

    def _expire(self):
        with self.lock:
            if self.timer is threading.current_thread():
                self.release()

    @contextmanager
    def batch(self):
        with self.lock:
            self._cancel_timer()
            self.batch_depth += 1
        try:
            yield
        finally:
            with self.lock:
                self.batch_depth -= 1
                self._idle()

    def sample_memory(self):
        """Sample child RSS; Windows also exposes peak working set."""
        import psutil

        try:
            info = psutil.Process(self.process.pid).memory_info()
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            return 0.0
        rss = info.rss / (1024 ** 2)
        peak = getattr(info, 'peak_wset', info.rss) / (1024 ** 2)
        self.peak_mib = max(self.peak_mib, rss, peak)
        return rss

    def infer(self, image, model, notify):
        with self.lock:
            self._cancel_timer()
            limit = 3 if self.mode != 'performance' else 12
            if self.process is not None and (not self.process.is_alive()
                    or self.calls >= limit or self.model != model):
                self.release()
            try:
                if self.process is None:
                    context = multiprocessing.get_context('spawn')
                    parent, child = context.Pipe()
                    process = context.Process(target=self.target, args=(child,), daemon=True)
                    try:
                        process.start()
                    except Exception:
                        parent.close()
                        raise
                    finally:
                        child.close()
                    self.connection, self.process = parent, process
                    self.model = model
                    self.peak_mib = 0.0
                rgb = image.convert('RGB')
                self.connection.send((model, rgb.size, rgb.tobytes(), self.mode))
                while True:
                    self.sample_memory()
                    if not self.connection.poll(0.25):
                        if not self.process.is_alive():
                            raise RuntimeError('AI worker exited unexpectedly')
                        continue
                    stage, payload = self.connection.recv()
                    if stage == 'error':
                        raise RuntimeError(payload)
                    if stage == 'result':
                        size, pixels = payload
                        result = Image.frombytes('RGBA', size, pixels)
                        self.calls += 1
                        LOGGER.info('AI worker PID %s, inference %s', self.process.pid, self.calls)
                        rss = self.sample_memory()
                        LOGGER.info('AI worker RSS %.0f MiB, peak %.0f MiB', rss, self.peak_mib)
                        notify('memory_sample', f'{rss:.0f} / {self.peak_mib:.0f}')
                        if self.calls >= limit or rss >= MEMORY_LIMIT_MIB[self.mode]:
                            notify('releasing', model)
                            self.release()
                        return result
                    notify(stage, model)
            except BaseException:
                self.release()
                raise
            finally:
                self._idle()
