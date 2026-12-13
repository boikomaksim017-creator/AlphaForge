from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview
from .tooltips import VIEW_HELP

class AtlasDialog:
    def __init__(self, host):
        self.host = host
    def run(self,data):
        images=dict(data)
        dialog=QDialog(self.host)
        dialog.setWindowTitle(tr('atlas.run'))
        layout=QVBoxLayout(dialog)
        lst=QListWidget()
        lst.setDragDropMode(QAbstractItemView.InternalMove)
        for p in [p for p in self.host.atlas_state.get('order',[]) if p in images]+[p for p in images if p not in self.host.atlas_state.get('order',[])]:
            item=QListWidgetItem(self.host.frame_label(p))
            item.setData(Qt.UserRole,p)
            lst.addItem(item)
        layout.addWidget(lst)
        form=QFormLayout()
        layout.addLayout(form)
        w=QSpinBox()
        h=QSpinBox()
        cols=QSpinBox()
        sizes=[]
        for im in images.values():
            sizes.append(im.size)
        for control,value in [(w,max(x for x,y in sizes)),(h,max(y for x,y in sizes)),(cols,min(4,len(sizes)))]:
            control.setRange(1,8192)
            control.setValue(value)
        cols.setMaximum(max(1,len(sizes)))
        cols.setValue(min(len(sizes),max(1,int(self.host.atlas_state.get('cols',min(4,len(sizes)))))))
        if self.host.atlas_state.get('layout')=='row':
            cols.setValue(len(sizes))
        elif self.host.atlas_state.get('layout')=='column':
            cols.setValue(1)
        form.addRow(tr('atlas.run_2'),w)
        form.addRow(tr('atlas.run_3'),h)
        form.addRow(tr('atlas.run_4'),cols)
        view=Preview()
        layout.addWidget(view,1)
        state={'layout':self.host.atlas_state.get('layout','grid')}
        lst.setToolTip(tr('atlas.run_5'))
        for widget,tip in [(w,tr('atlas.run_6')),(h,tr('atlas.run_7')),(cols,tr('atlas.run_8'))]:
            widget.setToolTip(tip)
            form.labelForField(widget).setToolTip(tip)
        view.setToolTip(VIEW_HELP)
        dimensions=QLabel()
        layout.addWidget(dimensions)
        buttons=QHBoxLayout()
        form.addRow(buttons)
        def set_layout(mode):
            cols.setValue(lst.count() if mode=='row' else 1)
            state['layout']=mode
            preview()
        self.host.btn(buttons,'button.row',lambda:set_layout('row'))
        self.host.btn(buttons,'button.column',lambda:set_layout('column'))
        self.host.btn(buttons,'button.auto_cell',lambda:reset_size())
        def reset_size():
            w.setValue(max(x for x,y in sizes))
            h.setValue(max(y for x,y in sizes))
            preview()
        def update_dimensions(*args):
            rows=(lst.count()+cols.value()-1)//cols.value()
            dimensions.setText(tr('atlas.update_dimensions', v1=lst.count(), v2=cols.value(), v3=rows, v4=w.value() * cols.value(), v5=h.value() * rows))
        def manual_columns(*args):
            state['layout']='grid'
            update_dimensions()
        cols.valueChanged.connect(manual_columns)
        w.valueChanged.connect(update_dimensions)
        h.valueChanged.connect(update_dimensions)
        update_dimensions()
        def build():
            cw,ch,c=w.value(),h.value(),cols.value()
            rows=(lst.count()+c-1)//c
            if cw*c*ch*rows>64000000:
                raise ValueError(tr('atlas.build'))
            out=Image.new('RGBA',(cw*c,ch*rows))
            for i in range(lst.count()):
                im=images[lst.item(i).data(Qt.UserRole)]
                if im.width>cw or im.height>ch:
                    raise ValueError(tr('atlas.build_2'))
                out.paste(im,(i%c*cw+(cw-im.width)//2,i//c*ch+ch-im.height))
            return out
        def preview():
            try:
                view.display(build())
            except Exception as e:
                QMessageBox.warning(dialog,tr('atlas.preview'),str(e))
        def save():
            try:
                out=build()
                p,_=QFileDialog.getSaveFileName(dialog,tr('atlas.save'),str(Path(self.host.last_export or '.')/'atlas.png'),tr('atlas.save_2'))
                if p:
                    out.save(p)
                    self.host.last_export=str(Path(p).parent)
                    dialog.accept()
            except Exception as e:
                QMessageBox.warning(dialog,tr('atlas.preview'),str(e))
        self.host.btn(layout,'button.refresh_atlas',preview)
        self.host.btn(layout,'button.save_png',save)
        dialog.resize(950,750)
        preview()
        QTimer.singleShot(0,view.reset_zoom)
        dialog.exec()
        self.host.atlas_state.update(dict(w=w.value(),h=h.value(),cols=cols.value(),layout=state['layout'],order=[lst.item(i).data(Qt.UserRole) for i in range(lst.count())]))
        self.host.save_session()

