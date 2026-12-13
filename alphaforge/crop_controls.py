"""Inspector controls for reusable crop selections."""
from PySide6.QtCore import QSignalBlocker, QRectF
from PySide6.QtWidgets import QCheckBox, QFormLayout, QSpinBox, QWidget

from .i18n import tr
from .preview import Preview


class CropControls(QWidget):
    def __init__(self, preview: Preview, crop_toggle: QCheckBox) -> None:
        super().__init__()
        self.preview = preview
        layout = QFormLayout(self)
        self.width = QSpinBox()
        self.height = QSpinBox()
        for control in (self.width, self.height):
            control.setRange(1, 1000000)
            control.setKeyboardTracking(False)
            control.setSuffix(" px")
            control.valueChanged.connect(self.resize_selection)
        layout.addRow(tr("crop.width"), self.width)
        layout.addRow(tr("crop.height"), self.height)
        self.keep = QCheckBox(tr("crop.keep"))
        self.lock = QCheckBox(tr("crop.lock"))
        self.anchor = QCheckBox(tr("crop.anchor"))
        for control in (self.keep, self.lock, self.anchor):
            layout.addRow(control)
        self.keep.toggled.connect(self.update_options)
        self.lock.toggled.connect(self.update_options)
        self.anchor.toggled.connect(self.update_options)
        preview.crop_size_changed.connect(self.sync_size)
        crop_toggle.toggled.connect(self.setEnabled)
        self.setEnabled(crop_toggle.isChecked())
        for control, key in ((self.width, 'width'), (self.height, 'height'),
                             (self.keep, 'keep'), (self.lock, 'lock'), (self.anchor, 'anchor')):
            control.setToolTip(tr('help.crop.' + key))

    def restore_options(self, state: dict) -> None:
        with QSignalBlocker(self.keep), QSignalBlocker(self.lock):
            self.keep.setChecked(state['keep'])
            self.lock.setChecked(state['lock'])
        self.update_options()

    def restore_selection(self, rect) -> None:
        if rect is None:
            self.preview.clear_selection()
        else:
            self.preview.update_selection(QRectF(*rect))

    def update_options(self) -> None:
        self.preview.keep_crop = self.keep.isChecked()
        self.preview.lock_crop = self.lock.isChecked()
        self.preview.show_crop_anchor = self.anchor.isChecked()
        self.width.setEnabled(not self.lock.isChecked())
        self.height.setEnabled(not self.lock.isChecked())
        self.preview.viewport().update()
        self.preview.crop_edited.emit()

    def sync_size(self, width: int, height: int) -> None:
        with QSignalBlocker(self.width), QSignalBlocker(self.height):
            self.width.setMaximum(self.preview.im.width)
            self.height.setMaximum(self.preview.im.height)
            self.width.setValue(max(1, width))
            self.height.setValue(max(1, height))

    def resize_selection(self) -> None:
        if not self.preview.crop_mode or self.preview.im is None:
            return
        selection = self.preview.selection
        x = int(selection.x()) if selection else 0
        y = int(selection.y()) if selection else 0
        self.preview.move_crop(x, y, min(self.width.value(), self.preview.im.width),
                               min(self.height.value(), self.preview.im.height))
        self.preview.crop_edited.emit()
