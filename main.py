import multiprocessing

if __name__ == "__main__":
    multiprocessing.freeze_support()

import sys
import time
from pathlib import Path
from PySide6.QtGui import QIcon, QPalette, QColor
import ctypes
from PySide6.QtWidgets import QApplication
from PySide6.QtWidgets import QSplashScreen
from PySide6.QtGui import QPixmap
from PySide6.QtCore import Qt, QTimer
from alphaforge.i18n import tr

if __name__=='__main__':
    if sys.platform == 'win32':
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID('AlphaForge.AssetStudio')
    app=QApplication(sys.argv)
    app.setApplicationName('AlphaForge')
    app.setWindowIcon(QIcon(str(Path(__file__).parent/'alphaforge'/'assets'/'icon.ico')))
    app.setStyle('Fusion')
    app.setStyleSheet('QToolTip { color: #f0f0f0; background-color: #343942; border: 1px solid #707782; padding: 4px; } QWidget { background: #23262c; color: #e5e5e5; } QPushButton, QComboBox, QSpinBox, QListWidget { background: #343942; border: 1px solid #515762; padding: 5px; } QPushButton:hover { background: #505763; } QListWidget::item:selected { background: #805d42; }')
    palette=app.palette()
    for role,color in [(QPalette.Window,"#23262c"),(QPalette.Base,"#23262c"),(QPalette.Button,"#343942"),(QPalette.WindowText,"#e5e5e5"),(QPalette.Text,"#e5e5e5"),(QPalette.ButtonText,"#e5e5e5")]:
        palette.setColor(role,QColor(color))
    app.setPalette(palette)
    logo=QPixmap(str(Path(__file__).parent/"alphaforge"/"assets"/"logo.png")).scaled(520,360,Qt.KeepAspectRatio,Qt.SmoothTransformation)
    splash=QSplashScreen(logo,Qt.WindowStaysOnTopHint)
    splash.show()
    started=time.monotonic()
    splash.showMessage(tr("app.loading")+"  v0.39.0",Qt.AlignBottom|Qt.AlignHCenter,Qt.white)
    app.processEvents()
    from alphaforge.window import Window
    window=Window()
    window.setAutoFillBackground(True)
    window.ensurePolished()
    def reveal():
        window.show()
        window.repaint()
        # Let the native window and its children paint before removing the splash.
        QTimer.singleShot(100,lambda:splash.finish(window))
    QTimer.singleShot(max(0,round(3000-(time.monotonic()-started)*1000)),reveal)
    sys.exit(app.exec())

