from .i18n import tr
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from PySide6.QtCore import Qt, QTimer, QSettings, QRectF, QPointF
from PySide6.QtGui import QTransform, QBrush, QColor, QPixmap, QImage
from PySide6.QtWidgets import *
from .preview import Preview
from .tooltips import VIEW_HELP

class AnimationDialog:
    def __init__(self, host):
        self.host = host
    def run(self,data):
        images=dict(data)
        order = list(images)
        w=max(im.width for im in images.values())
        h=max(im.height for im in images.values())
        frames=[]
        for p in order:
            im=images[p]
            canvas=Image.new('RGBA',(w,h))
            canvas.paste(im,((w-im.width)//2,h-im.height))
            frames.append(canvas)
        dialog=QDialog(self.host)
        dialog.setWindowTitle(tr('button.animation'))
        layout=QVBoxLayout(dialog)
        view=Preview()
        layout.addWidget(view,1)
        view.setBackgroundBrush(QBrush(QColor('#777777')))
        settings=QSettings('AlphaForge','AnimationPreview')
        fps=QSpinBox()
        fps.setRange(1,60)
        fps.setValue(settings.value('fps',8,type=int))
        form=QFormLayout()
        layout.addLayout(form)
        form.addRow(tr('animation.run_2'),fps)
        bg=QComboBox()
        bg.addItems([tr('animation.run_3'),tr('animation.run_4'),tr('animation.run_5'),tr('animation.run_6'),tr('animation.run_7')])
        bg.setCurrentIndex(max(0,min(4,settings.value('background',0,type=int))))
        form.addRow(tr('animation.run_8'),bg)
        custom=QColor(settings.value('color','#426c43'))
        custom=custom if custom.isValid() else QColor('#426c43')
        loop=QCheckBox(tr('animation.run_9'))
        loop.setChecked(settings.value('loop',True,type=bool))
        form.addRow(loop)
        for widget,tip in [(fps,tr('animation.run_10')),(bg,tr('animation.run_11')),(loop,tr('animation.run_12'))]:
            widget.setToolTip(tip)
            label_widget=form.labelForField(widget)
            if label_widget is not None:
                label_widget.setToolTip(tip)
        view.setToolTip(VIEW_HELP)
        timer=QTimer(dialog)
        state={'index':0}
        label=QLabel()
        layout.addWidget(label)
        pixmaps=[]
        def rebuild():
            pixmaps.clear()
            colors=['#777777','#ffffff','#000000','#777777',custom.name()]
            color=colors[bg.currentIndex()]
            view.setBackgroundBrush(QBrush(QColor(color)))
            for im in frames:
                base=Image.new('RGBA',(w,h),color)
                if bg.currentIndex()==0:
                    d=ImageDraw.Draw(base)
                    step=max(8,min(w,h)//16)
                    for y in range(0,h,step):
                        for x in range(0,w,step):
                            if (x//step+y//step)%2:
                                d.rectangle((x,y,x+step-1,y+step-1),fill='#b5b5b5')
                base.alpha_composite(im)
                pixmaps.append(QPixmap.fromImage(QImage(base.tobytes(),w,h,QImage.Format_RGBA8888).copy()))
            render()
        def render():
            i=state['index']
            view.im=frames[i]
            view.item.setPixmap(pixmaps[i])
            label.setText(tr('animation.render', v1=i + 1, v2=len(frames), v3=w, v4=h, v5=self.host.frame_label(order[i])))
        def choose_color():
            nonlocal custom
            c=QColorDialog.getColor(custom,dialog,tr('animation.choose_color'))
            if c.isValid():
                custom=c
                bg.setCurrentIndex(4)
                rebuild()
        self.host.btn(form,'button.choose_color',choose_color)
        controls=QHBoxLayout()
        layout.addLayout(controls)
        play=QPushButton(tr('animation.run_14'))
        play.setToolTip(tr('animation.run_15'))
        controls.addWidget(play)
        def pause():
            timer.stop()
            play.setText(tr('animation.pause'))
        def toggle():
            if timer.isActive():
                pause()
            else:
                if state['index']==len(frames)-1 and not loop.isChecked():
                    state['index']=0
                    render()
                timer.start(max(1,round(1000/fps.value())))
                play.setText(tr('animation.run_14'))
        def step(delta):
            pause()
            state['index']=(state['index']+delta)%len(frames)
            render()
        def tick():
            if state['index']==len(frames)-1 and not loop.isChecked():
                pause()
                return
            state['index']=(state['index']+1)%len(frames)
            render()
        play.clicked.connect(toggle)
        self.host.btn(controls,'button.previous',lambda:step(-1))
        self.host.btn(controls,'button.next',lambda:step(1))
        self.host.btn(controls,'button.fit',view.reset_zoom)
        self.host.btn(controls,'button.actual_size',lambda:view.resetTransform())
        timer.timeout.connect(tick)
        fps.valueChanged.connect(lambda v:timer.setInterval(max(1,round(1000/v))))
        bg.currentIndexChanged.connect(lambda _:rebuild())
        view.setSceneRect(QRectF(0,0,w,h))
        rebuild()
        dialog.resize(850,700)
        QTimer.singleShot(0,view.reset_zoom)
        timer.start(max(1,round(1000/fps.value())))
        dialog.exec()
        timer.stop()
        settings.setValue('fps',fps.value())
        settings.setValue('background',bg.currentIndex())
        settings.setValue('color',custom.name())
        settings.setValue('loop',loop.isChecked())
        settings.sync()

