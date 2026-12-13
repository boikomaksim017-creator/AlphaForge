"""Resizable workspace panels and persistent preview presentation."""
from PySide6.QtCore import QEvent, QSettings, Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox,
    QSplitter, QVBoxLayout, QWidget,
)

from .i18n import tr


class Workspace(QWidget):
    """Keep the same preview widgets alive in every layout mode."""

    def __init__(self, left_panel, mask_panel, result_view, inspector, parent=None):
        super().__init__(parent)
        self.store = QSettings('AlphaForge', 'Workspace')
        self.result_view = result_view
        self.mask_panel = mask_panel
        self.mode = 'compact'
        self.compact_size = (240, 260)
        self.outer = QSplitter(Qt.Horizontal)
        self.center = QSplitter(Qt.Horizontal)
        self.outer.setChildrenCollapsible(False)
        self.center.setChildrenCollapsible(False)
        self.outer.setHandleWidth(7)
        self.center.setHandleWidth(7)
        left_panel.setMinimumWidth(180)
        left_panel.setMaximumWidth(500)
        inspector.setMinimumWidth(280)
        inspector.setMaximumWidth(600)
        self.center.setMinimumWidth(240)
        self.outer.addWidget(left_panel)
        self.outer.addWidget(self.center)
        self.outer.addWidget(inspector)
        self.outer.setStretchFactor(1, 1)
        self.center.addWidget(mask_panel)
        self.center.setStretchFactor(0, 1)
        self.result_panel = QWidget(mask_panel)
        self.result_panel.setObjectName('workspaceResult')
        self.result_panel.setStyleSheet('QWidget#workspaceResult { background: #292e35; border: 1px solid #626b75; }')
        result_layout = QVBoxLayout(self.result_panel)
        result_layout.setContentsMargins(4, 4, 4, 4)
        header = QHBoxLayout()
        self.result_title = QLabel(tr('window.result'))
        header.addWidget(self.result_title, 1)
        self.expand_button = QPushButton('↔')
        self.expand_button.setToolTip(tr('workspace.expand_help'))
        self.expand_button.clicked.connect(self.toggle_expanded)
        header.addWidget(self.expand_button)
        hide_button = QPushButton('−')
        hide_button.setToolTip(tr('workspace.hide_help'))
        hide_button.clicked.connect(self.hide_preview)
        header.addWidget(hide_button)
        result_layout.addLayout(header)
        result_layout.addWidget(result_view, 1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        toolbar = QHBoxLayout()
        toolbar.addStretch(1)
        toolbar.addWidget(QLabel(tr('workspace.preview_mode')))
        self.mode_selector = QComboBox()
        for mode in ('compact', 'split', 'hidden'):
            self.mode_selector.addItem(tr('workspace.' + mode), mode)
        self.mode_selector.setToolTip(tr('workspace.mode_help'))
        toolbar.addWidget(self.mode_selector)
        self.compact_width = QSpinBox()
        self.compact_height = QSpinBox()
        for control, minimum, value, key in (
            (self.compact_width, 160, 240, 'width'),
            (self.compact_height, 140, 260, 'height'),
        ):
            control.setRange(minimum, 500)
            control.setValue(value)
            control.setSuffix(' px')
            control.setToolTip(tr('workspace.' + key))
            control.valueChanged.connect(self.resize_compact)
            toolbar.addWidget(control)
        layout.addLayout(toolbar)
        layout.addWidget(self.outer, 1)
        self.mask_panel.installEventFilter(self)
        self.result_title.installEventFilter(self)
        self.mode_selector.currentIndexChanged.connect(self.change_mode)
        self.outer.splitterMoved.connect(self.save_layout)
        self.center.splitterMoved.connect(self.save_layout)
        self.restore_layout()

    def restore_layout(self):
        self.outer.setSizes([260, 650, 360])
        saved = self.store.value('outer')
        if saved is not None:
            self.outer.restoreState(saved)
        self.compact_size = (
            self.store.value('compact_width', 240, type=int),
            self.store.value('compact_height', 260, type=int),
        )
        for control, value in zip((self.compact_width, self.compact_height), self.compact_size):
            control.blockSignals(True)
            control.setValue(value)
            control.blockSignals(False)
        self.set_mode(self.store.value('mode', 'compact', type=str))
        self.change_mode()

    def save_layout(self, *_):
        self.store.setValue('outer', self.outer.saveState())
        self.store.setValue('mode', self.mode)
        self.store.setValue('compact_width', self.compact_size[0])
        self.store.setValue('compact_height', self.compact_size[1])
        if self.mode == 'split':
            self.store.setValue('center', self.center.saveState())

    def set_mode(self, mode):
        index = self.mode_selector.findData(mode)
        self.mode_selector.setCurrentIndex(max(0, index))

    def toggle_expanded(self):
        self.set_mode('compact' if self.mode == 'split' else 'split')

    def hide_preview(self):
        self.set_mode('hidden')

    def change_mode(self, *_):
        mode = self.mode_selector.currentData()
        if self.mode == 'split':
            self.save_layout()
        self.mode = mode
        self.compact_width.setVisible(mode == 'compact')
        self.compact_height.setVisible(mode == 'compact')
        self.result_panel.hide()
        if mode == 'split':
            self.result_panel.setMinimumSize(160, 120)
            self.result_panel.setMaximumSize(16777215, 16777215)
            self.center.addWidget(self.result_panel)
            self.center.setSizes([650, 300])
            saved = self.store.value('center')
            if saved is not None:
                self.center.restoreState(saved)
            self.result_panel.show()
        else:
            self.result_panel.setParent(self.mask_panel)
            self.result_panel.setMinimumSize(0, 0)
            self.result_panel.setMaximumSize(500, 500)
            if mode == 'compact':
                self.position_compact()
                self.result_panel.show()
                self.result_panel.raise_()
        self.save_layout()

    def position_compact(self):
        width = min(max(160, self.compact_size[0]), max(1, self.mask_panel.width() - 16))
        height = min(max(140, self.compact_size[1]), max(1, self.mask_panel.height() - 36))
        self.result_panel.setGeometry(
            max(0, self.mask_panel.width() - width - 8),
            max(0, self.mask_panel.height() - height - 8), width, height,
        )

    def eventFilter(self, watched, event):
        if watched is self.mask_panel and event.type() == QEvent.Resize and self.mode == 'compact':
            self.position_compact()
        if watched is self.result_title and event.type() == QEvent.MouseButtonDblClick:
            self.toggle_expanded()
            return True
        return super().eventFilter(watched, event)

    def resize_compact(self, *_):
        self.compact_size = (self.compact_width.value(), self.compact_height.value())
        if self.mode == 'compact':
            self.position_compact()
        self.save_layout()

    def reset_layout(self):
        self.set_mode('compact')
        self.store.clear()
        self.compact_width.setValue(240)
        self.compact_height.setValue(260)
        self.compact_size = (240, 260)
        self.outer.setSizes([260, 650, 360])
        self.set_mode('compact')
        self.position_compact()
        self.save_layout()
