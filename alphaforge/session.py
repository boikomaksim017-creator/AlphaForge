from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview

class SessionMixin:
    def controls(self):
        return ('profile','w','h','resize_check','filter','mode','bg','force','bg_method','bg_color','bg_tolerance','bg_protect','bg_holes','bg_smooth','solid','cut','edge','anchor','content_scale','fit_mode','transform_x','transform_y','transform_dx','transform_dy','grid','brush','radius','brush_speed','brush_hardness','white_threshold','white_saturation','average_radius','crop_toggle')

    def session_data(self):
        if self.ready_view:
            self.remember_view()
        settings={}
        for name in self.controls():
            w=getattr(self,name)
            settings[name]=w.isChecked() if isinstance(w,QCheckBox) else w.currentIndex() if isinstance(w,QComboBox) else w.value()
        settings["brush_color"]=self.brush_color
        views=[]
        for key,states in self.view_states.items():
            views.append([list(key),[[t.m11(),t.m22(),c.x(),c.y()] for t,c in states]])
        data=dict(frame_names=self.frame_names,frame_settings=self.frame_settings,bg_by_path=self.bg_by_path,sources=self.sources,paths=self.paths,active=self.active_key,strokes=self.strokes,views=views,settings=settings,geometry=bytes(self.saveGeometry()).hex(),last_export=self.last_export,atlas=self.atlas_state)
        animation=QSettings("AlphaForge","AnimationPreview")
        data["profile_library"]=self.library
        data["animation"]={k:animation.value(k,v,type=type(v)) for k,v in {"fps":8,"background":0,"color":"#426c43","loop":True}.items()}
        return data

    def save_session(self):
        if self.restoring or self.painting:
            return True
        try:
            data=self.session_data()
            data["project_path"]=self.project_path
            data["project_baseline"]=self.project_baseline
            self.session_store.save(data)
            self.update_project_title()
            return True
        except Exception as e:
            self.status.setText(tr("session.save_session")+str(e))
            return False

    def load_session(self, data=None):
        if data is None and not self.session_store.exists():
            return
        self.restoring=True
        try:
            d=self.session_store.load() if data is None else data
            missing=[]
            if data is None:
                self.project_path=d.get("project_path")
                self.project_baseline=d.get("project_baseline")
            self.restore_library(d)
            animation=QSettings("AlphaForge","AnimationPreview")
            for k,v in d.get("animation",{}).items():
                animation.setValue(k,v)
            self.frame_names = dict(d.get('frame_names', {}))
            for attr,widget in [('sources',self.source_files),('paths',self.files)]:
                values=[]
                widget.blockSignals(True)
                for path in d.get(attr,[]):
                    if Path(path).is_file():
                        values.append(path)
                        widget.addItem(self.frame_label(path) if attr == "paths" else Path(path).name)
                    else:
                        missing.append(path)
                setattr(self,attr,values)
                widget.blockSignals(False)
            self.frame_settings={p:{**self.frame_defaults, **d.get('frame_settings',{}).get(p,{n:d.get('settings',{}).get(n,self.frame_defaults[n]) for n in self.frame_controls})} for p in self.paths}
            self.bg_by_path={p:bool(d.get('bg_by_path',{}).get(p,d.get('settings',{}).get('bg',False) if 'bg_by_path' not in d else False)) for p in self.paths}
            self.strokes=d.get('strokes',{})
            self.last_export=d.get('last_export','')
            self.atlas_state=d.get('atlas',{})
            for key,states in d.get('views',[]):
                self.view_states[tuple(key)]=[(QTransform.fromScale(x,y),QPointF(cx,cy)) for x,y,cx,cy in states]
            for name in self.controls():
                if name not in d.get('settings',{}):
                    continue
                w=getattr(self,name)
                v=d['settings'][name]
                if isinstance(w,QCheckBox):
                    w.setChecked(v)
                elif isinstance(w,QComboBox):
                    w.setCurrentIndex(v)
                else:
                    w.setValue(v)
            self.set_brush_color(d.get('settings',{}).get('brush_color',self.brush_color))
            if d.get('geometry'):
                from PySide6.QtCore import QByteArray
                self.restoreGeometry(QByteArray(bytes.fromhex(d['geometry'])))
            active=d.get('active')
            kind,path=active if active else (None,None)
            if kind=='source' and path in self.sources:
                self.source_files.setCurrentRow(self.sources.index(path))
            elif kind=='frame' and path in self.paths:
                self.files.setCurrentRow(self.paths.index(path))
            elif self.sources:
                self.source_files.setCurrentRow(0)
            elif self.paths:
                self.files.setCurrentRow(0)
            if missing:
                QMessageBox.warning(self,tr('session.load_session'),tr('session.load_session_2')+'\n'.join(missing))
        except Exception as e:
            QMessageBox.warning(self,tr('session.load_session'),tr('session.load_session_3')+str(e))
        finally:
            self.restoring=False
            if self.project_baseline is None and not (self.paths or self.sources):
                self.mark_project_clean()
            self.update_project_title()
            if not self.history_busy:
                self.history_reset()

    def new_session(self):
        if self.worker and self.worker.isRunning():
            return
        if not self.confirm_project():
            return
        self.clear_session()
        self.library=[r for r in self.library if r["scope"]=="global"]
        self.update_library(False)
        self.history_reset()
        self.project_path=None
        self.mark_project_clean()
        self.save_session()

    def clear_session(self):
        self.discard_live_brush()
        self.active_key=None
        self.source_path=None
        self.ready_view=False
        self.preview_index=-1
        self.orig=self.masked=self.output=None
        for widget in (self.files,self.source_files):
            widget.blockSignals(True)
            widget.clear()
            widget.blockSignals(False)
        self.paths=[]
        self.sources=[]
        self.frame_settings={}
        self.frame_names = {}
        self.bg_by_path={}
        self.strokes={}
        self.view_states={}
        self.atlas_state={}
        for v in self.views:
            v.set_guides()
            v.display(Image.new('RGBA',(1,1)))
            v.clear_selection()
        self.sync_bg()
        self.status.setText(tr('button.new_session'))

    def closeEvent(self,e):
        if self.worker and self.worker.isRunning():
            e.ignore()
            self.status.setText(tr('session.closeEvent'))
        else:
            if self.confirm_project() and self.save_session():
                from .processing import processor
                processor.ai.release()
                e.accept()
            else:
                e.ignore()

