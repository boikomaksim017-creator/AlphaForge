"""Transactional free transform; scene preview never resamples the source repeatedly."""
from PySide6.QtCore import Qt, QPointF, QRectF, QEvent
from PySide6.QtGui import QPen, QColor, QTransform, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QMessageBox, QPushButton, QSpinBox, QVBoxLayout,
)
from .i18n import tr
from .preview import Preview
from PySide6.QtCore import QTimer
from .processing import processor
from .history_core import History
from .alignment import AlignmentState
KEYS=('transform_x','transform_y','transform_dx','transform_dy')
DEFAULT=(100,100,0,0)

def spin(i):
    w=QSpinBox()
    w.setRange(1,1600) if i<2 else w.setRange(-32768,32768)
    w.setValue(DEFAULT[i])
    w.setSuffix(' %' if i<2 else ' px')
    w.setKeyboardTracking(False)
    return w

def install_controls(owner,form):
    for i,k in enumerate(KEYS):
        w=spin(i)
        setattr(owner,k,w)
        form.addRow(tr('transform.'+k),w)
        w.setToolTip(tr("help.transform." + k))
    lock=QCheckBox(tr('transform.lock'))
    form.addRow(lock)
    lock.setToolTip(tr("help.transform.lock"))
    def linked(i,value):
        if lock.isChecked() and not owner.restoring:
            other=getattr(owner,KEYS[1-i])
            other.setValue(value)
    owner.transform_x.valueChanged.connect(lambda v:linked(0,v))
    owner.transform_y.valueChanged.connect(lambda v:linked(1,v))
    def commit(values, capture_before=True):
        if capture_before:
            owner.history_capture()
        for k,v in zip(KEYS,values):
            w=getattr(owner,k)
            old=w.blockSignals(True)
            w.setValue(v)
            w.blockSignals(old)
        owner.store_frame_settings()
        owner.history_capture()
        owner.save_session()
        owner.refresh_preview()
    def open_tool():
        if owner.source_path is not None or owner.masked is None or owner.preview_index!=owner.files.currentRow():
            QMessageBox.information(owner,tr('transform.open'),tr('transform.missing'))
            return
        owner.flush_brush_display()
        owner.history_capture()
        dialog=TransformDialog(owner,owner.masked,owner.settings(),lock.isChecked())
        if dialog.exec():
            owner.history_capture()
            owner.alignment.restore(dialog.alignment.snapshot())
            owner.alignment.enabled = dialog.alignment.enabled
            owner.alignment.guides = dialog.alignment.guides
            owner.alignment.opacity = dialog.alignment.opacity
            commit(dialog.values(), capture_before=False)
        owner.alignment_controls.sync_from_state()
    for key,fn in [('open',open_tool),('reset',lambda:commit(DEFAULT))]:
        b=QPushButton(tr('transform.'+key))
        b.setToolTip(tr("help.transform." + key))
        b.clicked.connect(fn)
        form.addRow(b)

