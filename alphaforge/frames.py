from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview
import uuid
from .storage import DATA

class FramesMixin:
    frame_controls=('profile','w','h','resize_check','filter','mode','force','bg_method','bg_color','bg_tolerance','bg_protect','bg_holes','bg_smooth','solid','cut','edge','anchor','content_scale','fit_mode','transform_x','transform_y','transform_dx','transform_dy')
    def frame_label(self, path: str) -> str:
        return self.frame_names.get(path, Path(path).name)

    def read_frame_settings(self):
        return {n: (w.isChecked() if isinstance(w,QCheckBox) else w.currentIndex() if isinstance(w,QComboBox) else w.value()) for n in self.frame_controls for w in [getattr(self,n)]}
    def store_frame_settings(self,*args):
        if not self.restoring and self.active_key and self.active_key[0]=='frame':
            self.frame_settings[self.active_key[1]]=self.read_frame_settings()
    def load_frame_settings(self,p):
        d=self.frame_settings.setdefault(p,dict(self.frame_defaults))
        old=self.restoring
        self.restoring=True
        try:
            for n in self.frame_controls:
                w=getattr(self,n)
                v=d.get(n,self.frame_defaults[n])
                blocked=w.blockSignals(True)
                if isinstance(w,QCheckBox):
                    w.setChecked(v)
                elif isinstance(w,QComboBox):
                    w.setCurrentIndex(v)
                else:
                    w.setValue(v)
                w.blockSignals(blocked)
        finally:
            self.restoring=old
        self.sync_profile_label()
        self.bg_visibility()
        self.fit_visibility()
    def copy_settings(self):
        rows=self.selected_rows()
        if self.source_path is not None or len(rows)!=1:
            return
        self.store_frame_settings()
        p=self.paths[rows[0]]
        self.settings_clipboard=(dict(self.frame_settings.get(p,self.frame_defaults)),self.bg_by_path.get(p,False))
        self.status.setText(tr('frame.settings_copied'))
    def paste_settings(self):
        rows=self.selected_rows()
        data=getattr(self,'settings_clipboard',None)
        if self.source_path is not None or not rows or data is None:
            return
        self.history_capture()
        for i in rows:
            p=self.paths[i]
            self.frame_settings[p]=dict(data[0])
            self.bg_by_path[p]=data[1]
        self.finish_settings_batch()
    def scale_all(self):
        if not self.paths or self.source_path is not None:
            return
        value,ok=QInputDialog.getInt(self,tr('frame.scale_all'),tr('frame.content_scale'),self.transform_x.value(),1,1600,1)
        if not ok:
            return
        self.history_capture()
        for p in self.paths:
            self.frame_settings.setdefault(p,dict(self.frame_defaults)).update(transform_x=value,transform_y=value)
        self.finish_settings_batch()
    def finish_settings_batch(self):
        if self.active_key and self.active_key[0]=='frame':
            self.load_frame_settings(self.active_key[1])
        self.sync_bg()
        self.history_capture()
        self.save_session()
        self.preview()
    def sync_bg(self):
        i=self.files.currentRow()
        valid=self.source_path is None and 0<=i<len(self.paths)
        old=self.bg.blockSignals(True)
        self.bg.setChecked(self.bg_by_path.get(self.paths[i],False) if valid else False)
        self.bg.blockSignals(old)
        self.bg.setEnabled(valid)

    def bg_changed(self,value):
        i=self.files.currentRow()
        if self.restoring or self.source_path is not None or not 0<=i<len(self.paths):
            return
        for row in self.selected_rows() or [i]:
            self.bg_by_path[self.paths[row]]=bool(value)
        self.history_capture()
        self.save_session()
        self.preview()

    def bg_all(self):
        i=self.files.currentRow()
        if self.source_path is not None or not 0<=i<len(self.paths):
            return
        self.bg_by_path={p:self.bg.isChecked() for p in self.paths}
        for p in self.paths:
            d=self.frame_settings.setdefault(p,dict(self.frame_defaults))
            d.update({k:self.read_frame_settings()[k] for k in ("bg_method","bg_color","bg_tolerance","bg_protect","bg_holes","bg_smooth","force")})
        self.history_capture()
        self.save_session()
        self.preview()

    def remember_view(self):
        if self.active_key is not None and self.ready_view:
            self.view_states[self.active_key]=[(v.transform(),v.mapToScene(v.viewport().rect().center())) for v in self.views]

    def restore_view(self):
        states=self.view_states.get(self.active_key)
        for i,v in enumerate(self.views):
            v.clear_selection()
            if states:
                t,c=states[i]
                v.setTransform(t)
                v.centerOn(c)
            else:
                v.reset_zoom()

    def add_source(self):
        paths,_=QFileDialog.getOpenFileNames(self,tr('frames.add_source'),'',tr('frames.add_source_2'))
        for p in paths:
            if p not in self.sources:
                self.sources.append(p)
                self.source_files.addItem(Path(p).name)
        if paths:
            self.source_files.setCurrentRow(self.sources.index(paths[-1]))
        self.history_capture()

    def result_to_source(self):
        if self.brush_output_timer.isActive():
            self.brush_output_timer.stop()
            self.flush_brush_output()
        if self.worker and self.worker.isRunning():
            return
        i=self.files.currentRow()
        if self.source_path is not None or not 0<=i<len(self.paths) or self.preview_index!=i or self.output is None:
            self.status.setText(tr('frames.result_to_source'))
            return
        # Copy the actual displayed result, not the optional 3x3 preview.
        try:
            folder=DATA/'sources'
            folder.mkdir(exist_ok=True)
            stem=Path(self.paths[i]).stem[:80]
            path=folder/f'{stem}_result_{uuid.uuid4().hex[:8]}.png'
            self.output.save(path,format='PNG')
        except Exception as e:
            self.fail(str(e))
            return
        self.sources.append(str(path))
        self.source_files.addItem(path.name)
        self.source_files.setCurrentRow(len(self.sources)-1)
        self.history_capture()
        if self.save_session():
            self.status.setText(tr('frames.result_to_source_2'))

    def discard_live_brush(self):
        self.views[0].background_pick=None
        self.brush_display_timer.stop()
        self.brush_output_timer.stop()
        self.live_brush=None
        self.brush_dirty=False

    def select_source(self,i):
        if not 0<=i<len(self.sources):
            return
        self.discard_live_brush()
        self.remember_view()
        self.ready_view=False
        self.source_path=self.sources[i]
        self.active_key=('source',self.source_path)
        self.files.blockSignals(True)
        self.files.clearSelection()
        self.files.setCurrentRow(-1)
        self.files.blockSignals(False)
        self.sync_bg()
        try:
            with Image.open(self.source_path) as src:
                self.orig=ImageOps.exif_transpose(src).convert('RGBA')
            self.masked=self.orig.copy()
            self.output=None
            self.preview_index=-1
            for v in self.views:
                v.set_guides()
            self.views[0].display(self.orig)
            self.views[1].display(Image.new('RGBA',(1,1)))
            self.restore_view()
            self.ready_view=True
            self.status.setText(tr('frames.select_source', v1=self.orig.width, v2=self.orig.height))
        except Exception as e:
            self.fail(str(e))

    def select_frame(self,i,preserve_selection=False):
        if not 0<=i<len(self.paths):
            return
        self.discard_live_brush()
        self.remember_view()
        self.ready_view=False
        self.source_path=None
        self.active_key=('frame',self.paths[i])
        self.preview_index=-1
        self.load_frame_settings(self.paths[i])
        self.source_files.blockSignals(True)
        self.source_files.clearSelection()
        self.source_files.setCurrentRow(-1)
        self.source_files.blockSignals(False)
        self.sync_bg()
        self.preview()

    def add(self):
        paths,_=QFileDialog.getOpenFileNames(self,tr('frames.add'),'',tr('frames.add_source_2'))
        for p in paths:
            if p not in self.paths:
                self.paths.append(p)
                self.frame_settings[p]=dict(self.frame_defaults)
                self.files.addItem(Path(p).name)
        if paths and self.paths and self.files.currentRow()<0:
            self.files.setCurrentRow(len(self.paths)-1)
        self.history_capture()

    def remove(self):
        if self.worker and self.worker.isRunning():
            return
        source=self.source_path is not None
        widget=self.source_files if source else self.files
        paths=self.sources if source else self.paths
        i=widget.currentRow()
        if not 0<=i<len(paths):
            return
        self.remember_view()
        rows=self.selected_rows(widget)
        if not rows:
            return
        removed=[paths[j] for j in rows]
        old=widget.blockSignals(True)
        try:
            for j in reversed(rows):
                paths.pop(j)
                widget.takeItem(j)
            widget.setCurrentRow(-1)
        finally:
            widget.blockSignals(old)
        for p in removed:
            self.view_states.pop(('source' if source else 'frame',p),None)
            if not source:
                self.strokes.pop(p,None)
                self.bg_by_path.pop(p,None)
                self.frame_settings.pop(p,None)
                self.frame_names.pop(p, None)
        self.atlas_state['manual']=[x for x in self.atlas_state.get('manual',[]) if x['path'] not in removed]
        self.atlas_state['order']=[p for p in self.atlas_state.get('order',[]) if p not in removed]
        self.discard_live_brush()
        self.active_key=None
        self.source_path=None
        self.ready_view=False
        self.preview_index=-1
        self.orig=self.masked=self.output=None
        for v in self.views:
            v.set_guides()
            v.display(Image.new('RGBA',(1,1)))
            v.clear_selection()
        if paths:
            widget.setCurrentRow(min(i,len(paths)-1))
        elif self.sources:
            self.source_files.setCurrentRow(0)
        elif self.paths:
            self.files.setCurrentRow(0)
        else:
            self.sync_bg()
            self.status.setText(tr('frames.remove'))
        self.history_capture()
        self.save_session()

    def pick_brush_color(self,x,y):
        i=self.files.currentRow()
        if self.source_path is not None or not 0<=i<len(self.paths) or i!=self.preview_index or self.masked is None:
            return
        if self.worker and self.worker.isRunning():
            return
        self.flush_brush_display()
        r,g,b,a=self.masked.getpixel((x,y))
        if not a:
            self.status.setText(tr('window.pick_transparent'))
            return
        self.set_brush_color(f'#{r:02X}{g:02X}{b:02X}')
        self.history_capture()
        self.save_session()

    def paint(self,x,y,elapsed=0.0):
        i=self.files.currentRow()
        mode=self.brush.currentIndex()
        if self.source_path is not None or not 0<=i<len(self.paths) or not mode or i!=self.preview_index or self.masked is None:
            return
        from .brush import AlphaBrush
        if self.worker and self.worker.isRunning():
            return
        if getattr(self,'live_brush',None) is None:
            self.live_brush=AlphaBrush(self.masked,self.orig)
        if mode in (3,4,7) and elapsed<=0:
            return
        if mode not in (3,4,7) and elapsed>0:
            return
        size=self.radius.value()
        amount=1.0 if mode not in (3,4,7) else self.brush_speed.value()/100*elapsed
        stroke=(x,y,size,mode in (2,4),amount,100 if mode not in (3,4,7) else self.brush_hardness.value())
        if mode==5:
            stroke+= (self.white_threshold.value(),self.white_saturation.value())
        if mode==6:
            stroke+= (self.average_radius.value(),)
        if mode==7:
            c=QColor(self.brush_color)
            stroke+=(c.red(),c.green(),c.blue())
        self.strokes.setdefault(self.paths[i],[]).append(stroke)
        self.live_brush.apply(stroke)
        self.brush_dirty=True
        if not self.brush_display_timer.isActive():
            self.brush_display_timer.start(16)
        self.brush_output_timer.start(180)

    def flush_brush_display(self):
        if not getattr(self,'brush_dirty',False) or self.live_brush is None:
            return
        self.brush_dirty=False
        self.masked=self.live_brush.image()
        self.views[0].display(self.masked)

    def flush_brush_output(self):
        if self.painting:
            self.brush_output_timer.start(180)
            return
        self.flush_brush_display()
        if self.source_path is not None or self.masked is None or self.preview_index!=self.files.currentRow():
            return
        from .processing import processor
        s=self.settings()
        self.output=processor.fit(self.masked, s, original=self.orig)
        self.show_output()


    def reset_zoom(self):
        for v in self.views:
            v.reset_zoom()

    def capture_alignment_reference(self):
        """Capture the visible crop or the selected frame's finished canvas."""
        view = self.views[0]
        if view.crop_mode and view.selection and view.im is not None:
            rect = view.selection
            if rect.width() >= 1 and rect.height() >= 1:
                return view.im.crop((int(rect.left()), int(rect.top()),
                                     int(rect.right()), int(rect.bottom())))
        if self.source_path is None and self.preview_index == self.files.currentRow():
            return self.output
        return None

    def crop(self,b):
        if self.orig is None:
            return
        parent=self.source_path or (self.paths[self.preview_index] if self.preview_index>=0 else None)
        if parent is None:
            return
        n=1
        while True:
            name=f'{Path(parent).stem}_frame_{n:03d}.png'
            path=str(Path(self.temp.name)/name)
            if not Path(path).exists():
                break
            n+=1
        self.orig.crop(b).save(path)
        self.paths.append(path)
        self.frame_settings[path]=dict(self.frame_defaults)
        self.files.blockSignals(True)
        self.files.addItem(name)
        self.files.blockSignals(False)
        self.status.setText(tr('frames.crop', v1=name))
        self.history_capture()
        self.save_session()

    def reset(self):
        i=self.files.currentRow()
        if i>=0:
            self.strokes.pop(self.paths[i],None)
            self.history_capture()
            self.preview()

