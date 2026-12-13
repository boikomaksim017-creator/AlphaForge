"""Independent frame copies and list selection operations."""
from copy import deepcopy
from pathlib import Path
import shutil,uuid
from PySide6.QtCore import QItemSelectionModel
from PySide6.QtWidgets import QFileDialog
from .i18n import tr

class ClipboardMixin:
    def selected_rows(self,widget=None):
        widget=self.files if widget is None else widget
        return sorted({widget.row(i) for i in widget.selectedItems()})
    def active_list(self):
        return self.source_files if self.source_path is not None else self.files
    def select_all(self):
        self.active_list().selectAll()
    def deselect(self):
        self.active_list().clearSelection()
        self.views[0].clear_selection()
    def copy_frames(self):
        if self.source_path is not None:
            return
        self.frame_clipboard=[(self.paths[i],deepcopy(self.strokes.get(self.paths[i],[])),self.bg_by_path.get(self.paths[i],False),deepcopy(self.frame_settings.get(self.paths[i],self.frame_defaults))) for i in self.selected_rows()]
    def paste_frames(self):
        if not self.frame_clipboard or (self.worker and self.worker.isRunning()):
            return
        self.history_capture()
        created=[]
        try:
            for p,strokes,bg,settings in self.frame_clipboard:
                src=Path(p)
                dest=Path(self.temp.name)/(src.stem[:80]+'_copy_'+uuid.uuid4().hex[:8]+src.suffix)
                shutil.copyfile(src,dest)
                created.append((str(dest),deepcopy(strokes),bg,deepcopy(settings)))
        except Exception as e:
            self.fail(str(e))
            return
        self.files.blockSignals(True)
        try:
            self.files.clearSelection()
            for p,strokes,bg,settings in created:
                self.paths.append(p)
                self.files.addItem(Path(p).name)
                self.strokes[p]=strokes
                self.bg_by_path[p]=bg
                self.frame_settings[p]=settings
                self.files.item(self.files.count()-1).setSelected(True)
            self.files.setCurrentRow(self.files.count()-1,QItemSelectionModel.NoUpdate)
        finally:
            self.files.blockSignals(False)
        self.select_frame(self.files.currentRow(), preserve_selection=True)
        self.history_capture()
        self.save_session()
    def duplicate_frames(self):
        if self.source_path is None and self.selected_rows():
            self.copy_frames()
            self.paste_frames()
    def export_selected(self):
        if self.source_path is not None:
            return
        rows=self.selected_rows()
        if not rows:
            return
        if len(rows)==1 and rows[0]==self.files.currentRow():
            self.export_one()
            return
        folder=QFileDialog.getExistingDirectory(self,tr('edit.export_selected'),self.last_export)
        if folder:
            self.last_export=folder
            self.launch(folder,selected=rows)