class TransformView(Preview):
    """Use the main preview camera; only the transform overlay is specialized."""
    def __init__(self,dialog,im,settings):
        super().__init__()
        self.dialog=dialog
        self.setMinimumSize(450,380)
        self.inspector_enabled=False
        self.background_color='checker'
        self.drag=None
        base={**settings,**dict(zip(KEYS,DEFAULT))}
        b,size,scaled,offset=processor.geometry(im, base, original=dialog.original)
        self.base=(*scaled,*offset)
        self.canvas=QRectF(0,0,*size)
        crop=im.crop(b)
        self.transform_rect=QRectF(self.canvas)
        self.display(crop)
        self.item.setTransformationMode(Qt.SmoothTransformation)
        self.set_guides(self.canvas)
        self.update_image()
    def image_rect(self):
        return self.canvas.united(self.transform_rect)
    def update_image(self):
        sx,sy,dx,dy=self.dialog.values()
        w,h,x,y=self.base
        self.transform_rect=QRectF(x+dx,y+dy,max(1,round(w*sx/100)),max(1,round(h*sy/100)))
        self.item.setPos(self.transform_rect.topLeft())
        p=self.item.pixmap()
        self.item.setTransform(QTransform.fromScale(self.transform_rect.width()/p.width(),self.transform_rect.height()/p.height()))
        # Do not change scene bounds or scrollbars during a drag.
        self.viewport().update()
    def expand_navigation(self):
        center=self.mapToScene(self.viewport().rect().center())
        old=self.sceneRect()
        r=self.image_rect()
        z=max(abs(self.transform().m11()),.02)
        dx=max(r.width(),self.viewport().width()/z)
        dy=max(r.height(),self.viewport().height()/z)
        new=old.united(r.adjusted(-dx,-dy,dx,dy))
        if new!=old:
            self.setSceneRect(new)
            self.centerOn(center)
    def handles(self):
        r=self.transform_rect
        return [(a,b,QPointF(r.left()+a*r.width()/2,r.top()+b*r.height()/2)) for a,b in [(0,0),(1,0),(2,0),(0,1),(2,1),(0,2),(1,2),(2,2)]]
    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        self.dialog.alignment.draw(painter, self.canvas)
        painter.save()
        pen=QPen()
        pen.setCosmetic(True)
        painter.setBrush(Qt.NoBrush)
        pen.setColor(QColor('white'))
        painter.setPen(pen)
        painter.drawRect(self.transform_rect)
        d=4/max(.001,self.transform().m11())
        painter.setBrush(QColor('white'))
        for _,_,p in self.handles():
            painter.drawRect(QRectF(p.x()-d,p.y()-d,2*d,2*d))
        painter.restore()
    def mousePressEvent(self,e):
        if e.button()==Qt.MiddleButton or (self.space and e.button()==Qt.LeftButton):
            super().mousePressEvent(e)
            return
        if e.button()!=Qt.LeftButton:
            return
        p=self.mapToScene(e.position().toPoint())
        near=next(((a,b) for a,b,q in self.handles() if (q-p).manhattanLength()*self.transform().m11()<12),None)
        if near is not None or self.transform_rect.contains(p):
            self.drag=(p,QRectF(self.transform_rect),near)
    def mouseMoveEvent(self,e):
        if self.pan is not None:
            super().mouseMoveEvent(e)
            return
        if self.drag is None:
            return
        start_point, start_rect, handle = self.drag
        delta = self.mapToScene(e.position().toPoint()) - start_point
        w,h,x,y=self.base
        # Never mutate the rectangle stored at mouse press. Each event supplies
        # the total displacement from that press, not an incremental delta.
        r = QRectF(start_rect)
        if handle is None:
            r = start_rect.translated(delta)
        else:
            a,b=handle
            old=QRectF(r)
            nw=max(1,r.width()+ (a-1)*delta.x())
            nh=max(1,r.height()+(b-1)*delta.y())
            if self.dialog.lock.isChecked() or e.modifiers() & Qt.ShiftModifier:
                k=nw/old.width() if b==1 or (a!=1 and abs(nw/old.width()-1)>=abs(nh/old.height()-1)) else nh/old.height()
                nw=old.width()*k
                nh=old.height()*k
            nw=max(1,round(w*max(1,min(1600,round(nw/w*100)))/100))
            nh=max(1,round(h*max(1,min(1600,round(nh/h*100)))/100))
            r=QRectF(old.left()+(old.width()-nw)*(2-a)/2,old.top()+(old.height()-nh)*(2-b)/2,nw,nh)
        self.dialog.set_values((round(r.width()/w*100),round(r.height()/h*100),round(r.x()-x),round(r.y()-y)))
    def mouseReleaseEvent(self,e):
        if self.drag is not None and e.button() != Qt.LeftButton:
            return
        was_drag=self.drag is not None
        self.drag=None
        super().mouseReleaseEvent(e)
        if was_drag:
            self.dialog.record_change()
            self.expand_navigation()
    def keyPressEvent(self,e):
        if e.key() in (Qt.Key_Return,Qt.Key_Enter):
            self.dialog.accept()
        elif e.key()==Qt.Key_Escape:
            self.dialog.reject()
        else:
            super().keyPressEvent(e)

