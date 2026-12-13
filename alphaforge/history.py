"""Reversible metadata deltas; no session reload on undo."""
from copy import deepcopy
import pickle
from pathlib import Path
from PySide6.QtWidgets import QCheckBox,QComboBox
from PIL import Image


from .history_core import History
from .history_preferences import load_history_preferences


class HistoryMixin:
    def history_state(self):
        d=self.session_data()
        for k in ('geometry','views','active','last_export','animation'):
            d.pop(k,None)
        d['settings'].pop('bg',None)
        for n in self.frame_controls:
            d['settings'].pop(n,None)
        view = self.views[0]
        selection = view.selection
        d['crop_editor'] = {
            'key': self.active_key if selection is not None else None,
            'rect': None if selection is None else list(selection.getRect()),
            'keep': view.keep_crop,
            'lock': view.lock_crop,
        }
        d['alignment_editor'] = self.alignment.snapshot()
        return d
    def history_reset(self):
        preferences = load_history_preferences()
        self.history = History(preferences.action_limit, preferences.budget_bytes)
        self.history.record(self.history_state())
        self.history_actions()
    def history_actions(self):
        if hasattr(self,'app_menu') and hasattr(self.app_menu,'undo_action'):
            self.app_menu.undo_action.setEnabled(bool(self.history.past))
            self.app_menu.redo_action.setEnabled(bool(self.history.future))
    def history_capture(self):
        if self.restoring or self.history_busy or self.painting:
            return
        self.history.record(self.history_state())
        self.history_actions()
    def history_schedule(self,*args):
        if not self.restoring and not self.history_busy:
            self.history_timer.start(0)
    def history_move(self,redo=False):
        if self.worker and self.worker.isRunning():
            return
        self.brush_output_timer.stop()
        self.flush_brush_display()
        self.live_brush=None
        self.history_timer.stop()
        self.history_capture()
        before=self.history.current
        # Keep a snapshot only for comparing affected fields, not in history.
        before=deepcopy(before)
        d=self.history.step(redo)
        if d is None:
            return
        self.history_busy=True
        self.restoring=True
        try:
            active=self.active_key
            self.remember_view()
            structural=any(before[k]!=d[k] for k in ('paths','sources'))
            self.frame_settings=d['frame_settings']
            self.frame_names = d.get('frame_names', {})
            self.bg_by_path=d['bg_by_path']
            self.strokes=d['strokes']
            self.atlas_state=d['atlas']
            for name in self.controls():
                if name not in d['settings'] or before['settings'].get(name)==d['settings'][name]:
                    continue
                w=getattr(self,name)
                v=d['settings'][name]
                if isinstance(w,QCheckBox):
                    w.setChecked(v)
                elif isinstance(w,QComboBox):
                    w.setCurrentIndex(v)
                else:
                    w.setValue(v)
            # Profile selection can change dependent controls; restore exact values.
            if before['settings'].get('profile')!=d['settings'].get('profile'):
                self.w.setValue(d['settings']['w'])
                self.h.setValue(d['settings']['h'])
                self.mode.setCurrentIndex(d['settings']['mode'])
            self.set_brush_color(d['settings']['brush_color'])
            if structural:
                for attr,widget in [('sources',self.source_files),('paths',self.files)]:
                    if getattr(self,attr)==d[attr]:
                        continue
                    widget.blockSignals(True)
                    widget.clear()
                    setattr(self,attr,d[attr])
                    widget.addItems([self.frame_label(p) if attr == "paths" else Path(p).name for p in d[attr]])
                    widget.blockSignals(False)
                if not active or active[1] not in (self.sources if active[0]=='source' else self.paths):
                    active=('frame',self.paths[0]) if self.paths else ('source',self.sources[0]) if self.sources else None
                for kind,widget,paths in [('source',self.source_files,self.sources),('frame',self.files,self.paths)]:
                    widget.blockSignals(True)
                    widget.setCurrentRow(paths.index(active[1]) if active and active[0]==kind else -1)
                    widget.blockSignals(False)
            for index, path in enumerate(self.paths):
                self.files.item(index).setText(self.frame_label(path))
            if active and active[0]=='frame':
                self.load_frame_settings(active[1])
            self.alignment.restore(d['alignment_editor'])
            self.alignment_controls.sync_from_state()
            self.crop_controls.restore_options(d['crop_editor'])
            self.sync_bg()
            if active!=self.active_key:
                if active and active[0]=='source':
                    self.select_source(self.sources.index(active[1]))
                elif active:
                    self.select_frame(self.paths.index(active[1]))
                else:
                    self.active_key=None
                    self.source_path=None
                    self.ready_view=False
                    self.preview_index=-1
                    self.orig=self.masked=self.output=None
                    for v in self.views:
                        v.display(Image.new('RGBA',(1,1)))
            elif active and active[0]=='frame':
                self.preview_index=self.files.currentRow()
                processing=('resize_check','filter','w','h','mode','force','solid','cut','edge','anchor','content_scale','fit_mode')
                if structural or before['frame_settings']!=d['frame_settings'] or any(before['settings'].get(k)!=d['settings'].get(k) for k in processing) or before['strokes']!=d['strokes'] or before['bg_by_path']!=d['bg_by_path']:
                    self.preview()
            crop = d['crop_editor']
            if self.views[0].crop_mode and (crop['key'] is None or crop['key'] == self.active_key):
                self.crop_controls.restore_selection(crop['rect'])
        finally:
            self.restoring=False
            self.history_busy=False
            self.history_actions()
            self.update_project_title()
    def undo(self):
        self.history_move()
    def redo(self):
        self.history_move(True)
    def stroke_begin(self):
        if self.history_timer.isActive():
            self.history_timer.stop()
            self.history_capture()
        self.painting=True
        i=self.files.currentRow()
        self.stroke_path=self.paths[i] if 0<=i<len(self.paths) and self.source_path is None else None
        self.stroke_offset=len(self.strokes.get(self.stroke_path,[]))
    def stroke_end(self):
        if not self.painting:
            return
        self.painting=False
        path=self.stroke_path
        strokes=self.strokes.get(path,[])
        if path is not None and len(strokes)>self.stroke_offset:
            h=self.history
            current=h.current['strokes']
            offset=self.stroke_offset
            tail=deepcopy(strokes[offset:])
            if path in current:
                delta=[(('strokes',path),'tail',(offset,[]),(offset,tail))]
                current[path].extend(tail)
            else:
                delta=[(('strokes',path),'key',(False,None),(True,tail))]
                current[path]=tail
            blob=pickle.dumps(delta,protocol=4)
            h.used-=sum(map(len,h.future))
            h.future.clear()
            h.past.append(blob)
            h.used+=len(blob)
            h.trim()
            self.history_actions()
        if getattr(self,'brush_dirty',False) and not self.brush_display_timer.isActive():
            self.brush_display_timer.start(16)
