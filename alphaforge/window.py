from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview
from .workspace import Workspace
from .inspector import Inspector
from types import SimpleNamespace
from .storage import DATA, SessionStore
from .session import SessionMixin
from .profiles import ProfilesMixin
from .frames import FramesMixin
from .frame_list import FrameList
from .jobs import JobsMixin
from .animation import AnimationDialog
from .atlas import AtlasDialog
from .tooltips import BUTTONS, apply_window_help
from .menu import ApplicationMenu

from .project import ProjectMixin
from .history import HistoryMixin
from .clipboard import ClipboardMixin

class Window(HistoryMixin, ClipboardMixin, ProjectMixin, SessionMixin, ProfilesMixin, FramesMixin, JobsMixin, QWidget):
    def __init__(self):
        super().__init__()
        self.session_store=SessionStore()
        self.setWindowTitle('AlphaForge v0.39.0')
        self.resize(1250,720)
        self.frame_settings={}
        self.frame_names = {}
        self.bg_by_path={}
        self.paths=[]
        self.sources=[]
        self.source_path=None
        self.view_states={}
        self.active_key=None
        self.strokes={}
        self.worker=None
        self.orig=None
        self.masked=None
        self.output=None
        self.preview_index=-1
        self.temp=SimpleNamespace(name=str(DATA/"frames"))
        Path(self.temp.name).mkdir(exist_ok=True)
        self.last_export=""
        self.atlas_state={}
        self.restoring=True
        self.ready_view=False
        self.history_busy=False
        self.painting=False
        self.frame_clipboard=[]
        root=QVBoxLayout(self)
        self.body=QWidget()
        root.addWidget(self.body)
        body=QHBoxLayout(self.body)
        left_panel = QWidget()
        left = QVBoxLayout(left_panel)
        self.btn(left,'button.load_source',self.add_source)
        self.source_files=QListWidget()
        self.source_files.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.source_files.setMaximumHeight(120)
        left.addWidget(QLabel(tr('frames.add_source')))
        left.addWidget(self.source_files)
        self.source_files.currentRowChanged.connect(self.select_source)
        left.addWidget(QLabel(tr('window.working_frames')))
        self.btn(left,'button.add_frames',self.add)
        self.btn(left,'button.remove_selected',self.remove)
        self.files = FrameList(self)
        self.files.setSelectionMode(QAbstractItemView.ExtendedSelection)
        left.addWidget(self.files)
        self.files.currentRowChanged.connect(self.select_frame)
        self.btn(left,'button.result_to_source',self.result_to_source)
        mask_panel = QWidget()
        mask_layout = QVBoxLayout(mask_panel)
        mask_layout.addWidget(QLabel(tr('window.mask')))
        self.views = [Preview(), Preview()]
        mask_layout.addWidget(self.views[0], 1)
        self.views[0].stroke.connect(self.paint)
        self.views[0].stroke_started.connect(self.stroke_begin)
        self.views[0].stroke_finished.connect(self.stroke_end)
        self.views[0].cropped.connect(self.crop)
        self.crop_toggle=QCheckBox(tr('window.crop'))
        left.addWidget(self.crop_toggle)
        self.crop_toggle.toggled.connect(self.views[0].set_crop_mode)
        self.btn(left,'button.confirm_crop',self.views[0].confirm)
        self.btn(left,'button.reset_zoom',self.reset_zoom)
        inspector=Inspector(self)
        self.workspace = Workspace(left_panel, mask_panel, self.views[1], inspector, self)
        body.addWidget(self.workspace)
        from .crop_controls import CropControls
        self.crop_controls = CropControls(self.views[0], self.crop_toggle)
        inspector.forms["crop"].addRow(self.crop_controls)
        from .alignment import AlignmentState, AlignmentControls
        self.alignment = AlignmentState()
        self.views[0].alignment = self.alignment
        self.alignment_controls = AlignmentControls(
            self.alignment, self.views[0], self.capture_alignment_reference
        )
        inspector.forms["crop"].addRow(self.alignment_controls)
        form=inspector.forms["size"]
        self.profile=QComboBox(self)
        self.profile.hide()
        self.profile_button=QPushButton(tr('pm.47'))
        self.profile_button.clicked.connect(self.open_profile_manager)
        form.addRow(tr("window.profile"),self.profile_button)
        self.profile_store=QSettings('AlphaForge','AssetPreprocessor')
        self.builtin_profiles=[(tr('window.tile_profile', v1=n, v2=n),n,n,0) for n in (16,32,64,128,256,512,1024,2048)]+[(tr('window.sprite_profile', v1=w, v2=h),w,h,1) for w,h in ((32,48),(64,64),(64,96),(128,128),(128,192),(128,256),(256,256),(256,384),(256,512),(512,512),(512,768),(768,768),(1024,1024),(1024,1536),(2048,2048))]
        import json
        try:
            raw=json.loads(self.profile_store.value('custom_profiles','[]',type=str))
            self.custom_profiles=[tuple(x) for x in raw if isinstance(x,list) and len(x)==4 and isinstance(x[0],str) and all(type(n)==int and 1<=n<=4096 for n in x[1:3]) and x[3] in (0,1)]
        except (ValueError,TypeError):
            self.custom_profiles=[]
        self.init_library()
        self.w=QSpinBox()
        self.h=QSpinBox()
        for v in (self.w,self.h):
            v.setRange(1,4096)
            v.setValue(64)
        self.resize_check=QCheckBox(tr('window.resize'))
        form.addRow(self.resize_check)
        self.filter=QComboBox()
        self.filter.addItems(['LANCZOS','BICUBIC','NEAREST'])
        form.addRow(tr('window.filter'),self.filter)
        dimensions=QHBoxLayout()
        dimensions.addWidget(QLabel(tr('window.width')))
        dimensions.addWidget(self.w)
        dimensions.addWidget(QLabel(tr('window.height')))
        dimensions.addWidget(self.h)
        form.addRow(dimensions)
        self.mode=QComboBox()
        self.mode.addItems([tr('window.tile'),tr('window.sprite')])
        form.addRow(tr('window.mode'),self.mode)
        self.bg=QCheckBox(tr('window.remove_bg'))
        inspector.forms["background"].addRow(self.bg)
        self.bg.toggled.connect(self.bg_changed)
        self.btn(inspector.forms["background"],'button.apply_bg_all',self.bg_all)
        self.add_background_controls(inspector.forms['background'])
        self.force=QCheckBox(tr('window.force_bg'))
        # Retain the legacy control for project/profile compatibility only.
        self.force.hide()
        background_form = inspector.forms["background"]
        retry_button = QPushButton(tr("ai.retry"))
        retry_button.setToolTip(tr("ai.retry_hint"))
        retry_button.clicked.connect(self.reprocess_without_cache)
        background_form.addRow(retry_button)
        log_button = QPushButton(tr("ai.log"))
        log_button.setToolTip(tr("ai.log_hint"))
        log_button.clicked.connect(self.show_ai_log)
        background_form.addRow(log_button)
        self.ai_diagnostic = QLabel(tr("ai.log_empty"))
        self.ai_diagnostic.setWordWrap(True)
        self.ai_diagnostic.setToolTip(tr("ai.log_hint"))
        background_form.addRow(self.ai_diagnostic)
        self.solid=QSpinBox()
        self.solid.setRange(0,255)
        self.solid.setToolTip(tr('window.solid_hint'))
        inspector.forms["alpha"].addRow(tr('window.solid'),self.solid)
        self.cut=QSpinBox()
        self.cut.setRange(0,254)
        self.cut.setValue(0)
        inspector.forms["alpha"].addRow(tr('window.cut'),self.cut)
        self.edge=QSpinBox()
        self.edge.setRange(0,150)
        inspector.forms["alpha"].addRow(tr('window.edge'),self.edge)
        self.anchor=QComboBox()
        self.anchor.addItems([tr('window.anchor_bottom'),tr('window.anchor_center')])
        form.addRow(tr('window.anchor'),self.anchor)
        self.btn(inspector.forms["settings"],'frame.copy_settings',self.copy_settings)
        self.btn(inspector.forms["settings"],'frame.paste_settings',self.paste_settings)
        # Hidden legacy controls retain exact old project geometry.
        self.fit_mode=QComboBox(self)
        self.fit_mode.addItems(['0','1','2','3'])
        self.fit_mode.hide()
        self.content_scale=QSpinBox(self)
        self.content_scale.setRange(1,400)
        self.content_scale.setValue(100)
        self.content_scale.hide()
        self.fit_visibility=lambda *args:None
        from .transform import install_controls
        install_controls(self,form)
        self.scale_all_button=self.btn(form,'frame.scale_all',self.scale_all)
        self.grid=QCheckBox(tr('window.tile_repeat'))
        inspector.forms["preview"].addRow(self.grid)
        self.grid.toggled.connect(self.show_output)
        self.brush=QComboBox()
        self.brush.addItems([tr('window.brush_off'),tr('window.brush_erase'),tr('window.brush_restore'),tr('window.brush_soft_erase'),tr('window.brush_soft_restore'),tr('window.brush_white'),tr('window.brush_average'),tr('window.brush_color_paint')])
        inspector.forms["brush"].addRow(tr('window.brush'),self.brush)
        self.radius=QSpinBox()
        self.radius.setRange(1,512)
        self.radius.setValue(15)
        inspector.forms["brush"].addRow(tr('window.radius'),self.radius)
        self.brush_speed=QSpinBox()
        self.brush_speed.setRange(1,100)
        self.brush_speed.setValue(25)
        self.brush_speed.setSuffix(' %/s')
        inspector.forms["brush"].addRow(tr('window.brush_speed'),self.brush_speed)
        self.brush_hardness=QSpinBox()
        self.brush_hardness.setRange(0,100)
        self.brush_hardness.setValue(50)
        self.brush_hardness.setSuffix(' %')
        inspector.forms["brush"].addRow(tr('window.brush_hardness'),self.brush_hardness)
        view=self.views[0]
        view.brush_config=lambda:(self.brush.currentIndex(),self.radius.value())
        view.timed_stroke.connect(self.paint)
        self.brush_hint=QLabel(tr('window.brush_disabled_hint'))
        self.brush_hint.setWordWrap(True)
        inspector.forms["brush"].addRow(self.brush_hint)
        self.white_threshold=QSpinBox()
        self.white_threshold.setRange(0,255)
        self.white_threshold.setValue(220)
        inspector.forms["brush"].addRow(tr('window.white_threshold'),self.white_threshold)
        self.white_saturation=QSpinBox()
        self.white_saturation.setRange(0,100)
        self.white_saturation.setValue(10)
        self.white_saturation.setSuffix(' %')
        inspector.forms["brush"].addRow(tr('window.white_saturation'),self.white_saturation)
        self.average_radius=QSpinBox()
        self.average_radius.setRange(1,10)
        self.average_radius.setValue(1)
        self.average_radius.setSuffix(' px')
        inspector.forms["brush"].addRow(tr('window.average_radius'),self.average_radius)
        self.brush_color='#000000'
        self.color_sample=QLabel()
        inspector.forms["brush"].addRow(tr('window.selected_color'),self.color_sample)
        self.color_hint=QLabel(tr('window.pick_color_hint'))
        self.color_hint.setWordWrap(True)
        inspector.forms["brush"].addRow(self.color_hint)
        self.set_brush_color(self.brush_color)
        view.color_picked.connect(self.pick_brush_color)
        def update_brush_controls(i):
            self.color_sample.setVisible(i==7)
            inspector.labelForField(self.color_sample).setVisible(i==7)
            self.color_hint.setVisible(i==7)
            smooth=i in (3,4,7)
            self.radius.setEnabled(i!=0)
            self.brush_speed.setEnabled(smooth)
            self.brush_hardness.setEnabled(smooth)
            for field in (self.brush_speed,self.brush_hardness):
                field.setVisible(smooth)
                inspector.labelForField(field).setVisible(smooth)
            self.brush_hint.setVisible(not smooth)
            for field in (self.white_threshold,self.white_saturation):
                field.setVisible(i==5)
                inspector.labelForField(field).setVisible(i==5)
            self.average_radius.setVisible(i==6)
            inspector.labelForField(self.average_radius).setVisible(i==6)
        self.brush.currentIndexChanged.connect(update_brush_controls)
        update_brush_controls(self.brush.currentIndex())
        self.btn(inspector.forms["brush"],'button.reset_mask',self.reset)
        self.btn(inspector.forms["preview"],'button.refresh_preview',self.refresh_preview)
        self.btn(inspector.forms["preview"],'button.animation',self.animation)
        self.btn(inspector.footer,'button.atlas',self.atlas)
        self.status=QLabel(tr('window.empty_status'))
        root.addWidget(self.status)
        self.views[0].info.connect(self.status.setText)
        self.profile.currentIndexChanged.connect(self.set_profile)
        self.profile.currentIndexChanged.connect(self.sync_profile_label)
        self.reload_profiles(next(i for i, p in enumerate(self.builtin_profiles) if p[1:] == (256,384,1)))
        self.sync_profile_label()
        self.preview_store=QSettings('AlphaForge','PreviewAppearance')
        self.canvas_guides=QCheckBox(tr('guides.canvas'))
        self.anchor_guides=QCheckBox(tr('guides.anchor'))
        for widget,key,default in [(self.canvas_guides,'canvas_guides',True),(self.anchor_guides,'anchor_guides',False)]:
            widget.setChecked(self.preview_store.value(key,default,type=bool))
            inspector.forms['preview'].addRow(widget)
            widget.toggled.connect(self.update_guides)
        self.background_options=['#777777','#292929','#000000','#ffffff','#47834d','#b52c9a','checker','custom']
        self.background_combo=QComboBox()
        self.background_combo.addItems([tr('background.'+k) for k in ('gray','dark','black','white','green','magenta','checker','custom')])
        inspector.forms["preview"].addRow(tr('background.label'),self.background_combo)
        self.background_combo.setToolTip(tr('background.hint'))
        self.custom_background=self.preview_store.value('custom','#777777',type=str)
        if not QColor(self.custom_background).isValid():
            self.custom_background='#777777'
        self.background_combo.setCurrentIndex(max(0,min(7,self.preview_store.value('index',0,type=int))))
        self.background_combo.currentIndexChanged.connect(self.change_background)
        self.background_combo.activated.connect(self.choose_background)
        self.change_background(self.background_combo.currentIndex())
        self.app_menu=ApplicationMenu(self)
        root.setMenuBar(self.app_menu)
        self.auto_restore=self.app_menu.auto_restore
        apply_window_help(self, inspector)
        self.live_brush=None
        self.brush_dirty=False
        self.brush_display_timer=QTimer(self)
        self.brush_display_timer.setSingleShot(True)
        self.brush_display_timer.timeout.connect(self.flush_brush_display)
        self.brush_output_timer=QTimer(self)
        self.brush_output_timer.setSingleShot(True)
        self.brush_output_timer.timeout.connect(self.flush_brush_output)
        self.timer=QTimer(self)
        self.timer.timeout.connect(self.save_session)
        self.timer.start(3000)
        self.restoring=False
        self.sync_bg()
        self.history_timer=QTimer(self)
        self.history_timer.setSingleShot(True)
        self.history_timer.timeout.connect(self.history_capture)
        self.profile_preview_timer=QTimer(self)
        self.profile_preview_timer.setSingleShot(True)
        self.profile_preview_timer.timeout.connect(self.refresh_preview)
        self.frame_defaults=self.read_frame_settings()
        self.fit_mode.currentIndexChanged.connect(lambda *_: self.profile_preview_timer.start(0) if not self.restoring and not self.history_busy else None)
        for name in ('transform_x', 'transform_y', 'transform_dx', 'transform_dy'):
            getattr(self,name).valueChanged.connect(lambda *_: self.profile_preview_timer.start(0) if not self.restoring and not self.history_busy else None)
        self.history_reset()
        self.views[0].crop_edited.connect(self.history_schedule)
        self.alignment_controls.edited.connect(self.history_schedule)
        QApplication.instance().installEventFilter(self)
        for name in self.controls():
            w=getattr(self,name)
            if isinstance(w,QSpinBox):
                w.setKeyboardTracking(False)
            (w.toggled if isinstance(w,QCheckBox) else w.currentIndexChanged if isinstance(w,QComboBox) else w.valueChanged).connect(self.history_schedule)
            if name in self.frame_controls:
                (w.toggled if isinstance(w,QCheckBox) else w.currentIndexChanged if isinstance(w,QComboBox) else w.valueChanged).connect(self.store_frame_settings)
        self.mark_project_clean()
        if self.auto_restore.isChecked():
            QTimer.singleShot(0,self.load_session)

    def add_background_controls(self,form):
        from .background import ColorSpin, method_names
        self.bg_method=QComboBox()
        self.bg_method.addItems(method_names())
        form.addRow(tr('bg.method'),self.bg_method)
        self.bg_color=ColorSpin()
        self.bg_tolerance=QSpinBox()
        self.bg_tolerance.setRange(0,100)
        self.bg_tolerance.setSuffix(' %')
        row=QHBoxLayout()
        row.addWidget(self.bg_color)
        pick=QPushButton(tr('bg.pick'))
        row.addWidget(pick)
        form.addRow(tr('bg.color'),row)
        form.addRow(tr('bg.tolerance'),self.bg_tolerance)
        for key,limit,suffix in [('protect',10,' px'),('holes',100,' px²'),('smooth',30,'')]:
            w=QSpinBox()
            w.setRange(0,limit)
            w.setSuffix(suffix)
            setattr(self,'bg_'+key,w)
            form.addRow(tr('bg.'+key),w)
            w.setToolTip(tr('bg.help.'+key))
            form.labelForField(w).setToolTip(w.toolTip())
        def choose():
            c=QColorDialog.getColor(QColor.fromRgb(self.bg_color.value()),self,tr('bg.color'))
            if c.isValid():
                self.bg_color.setValue(c.rgb() & 0xffffff)
        pick.clicked.connect(choose)
        sample=QPushButton(tr('bg.sample'))
        form.addRow(sample)
        sample.setToolTip(tr('bg.help.sample'))
        def arm():
            if self.orig is not None and self.source_path is None:
                self.views[0].background_pick=lambda x,y:self.bg_color.setValue(int.from_bytes(bytes(self.orig.getpixel((x,y))[:3]),'big'))
                self.status.setText(tr('bg.help.sample'))
        sample.clicked.connect(arm)
        for w,k in [(self.bg_method,'method'),(self.bg_color,'color'),(self.bg_tolerance,'tolerance'),(pick,'color')]:
            w.setToolTip(tr('bg.help.'+k))
        def visibility(*args):
            enabled=self.bg_method.currentIndex()>=4
            for w in (self.bg_color,self.bg_tolerance,self.bg_holes,self.bg_smooth,pick,sample):
                w.setEnabled(enabled)
            self.bg_protect.setEnabled(self.bg_method.currentIndex()==5)
        self.bg_method.currentIndexChanged.connect(visibility)
        self.bg_visibility=visibility
        visibility()

    def eventFilter(self,obj,event):
        from PySide6.QtCore import QEvent
        if event.type() in (QEvent.ShortcutOverride,QEvent.KeyPress) and isinstance(obj,QWidget) and (obj is self or self.isAncestorOf(obj)) and obj.window() is self:
            mods=event.modifiers()
            key=event.key()
            if mods & Qt.ControlModifier and not mods & (Qt.AltModifier|Qt.MetaModifier) and key in (Qt.Key_Z,Qt.Key_Y):
                event.accept()
                if event.type()==QEvent.KeyPress:
                    self.history_move(key==Qt.Key_Y or bool(mods & Qt.ShiftModifier))
                return True
        return super().eventFilter(obj,event)

    def btn(self,layout,name,fn):
        b=QPushButton(tr(name))
        b.setToolTip(BUTTONS.get(name, ""))
        b.clicked.connect(fn)
        layout.addWidget(b)
        return b

    def animation_dialog(self,data):
        AnimationDialog(self).run(data)
    def atlas_dialog(self,data):
        self.history_capture()
        choice=QMessageBox(self)
        choice.setWindowTitle(tr('manual.title'))
        choice.setText(tr('manual.choose'))
        auto=choice.addButton(tr('manual.auto'),QMessageBox.AcceptRole)
        manual=choice.addButton(tr('manual.title'),QMessageBox.ActionRole)
        choice.addButton(QMessageBox.Cancel)
        choice.exec()
        if choice.clickedButton() is auto:
            AtlasDialog(self).run(data)
        elif choice.clickedButton() is manual:
            from .manual_atlas import ManualAtlas
            ManualAtlas(self,data).run()
        self.history_capture()

    def change_background(self,index):
        color=self.custom_background if index==7 else self.background_options[index]
        for view in self.views:
            view.set_preview_background(color)
        self.preview_store.setValue('index',index)

    def choose_background(self,index):
        if index!=7:
            return
        color=QColorDialog.getColor(QColor(self.custom_background),self,tr('background.custom'))
        if color.isValid():
            self.custom_background=color.name()
            self.preview_store.setValue('custom',self.custom_background)
            self.change_background(7)

    def toggle_inspector(self,enabled):
        self.preview_store.setValue('inspector',enabled)
        for view in self.views:
            view.inspector_enabled=enabled
            view.hide_alpha()

    def set_brush_color(self,value):
        c=QColor(value)
        if not c.isValid():
            return
        self.brush_color=c.name().upper()
        self.color_sample.setText(self.brush_color)
        self.color_sample.setStyleSheet(f"background-color: {self.brush_color}; color: {'#000000' if c.lightness()>127 else '#FFFFFF'}; padding: 3px;")
