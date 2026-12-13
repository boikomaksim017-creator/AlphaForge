from PySide6.QtWidgets import QSpinBox
from .i18n import tr

def method_names():
    return ['AI — U²-Net','AI — IS-Net','AI — BiRefNet General','AI — BiRefNet Lite',tr('bg.all'),tr('bg.external')]

class ColorSpin(QSpinBox):
    def __init__(self):
        super().__init__()
        self.setRange(0,0xffffff)
        self.setDisplayIntegerBase(16)
        self.setPrefix('#')
        self.setKeyboardTracking(False)
