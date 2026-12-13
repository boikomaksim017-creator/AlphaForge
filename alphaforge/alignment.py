"""Editor-only reference overlay and shared alignment controls."""
from PySide6.QtCore import QPointF, QRectF, QSignalBlocker, Qt, Signal
from io import BytesIO
from PySide6.QtGui import QColor, QImage, QPen, QPixmap
from PySide6.QtWidgets import QCheckBox, QFormLayout, QLabel, QPushButton, QSpinBox, QWidget

from .alignment_geometry import reference_origin
from .i18n import tr


class AlignmentState:
    def __init__(self) -> None:
        self.reference = None
        self.reference_bytes = None
        self.enabled = False
        self.opacity = 40
        self.pivot = (50, 100)
        self.guides = False

    def capture(self, image) -> None:
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        self.reference_bytes = buffer.getvalue()
        rgba = image.convert('RGBA')
        qt_image = QImage(rgba.tobytes(), rgba.width, rgba.height, QImage.Format_RGBA8888)
        self.reference = QPixmap.fromImage(qt_image.copy())
        self.enabled = True
        self.guides = True

    def snapshot(self) -> dict:
        return {'reference': self.reference_bytes, 'pivot': self.pivot}

    def restore(self, state: dict) -> None:
        self.pivot = tuple(state['pivot'])
        if self.reference_bytes != state['reference']:
            self.reference_bytes = state['reference']
            self.reference = None
            if self.reference_bytes is not None:
                pixmap = QPixmap()
                pixmap.loadFromData(self.reference_bytes, 'PNG')
                self.reference = pixmap
                self.enabled = True
                self.guides = True

    def draw(self, painter, target: QRectF) -> None:
        if target.isEmpty():
            return
        painter.save()
        painter.setClipRect(target, Qt.IntersectClip)
        if self.enabled and self.reference is not None:
            offset = reference_origin((target.width(), target.height()),
                                      (self.reference.width(), self.reference.height()), self.pivot)
            painter.setOpacity(self.opacity / 100)
            painter.drawPixmap(target.topLeft() + QPointF(*offset), self.reference)
            painter.setOpacity(1)
        if self.guides:
            x = target.left() + target.width() * self.pivot[0] / 100
            y = target.top() + target.height() * self.pivot[1] / 100
            pen = QPen(QColor('#e5a450'))
            pen.setCosmetic(True)
            pen.setStyle(Qt.DashLine)
            painter.setPen(pen)
            painter.drawLine(QPointF(x, target.top()), QPointF(x, target.bottom()))
            painter.drawLine(QPointF(target.left(), y), QPointF(target.right(), y))
        painter.restore()


class AlignmentControls(QWidget):
    edited = Signal()
    def __init__(self, state: AlignmentState, view, capture_image) -> None:
        super().__init__()
        self.state = state
        self.view = view
        self.capture_image = capture_image
        layout = QFormLayout(self)
        self.capture_button = QPushButton(tr('alignment.capture'))
        self.capture_button.clicked.connect(self.capture)
        layout.addRow(self.capture_button)
        self.status = QLabel()
        layout.addRow(self.status)
        self.enabled = QCheckBox(tr('alignment.enabled'))
        self.guides = QCheckBox(tr('alignment.guides'))
        self.enabled.setChecked(state.enabled)
        self.guides.setChecked(state.guides)
        layout.addRow(self.enabled)
        layout.addRow(self.guides)
        self.opacity = self.percent_field(state.opacity)
        self.pivot_x = self.percent_field(state.pivot[0])
        self.pivot_y = self.percent_field(state.pivot[1])
        layout.addRow(tr('alignment.opacity'), self.opacity)
        layout.addRow(tr('alignment.x'), self.pivot_x)
        layout.addRow(tr('alignment.y'), self.pivot_y)
        for control in (self.opacity, self.pivot_x, self.pivot_y):
            control.valueChanged.connect(self.update_state)
        self.enabled.toggled.connect(self.update_state)
        self.guides.toggled.connect(self.update_state)
        clear = QPushButton(tr('alignment.clear'))
        clear.clicked.connect(self.clear)
        layout.addRow(clear)
        self.update_status()
        for control, key in ((self.capture_button, 'capture'), (clear, 'clear'),
                             (self.enabled, 'enabled'), (self.guides, 'guides'),
                             (self.opacity, 'opacity'), (self.pivot_x, 'x'), (self.pivot_y, 'y')):
            control.setToolTip(tr('help.alignment.' + key))

    @staticmethod
    def percent_field(value: int) -> QSpinBox:
        field = QSpinBox()
        field.setRange(0, 100)
        field.setSuffix(' %')
        field.setKeyboardTracking(False)
        field.setValue(value)
        return field

    def sync_from_state(self) -> None:
        with QSignalBlocker(self.enabled), QSignalBlocker(self.guides), QSignalBlocker(self.opacity), QSignalBlocker(self.pivot_x), QSignalBlocker(self.pivot_y):
            self.enabled.setChecked(self.state.enabled)
            self.guides.setChecked(self.state.guides)
            self.opacity.setValue(self.state.opacity)
            self.pivot_x.setValue(self.state.pivot[0])
            self.pivot_y.setValue(self.state.pivot[1])
        self.update_status()
        self.view.viewport().update()

    def update_status(self) -> None:
        reference = self.state.reference
        self.status.setText(tr('alignment.empty') if reference is None else
                            f'{reference.width()} × {reference.height()} px')

    def capture(self) -> None:
        image = self.capture_image()
        if image is None:
            self.status.setText(tr('alignment.missing'))
            return
        self.state.capture(image)
        self.enabled.setChecked(True)
        self.guides.setChecked(True)
        self.update_status()
        self.update_state()

    def clear(self) -> None:
        self.state.reference = None
        self.state.reference_bytes = None
        self.edited.emit()
        self.update_status()
        self.view.viewport().update()

    def update_state(self) -> None:
        self.state.enabled = self.enabled.isChecked()
        self.state.guides = self.guides.isChecked()
        self.state.opacity = self.opacity.value()
        self.state.pivot = (self.pivot_x.value(), self.pivot_y.value())
        self.edited.emit()
        self.view.viewport().update()