class TransformDialog(QDialog):
    def __init__(self,owner,im,settings,locked):
        super().__init__(owner)
        self.setWindowTitle(tr('transform.open'))
        self.resize(850,600)
        layout=QVBoxLayout(self)
        layout.addWidget(QLabel(tr('transform.hint')))
        self.fields=[spin(i) for i in range(4)]
        self.lock=QCheckBox(tr('transform.lock'))
        self.lock.setChecked(locked)
        self.set_values([settings.get(k,v) for k,v in zip(KEYS,DEFAULT)])
        from .alignment import AlignmentControls
        self.alignment = AlignmentState()
        self.alignment.restore(owner.alignment.snapshot())
        self.alignment.enabled = owner.alignment.enabled
        self.alignment.guides = owner.alignment.guides
        self.alignment.opacity = owner.alignment.opacity
        self.history = History(owner.history.limit, owner.history.budget)
        self.history.record(self.snapshot())
        self.original = owner.orig
        self.view=TransformView(self,im,settings)
        layout.addWidget(self.view,1)
        alignment_controls = AlignmentControls(
            self.alignment, self.view,
            lambda: processor.fit(im, {**settings, **dict(zip(KEYS, self.values()))},
                                  original=self.original),
        )
        self.alignment_controls = alignment_controls
        alignment_controls.edited.connect(self.record_change)
        layout.addWidget(alignment_controls)
        form=QFormLayout()
        layout.addLayout(form)
        for i,(k,w) in enumerate(zip(KEYS,self.fields)):
            form.addRow(tr('transform.'+k),w)
            w.setToolTip(tr('help.transform.' + k))
            w.valueChanged.connect(lambda v,i=i:self.changed(i,v))
        form.addRow(self.lock)
        self.lock.setToolTip(tr("help.transform.lock"))
        reset=QPushButton(tr('transform.reset'))
        reset.setToolTip(tr("help.transform.reset"))
        reset.clicked.connect(self.reset_transform)
        form.addRow(reset)
        history_layout = QHBoxLayout()
        self.undo_button = QPushButton(tr('edit.undo'))
        self.redo_button = QPushButton(tr('edit.redo'))
        self.undo_button.setToolTip(tr("help.history.undo"))
        self.redo_button.setToolTip(tr("help.history.redo"))
        self.undo_button.clicked.connect(self.undo_transform)
        self.redo_button.clicked.connect(self.redo_transform)
        history_layout.addWidget(self.undo_button)
        history_layout.addWidget(self.redo_button)
        layout.addLayout(history_layout)
        self.history_shortcuts = []
        for sequence, callback in (
            ('Ctrl+Z', self.undo_transform),
            ('Ctrl+Y', self.redo_transform),
            ('Ctrl+Shift+Z', self.redo_transform),
        ):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)
            self.history_shortcuts.append(shortcut)
        for field in self.findChildren(QSpinBox):
            field.lineEdit().installEventFilter(self)
        self.update_history_buttons()
        buttons=QDialogButtonBox(QDialogButtonBox.Ok|QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
    def showEvent(self,e):
        super().showEvent(e)
        if not getattr(self,"initial_fit",False):
            self.initial_fit=True
            QTimer.singleShot(0,self.view.reset_zoom)
    def values(self):
        return tuple(w.value() for w in self.fields)
    def set_values(self,values):
        for w,v in zip(self.fields,values):
            old=w.blockSignals(True)
            w.setValue(v)
            w.blockSignals(old)
        if hasattr(self,'view'):
            self.view.update_image()
            if self.view.drag is None:
                self.view.expand_navigation()
    def changed(self,i,v):
        values=list(self.values())
        if i<2 and self.lock.isChecked():
            values[1-i]=v
        self.set_values(values)
        self.record_change()

    def eventFilter(self, watched, event):
        # The spin box editor normally reserves Undo for its own text buffer.
        if event.type() in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress):
            if event.matches(QKeySequence.StandardKey.Undo) or event.matches(QKeySequence.StandardKey.Redo) or (
                event.key() == Qt.Key_Y and event.modifiers() == Qt.ControlModifier
            ):
                event.accept()
                if event.type() == QEvent.Type.KeyPress:
                    if event.matches(QKeySequence.StandardKey.Undo):
                        self.undo_transform()
                    else:
                        self.redo_transform()
                return True
        return super().eventFilter(watched, event)

    def update_history_buttons(self) -> None:
        self.undo_button.setEnabled(bool(self.history.past))
        self.redo_button.setEnabled(bool(self.history.future))

    def snapshot(self) -> dict:
        return {'values': self.values(), 'alignment': self.alignment.snapshot()}

    def restore_history(self, state) -> None:
        if state is not None:
            self.set_values(state['values'])
            self.alignment.restore(state['alignment'])
            self.alignment_controls.sync_from_state()
        self.update_history_buttons()

    def record_change(self) -> None:
        self.history.record(self.snapshot())
        self.update_history_buttons()

    def reset_transform(self) -> None:
        self.set_values(DEFAULT)
        self.record_change()

    def undo_transform(self) -> None:
        if self.view.drag is not None:
            return
        self.restore_history(self.history.step())

    def redo_transform(self) -> None:
        if self.view.drag is not None:
            return
        self.restore_history(self.history.step(redo=True))

    def accept(self):
        if self.view.transform_rect.width()*self.view.transform_rect.height()>64*1024*1024:
            QMessageBox.warning(self,tr('transform.open'),'64 MP limit')
            return
        super().accept()
