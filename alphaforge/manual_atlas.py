"""Free placement atlas; integer coordinates, no resampling."""
from copy import deepcopy
from pathlib import Path
from PIL import Image
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QPixmap,QImage,QPen,QColor,QPainter,QKeySequence,QShortcut
from PySide6.QtWidgets import *
from .i18n import tr
from .history import History

def compose(images, placements):
    if not placements:
        raise ValueError(tr('manual.empty'))
    w=max(p['x']+images[p['path']].width for p in placements)
    h=max(p['y']+images[p['path']].height for p in placements)
    if min(w,h)<1 or w*h>64000000 or any(min(p['x'],p['y'])<0 for p in placements):
        raise ValueError(tr('manual.bounds'))
    out=Image.new('RGBA',(w,h))
    for p in placements:
        out.alpha_composite(images[p['path']],(p['x'],p['y']))
    return out

class Item(QGraphicsPixmapItem):
    def __init__(self,editor,p):
        im=editor.images[p['path']]
        raw=im.tobytes()
        pix=QPixmap.fromImage(QImage(raw,im.width,im.height,im.width*4,QImage.Format_RGBA8888).copy())
        super().__init__(pix)
        self.editor=editor
        self.path=p['path']
        self.setPos(p['x'],p['y'])
        self.setFlags(self.GraphicsItemFlag.ItemIsMovable|self.GraphicsItemFlag.ItemIsSelectable|self.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setShapeMode(self.ShapeMode.BoundingRectShape)
    def itemChange(self,change,value):
        if change==self.GraphicsItemChange.ItemPositionChange and self.scene():
            x,y=value.x(),value.y()
            e=self.editor
            if e.dragging and e.snap.isChecked():
                g=e.step.value()
                x=round(x/g)*g
                y=round(y/g)*g
                # Match nearby edges and centers, with a screen-space tolerance.
                for axis in (0,1):
                    v=x if axis==0 else y
                    size=self.pixmap().width() if axis==0 else self.pixmap().height()
                    candidates=[]
                    for other in e.items:
                        if other is self or other.isSelected():
                            continue
                        start=other.x() if axis==0 else other.y()
                        length=other.pixmap().width() if axis==0 else other.pixmap().height()
                        candidates.extend(start+b-a for a in (0,size/2,size) for b in (0,length/2,length))
                    if candidates:
                        best=min(candidates,key=lambda n:abs(n-v))
                        if abs(best-v)<=8/max(.01,e.view.transform().m11()):
                            if axis==0:
                                x=best
                            else:
                                y=best
            return QPointF(max(0,round(x)),max(0,round(y)))
        return super().itemChange(change,value)

class View(QGraphicsView):
    def __init__(self,e):
        super().__init__(e.scene)
        self.e=e
        self.setDragMode(self.DragMode.RubberBandDrag)
        self.setTransformationAnchor(self.ViewportAnchor.AnchorUnderMouse)
        self.setBackgroundBrush(QColor('#393939'))
        self.pan=None
    def wheelEvent(self,event):
        k=1.2 if event.angleDelta().y()>0 else 1/1.2
        if .03<self.transform().m11()*k<32:
            self.scale(k,k)
    def mousePressEvent(self,event):
        if event.button()==Qt.MiddleButton:
            self.pan=event.position()
            event.accept()
            return
        self.e.dragging=True
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self.pan is not None:
            d=event.position()-self.pan
            self.pan=event.position()
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()-round(d.x()))
            self.verticalScrollBar().setValue(self.verticalScrollBar().value()-round(d.y()))
            return
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MiddleButton:
            self.pan=None
            return
        super().mouseReleaseEvent(event)
        self.e.dragging=False
        self.e.record()
    def drawBackground(self,painter,rect):
        super().drawBackground(painter,rect)
        g=self.e.step.value()
        if g*self.transform().m11()<8:
            return
        painter.setPen(QPen(QColor('#505050'),0))
        for x in range(int(rect.left())//g*g,int(rect.right())+1,g):
            painter.drawLine(QPointF(x,rect.top()),QPointF(x,rect.bottom()))
        for y in range(int(rect.top())//g*g,int(rect.bottom())+1,g):
            painter.drawLine(QPointF(rect.left(),y),QPointF(rect.right(),y))

class ManualAtlas(QDialog):
    def __init__(self,host,data):
        super().__init__(host)
        self.host=host
        self.images=dict(data)
        self.items=[]
        self.dragging=False
        self.syncing=False
        self.setWindowTitle(tr('manual.title'))
        self.resize(1100,760)
        root=QVBoxLayout(self)
        bar=QHBoxLayout()
        root.addLayout(bar)
        self.step=QSpinBox()
        self.step.setRange(1,4096)
        self.step.setValue(host.atlas_state.get('manual_step',16))
        self.snap=QCheckBox(tr('manual.snap'))
        self.snap.setChecked(True)
        bar.addWidget(self.snap)
        bar.addWidget(QLabel(tr('manual.step')))
        bar.addWidget(self.step)
        self.step.setToolTip(tr("help.manual.step"))
        self.snap.setToolTip(tr("help.manual.snap"))
        self.scene=QGraphicsScene(self)
        self.scene.setSceneRect(0,0,8192,8192)
        self.view=View(self)
        self.step.valueChanged.connect(lambda _:self.view.viewport().update())
        body=QHBoxLayout()
        root.addLayout(body,1)
        self.library=QListWidget()
        body.addWidget(self.library,1)
        body.addWidget(self.view,4)
        for p,im in self.images.items():
            item=QListWidgetItem(f'{self.host.frame_label(p)} ({im.width}×{im.height})')
            item.setData(Qt.UserRole,p)
            self.library.addItem(item)
        self.library.setCurrentRow(0)
        self.library.itemDoubleClicked.connect(lambda _:self.add())
        self.button(bar,'manual.add',self.add)
        self.button(bar,'manual.remove',self.remove)
        self.x=QSpinBox()
        self.y=QSpinBox()
        for label,w in [('X',self.x),('Y',self.y)]:
            w.setRange(0,65535)
            w.setKeyboardTracking(False)
            bar.addWidget(QLabel(label))
            bar.addWidget(w)
            w.valueChanged.connect(self.coordinate)
        self.scene.selectionChanged.connect(self.selection)
        tools=QHBoxLayout()
        root.addLayout(tools)
        for key in ('left','cx','right','top','cy','bottom','baseline','dx','dy'):
            self.button(tools,'manual.'+key,lambda k=key:self.align(k))
        foot=QHBoxLayout()
        root.addLayout(foot)
        self.info=QLabel()
        foot.addWidget(self.info)
        self.button(foot,'manual.undo',lambda:self.undo(False))
        self.button(foot,'manual.redo',lambda:self.undo(True))
        self.button(foot,'manual.save',self.export)
        self.button(foot,'manual.close',self.accept)
        self.history=History()
        self.restore([p for p in host.atlas_state.get('manual',[]) if p['path'] in self.images])
        self.record()
        for key,fn in [('Ctrl+Z',lambda:self.undo(False)),('Ctrl+Y',lambda:self.undo(True)),('Delete',self.remove),('Left',lambda:self.nudge(-1,0)),('Right',lambda:self.nudge(1,0)),('Up',lambda:self.nudge(0,-1)),('Down',lambda:self.nudge(0,1))]:
            shortcut=QShortcut(QKeySequence(key),self.view)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.activated.connect(fn)
        self.view.centerOn(400,300)
    def button(self,layout,key,fn):
        b=QPushButton(tr(key))
        b.setToolTip(tr("help."+key))
        b.clicked.connect(lambda _:fn())
        layout.addWidget(b)
    def placements(self):
        return [dict(path=i.path,x=round(i.x()),y=round(i.y())) for i in self.items]
    def restore(self,ps):
        self.items=[]
        self.scene.clear()
        for p in ps:
            self.insert(p)
    def insert(self,p):
        i=Item(self,p)
        self.scene.addItem(i)
        self.items.append(i)
        i.setZValue(len(self.items))
        return i
    def record(self):
        ps=self.placements()
        self.history.record({'placements':ps})
        self.info.setText(tr('manual.count',n=len(ps),w=max((p['x']+self.images[p['path']].width for p in ps),default=0),h=max((p['y']+self.images[p['path']].height for p in ps),default=0)))
        self.selection()
    def undo(self,redo):
        d=self.history.step(redo)
        if d is not None:
            self.restore(d['placements'])
            self.record()
    def add(self):
        row=self.library.currentItem()
        if row is None:
            return
        p=row.data(Qt.UserRole)
        x=max((i.x()+i.pixmap().width() for i in self.items),default=0)
        self.scene.clearSelection()
        self.insert(dict(path=p,x=int(x),y=0)).setSelected(True)
        self.record()
    def selected(self):
        return [i for i in self.items if i.isSelected()]
    def remove(self):
        for i in self.selected():
            self.items.remove(i)
            self.scene.removeItem(i)
        self.record()
    def selection(self):
        if not hasattr(self,'x'):
            return
        items=self.selected()
        self.syncing=True
        for w in (self.x,self.y):
            w.setEnabled(len(items)==1)
        if len(items)==1:
            self.x.setValue(round(items[0].x()))
            self.y.setValue(round(items[0].y()))
        self.syncing=False
    def coordinate(self,*args):
        if self.syncing:
            return
        items=self.selected()
        if len(items)==1:
            items[0].setPos(self.x.value(),self.y.value())
            self.record()
    def nudge(self,x,y):
        for i in self.selected():
            i.moveBy(x,y)
        self.record()
    def align(self,key):
        items=self.selected()
        if len(items)<2:
            return
        def bounds(i):
            if key=='baseline':
                b=self.images[i.path].getchannel('A').getbbox()
                return i.y()+(b[3] if b else i.pixmap().height())
            return {'left':i.x(),'cx':i.x()+i.pixmap().width()/2,'right':i.x()+i.pixmap().width(),'top':i.y(),'cy':i.y()+i.pixmap().height()/2,'bottom':i.y()+i.pixmap().height()}.get(key,0)
        if key in ('dx','dy'):
            axis=key=='dx'
            pos=lambda i:i.x() if axis else i.y()
            size=lambda i:i.pixmap().width() if axis else i.pixmap().height()
            items.sort(key=pos)
            start=pos(items[0])
            end=pos(items[-1])+size(items[-1])
            gap=(end-start-sum(map(size,items)))/(len(items)-1)
            for i in items:
                i.setPos(start,i.y()) if axis else i.setPos(i.x(),start)
                start+=size(i)+gap
        else:
            target=min(map(bounds,items)) if key in ('left','top') else max(map(bounds,items)) if key in ('right','bottom','baseline') else sum(map(bounds,items))/len(items)
            for i in items:
                d=target-bounds(i)
                i.moveBy(d,0) if key in ('left','cx','right') else i.moveBy(0,d)
        self.record()
    def export(self):
        try:
            out=compose(self.images,self.placements())
            p,_=QFileDialog.getSaveFileName(self,tr('manual.save'),str(Path(self.host.last_export or '.')/'atlas.png'),'PNG (*.png)')
            if p:
                out.save(p if p.lower().endswith('.png') else p+'.png')
                self.host.last_export=str(Path(p).parent)
        except Exception as e:
            QMessageBox.warning(self,tr('manual.title'),str(e))
    def run(self):
        self.exec()
        self.host.atlas_state.update(manual=self.placements(),manual_step=self.step.value())
        self.host.save_session()
