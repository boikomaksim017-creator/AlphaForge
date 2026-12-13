"""Working-frame list actions; paths remain stable frame identities."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import QAbstractItemView, QInputDialog, QListWidget, QMenu, QMessageBox
from .frame_names import validate_name
from .i18n import tr


class FrameList(QListWidget):
    def __init__(self, host):
        super().__init__()
        self.host = host
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.open_menu)
        self.itemDoubleClicked.connect(self.rename_item)
        self.rename_shortcut = QShortcut(QKeySequence('F2'), self)
        self.rename_shortcut.setContext(Qt.ShortcutContext.WidgetShortcut)
        self.rename_shortcut.activated.connect(self.rename_current)

    def rename_current(self):
        self.rename_item(self.currentItem())

    def rename_item(self, item):
        host = self.host
        if item is None or (host.worker and host.worker.isRunning()):
            return
        path = host.paths[self.row(item)]
        from pathlib import Path
        value, accepted = QInputDialog.getText(
            self, tr('frame.rename'), tr('frame.name_prompt'),
            text=host.frame_names.get(path, Path(path).stem))
        if not accepted:
            return
        try:
            name = validate_name(value)
        except ValueError:
            QMessageBox.warning(self, tr('frame.rename'), tr('frame.invalid_name'))
            return
        host.history_capture()
        host.frame_names[path] = name
        item.setText(host.frame_label(path))
        host.history_capture()
        host.save_session()

    def open_menu(self, position):
        item = self.itemAt(position)
        if item is None:
            return
        menu = QMenu(self)
        action = menu.addAction(tr('frame.rename'))
        if menu.exec(self.viewport().mapToGlobal(position)) == action:
            self.rename_item(item)

    def dropEvent(self, event):
        host = self.host
        if event.source() is not self or (host.worker and host.worker.isRunning()):
            event.ignore()
            return
        host.history_capture()
        host.remember_view()
        active = host.active_key
        for index, path in enumerate(host.paths):
            self.item(index).setData(Qt.ItemDataRole.UserRole, path)
        blocked = self.blockSignals(True)
        try:
            super().dropEvent(event)
            new_order = [self.item(index).data(Qt.ItemDataRole.UserRole)
                         for index in range(self.count())]
            if new_order != host.paths:
                host.paths = new_order
                host.atlas_state['order'] = list(new_order)
                if active and active[0] == 'frame':
                    row = new_order.index(active[1])
                    self.setCurrentRow(row)
                    if host.preview_index >= 0:
                        host.preview_index = row
        finally:
            self.blockSignals(blocked)
        host.history_capture()
        host.save_session()
