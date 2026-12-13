from .i18n import tr
from .frame_names import export_stem
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview
from .worker import Worker
from .processing_progress import ProcessingProgress

class JobsMixin:
    def settings(self):
        return dict(resize=self.resize_check.isChecked(),filter=self.filter.currentText(),size=(self.w.value(),self.h.value()),tile=self.mode.currentIndex()==0,bg=self.bg.isChecked(),force=self.force.isChecked(),bg_method=self.bg_method.currentIndex(),bg_color=self.bg_color.value(),bg_tolerance=self.bg_tolerance.value(),bg_protect=self.bg_protect.value(),bg_holes=self.bg_holes.value(),bg_smooth=self.bg_smooth.value(),solid=self.solid.value(),cut=self.cut.value(),edge=self.edge.value(),bottom=self.anchor.currentIndex()==0,content_scale=self.content_scale.value(),fit_mode=self.fit_mode.currentIndex(),transform_x=self.transform_x.value(),transform_y=self.transform_y.value(),transform_dx=self.transform_dx.value(),transform_dy=self.transform_dy.value())

    def settings_for(self,p):
        d=self.frame_settings.get(p,self.frame_defaults)
        return dict(resize=d['resize_check'],filter=['LANCZOS','BICUBIC','NEAREST'][d['filter']],size=(d['w'],d['h']),tile=d['mode']==0,bg=self.bg_by_path.get(p,False),force=d['force'],bg_method=d.get('bg_method',0),bg_color=d.get('bg_color',0),bg_tolerance=d.get('bg_tolerance',0),bg_protect=d.get('bg_protect',0),bg_holes=d.get('bg_holes',0),bg_smooth=d.get('bg_smooth',0),solid=d['solid'],cut=d['cut'],edge=d['edge'],bottom=d['anchor']==0,content_scale=d.get('content_scale',100),fit_mode=d.get('fit_mode',0),transform_x=d.get('transform_x',100),transform_y=d.get('transform_y',100),transform_dx=d.get('transform_dx',0),transform_dy=d.get('transform_dy',0))
    def launch(self,folder=None,single=None,selected=None, *, bypass_cache=False):
        i=self.files.currentRow()
        if folder and i<0 and self.paths:
            i=0
        if not 0<=i<len(self.paths) or (self.worker and self.worker.isRunning()):
            return
        if not folder and self.preview_index==i:
            self.remember_view()
        self.brush_output_timer.stop()
        self.flush_brush_display()
        self.live_brush=None
        self.app_menu.setEnabled(False)
        self.body.setEnabled(False)
        self.worker=Worker(list(self.paths),self.settings_for(self.paths[i]),{p:list(v) for p,v in self.strokes.items()},i,folder,dict(self.bg_by_path),single)
        self.worker.per_frame={p:self.settings_for(p) for p in self.paths}
        self.worker.selected=selected
        self.worker.bypass_cache = bypass_cache
        self.worker.diagnostic.connect(self.ai_diagnostic.setText)
        self.worker.frame_names = dict(self.frame_names)
        self.worker.result.connect(self.done)
        self.worker.error.connect(self.fail)
        self.worker.progress.connect(self.status.setText)
        self.worker.finished.connect(self.finished)
        self.worker.model_stage.connect(self.model_stage)
        self.worker.frame_progress.connect(self.update_processing_progress)
        self.worker.cancelled.connect(self.processing_cancelled)
        total = len(self.paths) if folder else 1
        self.model_notice = ProcessingProgress(self, self.worker, total)
        self.model_notice.show()
        self.worker.start()

    def reprocess_without_cache(self):
        if self.source_path is not None or not 0 <= self.files.currentRow() < len(self.paths):
            return
        self.store_frame_settings()
        self.launch(bypass_cache=True)

    def show_ai_log(self):
        from .ai_diagnostics import LOG_PATH

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("ai.log"))
        layout = QVBoxLayout(dialog)
        journal = QPlainTextEdit(dialog)
        journal.setReadOnly(True)
        try:
            journal.setPlainText(LOG_PATH.read_text(encoding="utf-8"))
        except OSError:
            journal.setPlainText(tr("ai.log_empty"))
        layout.addWidget(journal)
        dialog.resize(800, 450)
        dialog.exec()

    def model_stage(self, stage, model):
        text = tr('ai.' + stage, model=model)
        self.status.setText(text)
        if getattr(self, 'model_notice', None) is not None:
            self.model_notice.update_stage(text)

    def update_processing_progress(self, completed, total):
        if getattr(self, 'model_notice', None) is not None:
            self.model_notice.update_frame(completed, total)

    def processing_cancelled(self):
        self.status.setText(tr('ai.cancelled'))

    def close_processing_progress(self):
        if getattr(self, 'model_notice', None) is not None:
            self.model_notice.finish()
            self.model_notice = None

    def finished(self):
        self.close_processing_progress()
        self.body.setEnabled(True)
        self.app_menu.setEnabled(True)
        if getattr(self,"pending_animation",None) is not None:
            data=self.pending_animation
            self.pending_animation=None
            self.animation_dialog(data)
        if getattr(self,"pending_atlas",None) is not None:
            data=self.pending_atlas
            self.pending_atlas=None
            self.atlas_dialog(data)

    def refresh_preview(self,*args):
        if self.source_path is not None or not 0<=self.files.currentRow()<len(self.paths):
            return
        self.store_frame_settings()
        self.preview()

    def preview(self,*args):
        if self.source_path is not None:
            return
        self.launch()

    def export_one(self):
        i=self.files.currentRow()
        if self.source_path is not None or not 0<=i<len(self.paths) or (self.worker and self.worker.isRunning()):
            return
        dest,_=QFileDialog.getSaveFileName(self,tr('button.export_one'),str(Path(self.last_export or '.')/(export_stem(self.paths[i], self.frame_names)+'.png')),tr('atlas.save_2'))
        if dest:
            if not dest.lower().endswith('.png'):
                dest+='.png'
            if Path(dest).resolve() in [Path(p).resolve() for p in self.paths+self.sources]:
                self.fail(tr('jobs.export_one_2'))
                return
            self.last_export=str(Path(dest).parent)
            self.save_session()
            self.launch(single=dest)

    def export(self):
        folder=QFileDialog.getExistingDirectory(self,tr('jobs.export'),self.last_export)
        if folder:
            self.last_export=folder
            self.save_session()
            self.launch(folder)

    def done(self,r):
        if r[0]=='animation':
            self.pending_animation=r[1]
            return
        if r[0]=='atlas':
            self.pending_atlas=r[1]
            return
        if r[0]=='export':
            self.status.setText(tr('jobs.done', v1=r[1]))
            return
        _,self.orig,self.masked,self.output=r
        self.preview_index=self.files.currentRow()
        self.views[0].display(self.masked)
        self.show_output()
        self.restore_view()
        self.ready_view=True
        self.status.setText(tr('jobs.done_2', v1=self.orig.width, v2=self.orig.height, v3=self.output.width, v4=self.output.height))

    def fail(self,e):
        self.close_processing_progress()
        self.status.setText(tr('jobs.fail'))
        QMessageBox.warning(self,tr('jobs.fail'),e)

    def show_output(self,*args):
        if self.output is None:
            return
        im=self.output
        if self.grid.isChecked():
            w,h=im.size
            canvas=Image.new('RGBA',(w*3,h*3))
            for y in range(3):
                for x in range(3):
                    canvas.paste(im,(x*w,y*h))
            im=canvas
        self.views[1].display(im)
        self.update_guides()

    def animation(self):
        if self.paths:
            self.launch('__animation__')

    def atlas(self):
        if not self.paths:
            return
        self.launch('__atlas__')


    def update_guides(self,*args):
        for v in self.views:
            v.guide_visible=self.canvas_guides.isChecked()
            v.anchor_visible=self.anchor_guides.isChecked()
            v.set_guides()
        self.preview_store.setValue('canvas_guides',self.canvas_guides.isChecked())
        self.preview_store.setValue('anchor_guides',self.anchor_guides.isChecked())
        if self.output is None or self.masked is None or self.source_path is not None or self.preview_index<0:
            return
        s=self.settings_for(self.paths[self.preview_index])
        im=self.masked
        w,h=self.output.size
        from .processing import processor
        (x,y,bx,by),_,(rw,rh),(ox,oy)=processor.geometry(im, s, original=self.orig)
        kx,ky=rw/(bx-x),rh/(by-y)
        ax,ay=w/2,h if s['bottom'] else h/2
        label=f'{w} × {h} px'
        self.views[0].set_guides(QRectF(x-ox/kx,y-oy/ky,w/kx,h/ky),QPointF(x+(ax-ox)/kx,y+(ay-oy)/ky),label)
        dx,dy=(w,h) if self.grid.isChecked() else (0,0)
        self.views[1].set_guides(QRectF(dx,dy,w,h),QPointF(dx+ax,dy+ay),label)
