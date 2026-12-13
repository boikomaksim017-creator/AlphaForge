from .i18n import tr
from .crop_geometry import place_crop
import time, math
from PIL import Image, ImageDraw
from PySide6.QtCore import Qt, Signal, QRect, QPoint, QPointF, QRectF, QTimer
from PySide6.QtGui import QImage, QPixmap, QPen, QColor, QBrush, QPainterPath, QTransform
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene, QToolTip

class Preview(QGraphicsView):
    color_picked=Signal(int,int)
    timed_stroke=Signal(int,int,float)
    stroke_started=Signal()
    stroke_finished=Signal()
    stroke=Signal(int,int)
    cropped=Signal(object)
    crop_size_changed = Signal(int, int)
    crop_edited = Signal()
    info=Signal(str)
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setMinimumSize(180,240)
        self.im=None
        self.crop_mode=False
        self.alignment = None
        self.keep_crop = False
        self.lock_crop = False
        self.show_crop_anchor = False
        self.start=None
        self.selection=None
        self.pan=None
        self.space=False
        self.move_rect=None
        self.corner=None
        self.setTransformationAnchor(QGraphicsView.NoAnchor)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        self.viewport().setMouseTracking(True)
        self.item=self.scene().addPixmap(QPixmap())
        self.item.setTransformationMode(Qt.FastTransformation)
        self.shade=self.scene().addPath(QPainterPath(),QPen(Qt.NoPen),QBrush(QColor(0,0,0,120)))
        self.shade.setZValue(1)
        pen=QPen(QColor('#e5a450'))
        pen.setCosmetic(True)
        self.rect=self.scene().addRect(QRectF(),pen)
        self.rect.setZValue(2)
        self.brush_config=lambda:(0,1)
        self.paint_point=None
        self.paint_time=0
        self.brush_timer=QTimer(self)
        self.brush_timer.setInterval(40)
        self.brush_timer.timeout.connect(self.brush_tick)
        pen=QPen(QColor('#ffffff'))
        pen.setCosmetic(True)
        self.brush_outline=self.scene().addPath(QPainterPath(),pen)
        self.brush_outline.setZValue(3)
        self.background_color='#777777'
        self.inspector_enabled=True
        self.hover_pos=None
        self.hover_timer=QTimer(self)
        self.hover_timer.setSingleShot(True)
        self.hover_timer.setInterval(500)
        self.hover_timer.timeout.connect(self.show_alpha)
    def set_guides(self,rect=None,anchor=None,size=None):
        self.guide_rect=rect
        self.guide_anchor=anchor
        self.guide_size=size
        self.viewport().update()
    def drawForeground(self,painter,rect):
        super().drawForeground(painter,rect)
        if self.crop_mode and self.selection and self.alignment is not None:
            self.alignment.draw(painter, self.selection)
        if self.crop_mode and self.show_crop_anchor and self.selection:
            painter.save()
            pen = QPen(QColor("#e5a450"))
            pen.setCosmetic(True)
            painter.setPen(pen)
            pivot = self.alignment.pivot if self.alignment else (50, 100)
            anchor = self.selection.topLeft() + QPointF(
                self.selection.width() * pivot[0] / 100,
                self.selection.height() * pivot[1] / 100,
            )
            radius = 6 / max(abs(self.transform().m11()), 0.001)
            painter.drawLine(anchor - QPointF(radius, 0), anchor + QPointF(radius, 0))
            painter.drawLine(anchor - QPointF(0, radius), anchor + QPointF(0, radius))
            painter.restore()
        r=getattr(self,'guide_rect',None)
        if r is None:
            return
        painter.save()
        pen=QPen(QColor('#55e0ce'))
        pen.setCosmetic(True)
        pen.setStyle(Qt.DashLine)
        painter.setPen(pen)
        if getattr(self,'guide_visible',True):
            painter.drawRect(r)
            painter.save()
            painter.resetTransform()
            pt=self.mapFromScene(r.topLeft())
            painter.drawText(pt+QPoint(5,15),self.guide_size or '')
            painter.restore()
        a=self.guide_anchor
        if a is not None and getattr(self,'anchor_visible',False):
            pen.setColor(QColor('#e5a450'))
            pen.setStyle(Qt.SolidLine)
            painter.setPen(pen)
            d=6/max(abs(self.transform().m11()),0.001)
            painter.drawLine(QPointF(a.x()-d,a.y()),QPointF(a.x()+d,a.y()))
            painter.drawLine(QPointF(a.x(),a.y()-d),QPointF(a.x(),a.y()+d))
        painter.restore()
    def hide_alpha(self):
        self.hover_timer.stop()
        self.hover_pos=None
        QToolTip.hideText()
    def show_alpha(self):
        if not self.inspector_enabled or self.im is None or self.hover_pos is None or self.paint_point is not None or self.pan is not None or self.start is not None:
            return
        p=self.mapToScene(self.hover_pos)
        x,y=math.floor(p.x()),math.floor(p.y())
        if 0<=x<self.im.width and 0<=y<self.im.height:
            a=self.im.getpixel((x,y))[3]
            QToolTip.showText(self.viewport().mapToGlobal(self.hover_pos),tr('inspector.pixel',x=x,y=y,a=a,opacity=f'{a/255*100:.1f}',transparency=f'{(255-a)/255*100:.1f}'),self.viewport())
    def set_preview_background(self,color):
        self.background_color=color
        if self.im is not None:
            self.display(self.im)
    def brush_tick(self):
        if self.paint_point is None:
            return
        now=time.monotonic()
        dt=now-self.paint_time
        self.paint_time=now
        if self.brush_config()[0] in (3,4,7):
            self.timed_stroke.emit(*self.paint_point,dt)
    def brush_move(self,p):
        mode,size=self.brush_config()
        x,y=math.floor(p.x()),math.floor(p.y())
        path=QPainterPath()
        if mode and not self.crop_mode and self.im and 0<=x<self.im.width and 0<=y<self.im.height:
            r=QRectF(x-(size-1)//2,y-(size-1)//2,size,size)
            if size==1:
                path.addRect(r)
            else:
                path.addEllipse(r)
        self.brush_outline.setPath(path)
        if self.paint_point is None:
            return
        ox,oy=self.paint_point
        n=max(1,math.ceil(math.hypot(x-ox,y-oy)/max(1,size/4)))
        now=time.monotonic()
        dt=now-self.paint_time
        self.paint_time=now
        for j in range(1,n+1):
            px=round(ox+(x-ox)*j/n)
            py=round(oy+(y-oy)*j/n)
            if mode in (3,4,7):
                self.timed_stroke.emit(px,py,dt/n)
            elif mode:
                self.stroke.emit(px,py)
        self.paint_point=(x,y)
    def leaveEvent(self,e):
        self.hide_alpha()
        self.brush_outline.setPath(QPainterPath())
        super().leaveEvent(e)
    def display(self,im):
        fresh=self.im is None or self.im.size!=im.size
        self.im=im
        # Qt composites the transparent pixmap over a cached scene brush.
        key=(im.size,self.background_color)
        if getattr(self,'background_key',None)!=key:
            self.background_key=key
            if self.background_color=='checker':
                step=max(8,min(im.size)//16)
                tile=QPixmap(step*2,step*2)
                tile.fill(QColor('#b5b5b5'))
                from PySide6.QtGui import QPainter
                painter=QPainter(tile)
                painter.fillRect(step,0,step,step,QColor('#777777'))
                painter.fillRect(0,step,step,step,QColor('#777777'))
                painter.end()
                self.setBackgroundBrush(QBrush(tile))
            else:
                self.setBackgroundBrush(QBrush(QColor(self.background_color)))
        self.item.setPixmap(QPixmap.fromImage(QImage(im.tobytes(),im.width,im.height,QImage.Format_RGBA8888).copy()))
        if fresh:
            self.update_navigation_bounds()
        if fresh:
            self.clear_selection()
            self.reset_zoom()
    def image_rect(self):
        return QRectF(0,0,self.im.width,self.im.height) if self.im is not None else QRectF()
    def update_navigation_bounds(self):
        if self.im is None:
            return
        r=self.image_rect()
        # Reserve screen-sized margins even at low zoom; never change image coordinates.
        z=max(abs(self.transform().m11()),0.02)
        dx=max(r.width(),self.viewport().width()/z)
        dy=max(r.height(),self.viewport().height()/z)
        self.setSceneRect(r.adjusted(-dx,-dy,dx,dy))
    def reset_zoom(self):
        if self.im is not None:
            self.fitInView(self.image_rect(),Qt.KeepAspectRatio)
            self.update_navigation_bounds()
            self.centerOn(self.image_rect().center())
    def resizeEvent(self,e):
        has_image = getattr(self, 'im', None) is not None
        center = self.mapToScene(self.viewport().rect().center()) if has_image else None
        super().resizeEvent(e)
        if has_image:
            self.update_navigation_bounds()
            self.centerOn(center)
    def clear_selection(self):
        self.selection=None
        self.start=None
        self.move_rect = None
        self.corner = None
        self.rect.setRect(QRectF())
        self.shade.setPath(QPainterPath())
    def point(self,e):
        return self.mapToScene(e.position().toPoint())
    def bounded(self,p):
        return QPointF(max(0,min(self.im.width,p.x())),max(0,min(self.im.height,p.y())))
    def update_selection(self,r):
        bounds = r.normalized().intersected(self.image_rect())
        left, top = round(bounds.left()), round(bounds.top())
        right, bottom = round(bounds.right()), round(bounds.bottom())
        self.selection = QRectF(left, top, right - left, bottom - top)
        self.crop_size_changed.emit(int(self.selection.width()), int(self.selection.height()))
        self.viewport().update()
        self.rect.setRect(self.selection)
        path=QPainterPath()
        path.addRect(self.image_rect())
        hole=QPainterPath()
        hole.addRect(self.selection)
        self.shade.setPath(path.subtracted(hole))
        self.info.emit(tr('preview.update_selection', v1=int(self.selection.x()), v2=int(self.selection.y()), v3=int(self.selection.width()), v4=int(self.selection.height())))
    def set_crop_mode(self, enabled: bool) -> None:
        self.crop_mode = enabled
        if not enabled:
            self.clear_selection()
        self.viewport().update()

    def move_crop(self, x: int, y: int, width: int, height: int) -> None:
        if self.im is None:
            return
        left, top, right, bottom = place_crop(
            x, y, width, height, self.im.width, self.im.height
        )
        self.update_selection(QRectF(left, top, right - left, bottom - top))

    def wheelEvent(self,e):
        self.hide_alpha()
        delta=e.angleDelta().y()
        if self.im is None or not delta:
            e.accept()
            return
        k=1.2**(delta/120.0)
        pos=e.position().toPoint()
        before=self.mapToScene(pos)
        if .02<self.transform().m11()*k<40:
            self.scale(k,k)
            # Explicitly keep the same scene point under the cursor.
            self.update_navigation_bounds()
            after=self.mapFromScene(before)
            h=self.horizontalScrollBar()
            v=self.verticalScrollBar()
            h.setValue(h.value()+after.x()-pos.x())
            v.setValue(v.value()+after.y()-pos.y())
        e.accept()
    def mousePressEvent(self,e):
        self.hide_alpha()
        if e.button()==Qt.MiddleButton or (self.space and e.button()==Qt.LeftButton):
            self.pan=e.position().toPoint()
            self.setCursor(Qt.ClosedHandCursor)
            return
        if self.im is None or e.button()!=Qt.LeftButton:
            return
        pick=getattr(self,'background_pick',None)
        if pick is not None:
            self.background_pick=None
            raw=self.point(e)
            x,y=math.floor(raw.x()),math.floor(raw.y())
            if 0<=x<self.im.width and 0<=y<self.im.height:
                pick(x,y)
            e.accept()
            return
        p=self.bounded(self.point(e))
        if self.crop_mode:
            if self.selection and self.lock_crop:
                if self.selection.contains(p):
                    self.start = self.point(e)
                    self.move_rect = QRectF(self.selection)
                return
            if self.selection and self.selection.contains(p):
                corners=[self.selection.topLeft(),self.selection.topRight(),self.selection.bottomLeft(),self.selection.bottomRight()]
                near=min(range(4),key=lambda i:(corners[i]-p).manhattanLength())
                if (corners[near]-p).manhattanLength()*self.transform().m11()<14:
                    self.start=corners[3-near]
                    self.corner=True
                else:
                    self.start=self.point(e)
                    self.move_rect=QRectF(self.selection)
            else:
                self.start=p
                self.update_selection(QRectF(p,p))
        else:
            raw=self.point(e)
            if not self.image_rect().contains(raw) or raw.x()>=self.im.width or raw.y()>=self.im.height:
                return
            mode,_=self.brush_config()
            if not mode:
                return
            if mode==7 and e.modifiers() & Qt.AltModifier:
                raw=self.point(e)
                x,y=math.floor(raw.x()),math.floor(raw.y())
                if 0<=x<self.im.width and 0<=y<self.im.height:
                    self.color_picked.emit(x,y)
                e.accept()
                return
            self.stroke_started.emit()
            self.paint_point=(int(p.x()),int(p.y()))
            self.paint_time=time.monotonic()
            if mode in (3,4,7):
                self.brush_timer.start()
            else:
                self.stroke.emit(*self.paint_point)
    def mouseMoveEvent(self,e):
        self.hide_alpha()
        if self.inspector_enabled and not e.buttons() and self.im is not None:
            self.hover_pos=e.position().toPoint()
            self.hover_timer.start()
        if self.pan is not None:
            p=e.position().toPoint()
            d=p-self.pan
            self.pan=p
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()-d.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value()-d.y())
            return
        if self.im is None:
            return
        p=self.bounded(self.point(e))
        if self.start is not None:
            if self.move_rect is not None:
                moved = self.move_rect.translated(self.point(e) - self.start)
                self.move_crop(round(moved.x()), round(moved.y()),
                               int(moved.width()), int(moved.height()))
            else:
                self.update_selection(QRectF(self.start,p))
        elif not self.crop_mode:
            self.brush_move(self.point(e) if self.paint_point is None else p)
    def mouseReleaseEvent(self,e):
        if e.button()==Qt.LeftButton and self.paint_point is not None:
            self.brush_timer.stop()
            self.brush_tick()
            self.paint_point=None
            self.stroke_finished.emit()
        if self.crop_mode and self.start is not None and e.button() == Qt.LeftButton:
            self.crop_edited.emit()
        self.pan=None
        self.start=None
        self.move_rect=None
        self.corner=None
        self.unsetCursor()
    def mouseDoubleClickEvent(self,e):
        if e.button()==Qt.MiddleButton:
            self.reset_zoom()
        elif e.button()==Qt.LeftButton:
            self.mousePressEvent(e)
    def keyPressEvent(self,e):
        if e.key()==Qt.Key_Space:
            self.space=True
        elif e.key()==Qt.Key_F:
            self.reset_zoom()
        elif e.key()==Qt.Key_1:
            self.resetTransform()
            self.update_navigation_bounds()
        elif self.crop_mode and self.selection and e.key() in (Qt.Key_Left, Qt.Key_Right, Qt.Key_Up, Qt.Key_Down):
            step = 10 if e.modifiers() & Qt.ShiftModifier else 1
            dx = step * (int(e.key() == Qt.Key_Right) - int(e.key() == Qt.Key_Left))
            dy = step * (int(e.key() == Qt.Key_Down) - int(e.key() == Qt.Key_Up))
            self.move_crop(int(self.selection.x()) + dx, int(self.selection.y()) + dy,
                           int(self.selection.width()), int(self.selection.height()))
            self.crop_edited.emit()
            e.accept()
        elif e.key()==Qt.Key_Escape:
            self.clear_selection()
            if self.crop_mode:
                self.crop_edited.emit()
        elif e.key() in (Qt.Key_Return,Qt.Key_Enter):
            self.confirm()
        else:
            super().keyPressEvent(e)
    def keyReleaseEvent(self,e):
        if e.key()==Qt.Key_Space:
            self.space=False
        else:
            super().keyReleaseEvent(e)
    def confirm(self):
        if self.crop_mode and self.selection and self.selection.width()>=1 and self.selection.height()>=1:
            r=self.selection
            b = (int(r.left()), int(r.top()), int(r.right()), int(r.bottom()))
            if not self.keep_crop:
                self.clear_selection()
            self.cropped.emit(b)

