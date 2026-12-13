import time
import unittest
from PIL import Image
from alphaforge.ai_process import AIProcess


def fake_worker(connection):
    try:
        while True:
            model, size, pixels, mode = connection.recv()
            image = Image.frombytes('RGB', size, pixels).convert('RGBA')
            connection.send(('result', (size, image.tobytes())))
    except EOFError:
        pass
    finally:
        connection.close()


class ProcessTests(unittest.TestCase):
    def test_recycle_and_idle(self):
        ai = AIProcess(fake_worker, idle_seconds=0.1)
        ai.set_mode("balanced")
        self.addCleanup(ai.release)
        image = Image.new('RGB', (2, 2))
        with ai.batch():
            for _ in range(3):
                self.assertEqual(ai.infer(image, 'fake', lambda *args: None).size, image.size)
            self.assertIsNone(ai.process)
            ai.infer(image, 'fake', lambda *args: None)
            self.assertIsNotNone(ai.process)
        deadline = time.monotonic() + 5
        while ai.process is not None and time.monotonic() < deadline:
            time.sleep(0.05)
        self.assertIsNone(ai.process)

    def test_low_releases_after_batch(self):
        ai = AIProcess(fake_worker)
        self.addCleanup(ai.release)
        ai.set_mode('low')
        with ai.batch():
            ai.infer(Image.new('RGB', (1, 1)), 'fake', lambda *args: None)
            self.assertIsNotNone(ai.process)
        self.assertIsNone(ai.process)

    def test_runtime_options(self):
        from types import SimpleNamespace
        from alphaforge.ai_process import configure_session_options
        low = configure_session_options(SimpleNamespace(), 'low')
        self.assertFalse(low.enable_cpu_mem_arena)
        self.assertFalse(low.enable_mem_pattern)
        self.assertEqual(low.intra_op_num_threads, 2)
        for mode in ('balanced', 'performance'):
            options = configure_session_options(SimpleNamespace(), mode)
            self.assertTrue(options.enable_cpu_mem_arena)
            self.assertTrue(options.enable_mem_pattern)

    def test_memory_threshold_recycles(self):
        from unittest.mock import patch
        ai = AIProcess(fake_worker)
        self.addCleanup(ai.release)
        ai.set_mode('balanced')
        with ai.batch(), patch.object(ai, 'sample_memory', return_value=9000):
            ai.infer(Image.new('RGB', (1, 1)), 'fake', lambda *args: None)
            self.assertIsNone(ai.process)
