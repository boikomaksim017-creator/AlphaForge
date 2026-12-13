"""Non-modal progress display for background processing jobs."""
import time

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QDialog, QLabel, QProgressBar, QPushButton, QVBoxLayout

from .i18n import tr


class ProcessingProgress(QDialog):
    def __init__(self, parent, worker, total):
        super().__init__(parent)
        self.worker = worker
        self.total = total
        self.started = time.monotonic()
        self.stopping = False
        self.setWindowTitle(tr('ai.title'))
        self.setWindowModality(Qt.NonModal)
        self.setWindowFlag(Qt.WindowCloseButtonHint, False)
        layout = QVBoxLayout(self)
        self.frame = QLabel()
        self.stage = QLabel(tr('ai.starting'))
        self.stage.setWordWrap(True)
        self.elapsed = QLabel()
        self.bar = QProgressBar()
        self.bar.setRange(0, total if total > 1 else 0)
        self.stop = QPushButton(tr('ai.stop'))
        self.stop.setVisible(total > 1)
        self.stop.clicked.connect(self.request_stop)
        for widget in (self.frame, self.stage, self.bar, self.elapsed, self.stop):
            layout.addWidget(widget)
        self.setMinimumWidth(420)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_elapsed)
        self.timer.start(250)
        self.update_frame(0, total)
        self.update_elapsed()

    def update_elapsed(self):
        seconds = int(time.monotonic() - self.started)
        self.elapsed.setText(tr('ai.elapsed', seconds=seconds))

    def update_frame(self, completed, total):
        self.frame.setText(tr('ai.frames', completed=completed, total=total))
        if total > 1:
            self.bar.setValue(completed)

    def update_stage(self, text):
        if not self.stopping:
            self.stage.setText(text)

    def request_stop(self):
        self.stopping = True
        self.worker.requestInterruption()
        self.stop.setEnabled(False)
        self.stage.setText(tr('ai.stopping'))

    def reject(self):
        # Escape must not hide an active job.
        pass

    def finish(self):
        self.timer.stop()
        self.hide()
        self.deleteLater()
