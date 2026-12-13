"""Application-level actions, separate from the asset workspace."""
from pathlib import Path
from PySide6.QtGui import QAction, QKeySequence, QPixmap
from PySide6.QtWidgets import QMenuBar, QMessageBox, QDialog, QVBoxLayout, QLabel, QDialogButtonBox
from .i18n import tr
from .tooltips import BUTTONS, FIELDS, VIEW_HELP

class ApplicationMenu(QMenuBar):
    def __init__(self, window):
        super().__init__(window)
        self.setNativeMenuBar(False)
        self.window = window
        file = self.addMenu(tr('menu.file'))
        self.action(file, 'button.new_session', window.new_session, 'Ctrl+N')
        self.action(file, 'project.open', window.open_project, 'Ctrl+O')
        self.action(file, 'project.save', window.save_project, 'Ctrl+S')
        self.action(file, 'project.save_as', lambda:window.save_project(True), 'Ctrl+Shift+S')
        self.recent=file.addMenu(tr('project.recent'))
        self.refresh_recent()
        file.addSeparator()
        self.action(file, 'button.load_source', window.add_source)
        self.action(file, 'button.add_frames', window.add)
        file.addSeparator()
        self.action(file, 'button.export_one', window.export_one)
        self.action(file, 'button.export_all', window.export)
        file.addSeparator()
        self.action(file, 'menu.exit', window.close, 'Alt+F4')
        edit=self.addMenu(tr('edit.menu'))
        self.undo_action=self.action(edit,'edit.undo',window.undo,'Ctrl+Z')
        self.redo_action=self.action(edit,'edit.redo',window.redo,'Ctrl+Y')
        self.redo_action.setShortcuts([QKeySequence('Ctrl+Y'),QKeySequence('Ctrl+Shift+Z')])
        edit.addSeparator()
        for key,fn,shortcut in [('copy',window.copy_frames,'Ctrl+C'),('paste',window.paste_frames,'Ctrl+V'),('duplicate',window.duplicate_frames,'Ctrl+D'),('delete',window.remove,'Delete'),('all',window.select_all,'Ctrl+A'),('none',window.deselect,'Esc')]:
            self.action(edit,'edit.'+key,fn,shortcut)
        edit.setToolTipsVisible(True)
        self.action(file,'edit.export_selected',window.export_selected)
        tools = self.addMenu(tr('menu.tools'))
        self.action(tools, 'button.atlas', window.atlas)
        self.action(tools, 'button.animation', window.animation)
        settings = self.addMenu(tr('menu.settings'))
        self.action(settings, 'workspace.reset', window.workspace.reset_layout)
        from .processing import processor
        from PySide6.QtCore import QSettings
        from PySide6.QtGui import QActionGroup
        memory_store = QSettings('AlphaForge', 'AI')
        mode = memory_store.value('memory_mode', 'low', type=str)
        processor.ai.set_mode(mode if mode in ('low', 'balanced', 'performance') else 'low')
        memory = settings.addMenu(tr('ai.memory'))
        memory_group = QActionGroup(self)
        memory_group.setExclusive(True)

        def change_memory(mode):
            if window.worker and window.worker.isRunning():
                return
            processor.ai.set_mode(mode)
            memory_store.setValue('memory_mode', mode)
            memory_store.sync()

        for mode in ('low', 'balanced', 'performance'):
            action = memory.addAction(tr('ai.memory_' + mode))
            action.setCheckable(True)
            action.setChecked(processor.ai.mode == mode)
            action.setToolTip(tr('ai.memory_' + mode + '_hint'))
            memory_group.addAction(action)
            action.triggered.connect(lambda checked=False, m=mode: change_memory(m))
        memory.setToolTipsVisible(True)
        memory.aboutToShow.connect(lambda: [a.setEnabled(not (window.worker and window.worker.isRunning())) for a in memory_group.actions()])

        def release_memory():
            if window.worker and window.worker.isRunning():
                return
            processor.ai.release()
            window.status.setText(tr('ai.memory_released'))

        self.action(memory, 'ai.memory_release', release_memory)

        from .history_preferences import show_history_preferences
        self.action(settings, 'history.preferences', lambda: show_history_preferences(window))
        self.auto_restore = QAction(tr('window.auto_restore'), self)
        self.auto_restore.setCheckable(True)
        self.auto_restore.setChecked(window.profile_store.value('auto_restore', True, type=bool))
        self.auto_restore.setToolTip(FIELDS['auto_restore'])
        self.auto_restore.toggled.connect(lambda value: window.profile_store.setValue('auto_restore', value))
        settings.addAction(self.auto_restore)
        inspector=QAction(tr('inspector.toggle'),self)
        inspector.setCheckable(True)
        inspector.setChecked(window.preview_store.value('inspector',True,type=bool))
        inspector.setToolTip(tr('inspector.hint'))
        inspector.toggled.connect(window.toggle_inspector)
        settings.addAction(inspector)
        window.toggle_inspector(inspector.isChecked())
        from .i18n import LANGUAGE
        from PySide6.QtCore import QSettings
        from PySide6.QtGui import QActionGroup
        languages=settings.addMenu(tr('menu.language'))
        group=QActionGroup(self)
        group.setExclusive(True)
        store=QSettings('AlphaForge','Language')
        def choose(code):
            store.setValue('language',code)
            store.sync()
            QMessageBox.information(window,tr('menu.language'),tr('menu.restart'))
        for code,label in [('ru','Русский'),('en','English')]:
            action=languages.addAction(label)
            action.setCheckable(True)
            group.addAction(action)
            action.setChecked(code==store.value('language',LANGUAGE,type=str))
            action.triggered.connect(lambda checked=False,c=code:choose(c))
        profiles = settings.addMenu(tr('menu.profiles'))
        self.action(profiles, 'button.save_profile', window.open_profile_manager)
        profiles.setToolTipsVisible(True)
        help_menu = self.addMenu(tr('menu.help'))
        self.action(help_menu, 'manual.title', self.show_user_manual)
        self.action(help_menu, 'menu.controls', self.show_controls)
        self.action(help_menu, 'guide.title', self.show_background_guide)
        self.action(help_menu, 'menu.about', self.show_about)
        for menu in (file, tools, settings, help_menu):
            menu.setToolTipsVisible(True)

    def refresh_recent(self):
        self.recent.clear()
        for path in self.window.recent_projects():
            self.recent.addAction(path, lambda checked=False,p=path:self.window.open_project(p))
        self.recent.setEnabled(bool(self.window.recent_projects()))

    def action(self, menu, key, callback, shortcut=None):
        action = QAction(tr(key), self)
        action.setToolTip(BUTTONS.get(key, tr('help.' + key)))
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda checked=False: callback())
        menu.addAction(action)
        return action

    def show_user_manual(self):
        from .user_help import show_user_manual
        show_user_manual(self.window)

    def show_background_guide(self):
        from .background_help import show_background_help
        show_background_help(self.window)

    def show_controls(self):
        QMessageBox.information(self.window, tr('menu.controls'), VIEW_HELP + '\n\n' + tr('menu.controls_extra'))

    def show_about(self):
        dialog=QDialog(self.window)
        dialog.setWindowTitle(tr('menu.about'))
        layout=QVBoxLayout(dialog)
        logo=QLabel()
        logo.setPixmap(QPixmap(str(Path(__file__).parent/'assets'/'logo.png')).scaledToWidth(360))
        layout.addWidget(logo)
        layout.addWidget(QLabel(tr('menu.about_text')))
        buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()
