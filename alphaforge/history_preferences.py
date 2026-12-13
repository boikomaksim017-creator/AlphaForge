"""Application-wide history preferences and their settings dialog."""
from dataclasses import dataclass

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QFormLayout, QLabel, QSpinBox,
)

from .i18n import tr

MIB = 1024 * 1024
DEFAULT_MEMORY_MIB = 256
DEFAULT_ACTION_LIMIT = 2000
MAX_MEMORY_MIB = 8192
MAX_ACTION_LIMIT = 100000


@dataclass(frozen=True)
class HistoryPreferences:
    memory_mib: int = DEFAULT_MEMORY_MIB
    action_limit: int = DEFAULT_ACTION_LIMIT

    @property
    def budget_bytes(self) -> int:
        return self.memory_mib * MIB


def load_history_preferences() -> HistoryPreferences:
    store = QSettings('AlphaForge', 'History')
    memory = store.value('memory_mib', DEFAULT_MEMORY_MIB, type=int)
    actions = store.value('action_limit', DEFAULT_ACTION_LIMIT, type=int)
    return HistoryPreferences(
        max(1, min(MAX_MEMORY_MIB, memory)),
        max(1, min(MAX_ACTION_LIMIT, actions)),
    )


def show_history_preferences(window) -> None:
    preferences = load_history_preferences()
    dialog = QDialog(window)
    dialog.setWindowTitle(tr('history.preferences'))
    layout = QFormLayout(dialog)
    memory = QSpinBox(dialog)
    memory.setRange(1, MAX_MEMORY_MIB)
    memory.setValue(preferences.memory_mib)
    memory.setSuffix(' MiB')
    actions = QSpinBox(dialog)
    actions.setRange(1, MAX_ACTION_LIMIT)
    actions.setValue(preferences.action_limit)
    memory.setToolTip(tr("help.history.memory"))
    actions.setToolTip(tr("help.history.actions"))
    layout.addRow(tr('history.memory'), memory)
    layout.addRow(tr('history.actions'), actions)
    usage = QLabel(tr('history.usage', used=f'{window.history.used / MIB:.2f}'))
    layout.addRow(usage)
    explanation = QLabel(tr('history.explanation'))
    explanation.setWordWrap(True)
    layout.addRow(explanation)
    buttons = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        | QDialogButtonBox.StandardButton.RestoreDefaults
    )

    def restore_defaults() -> None:
        memory.setValue(DEFAULT_MEMORY_MIB)
        actions.setValue(DEFAULT_ACTION_LIMIT)

    buttons.button(QDialogButtonBox.StandardButton.RestoreDefaults).clicked.connect(restore_defaults)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addRow(buttons)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    store = QSettings('AlphaForge', 'History')
    store.setValue('memory_mib', memory.value())
    store.setValue('action_limit', actions.value())
    store.sync()
    window.history.configure(actions.value(), memory.value() * MIB)
    window.history_actions()
