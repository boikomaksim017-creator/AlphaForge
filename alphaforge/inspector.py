"""Collapsible inspector sections; presentation only."""
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import QWidget, QVBoxLayout, QFormLayout, QPushButton, QScrollArea, QSizePolicy
from .i18n import tr

class Inspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.store = QSettings('AlphaForge', 'Inspector')
        self.forms = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0,0,0,0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setMinimumWidth(270)
        content = QWidget()
        self.stack = QVBoxLayout(content)
        self.stack.setContentsMargins(2,2,2,2)
        self.stack.setSpacing(5)
        scroll.setWidget(content)
        outer.addWidget(scroll,1)
        self.footer = QVBoxLayout()
        outer.addLayout(self.footer)
        for key in ('size','crop','background','alpha','brush','settings','preview'):
            self.add_section(key)
        self.stack.addStretch(1)

    def add_section(self,key):
        header = QPushButton()
        header.setText(tr('inspector.'+key))
        header.setCheckable(True)
        header.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        header.setStyleSheet('QPushButton { text-align:left; padding:7px; font-weight:bold; border:1px solid #515762; border-radius:4px; background-color:#343942; color:#e5e5e5; } QPushButton:hover { background-color:#505763; } QPushButton:checked { background-color:#303f43; border-color:#518b85; } QPushButton:focus { border-color:#70bdb5; }')
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(8,4,8,8)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.AllNonFixedFieldsGrow)
        self.forms[key] = form
        self.stack.addWidget(header)
        self.stack.addWidget(panel)
        def toggle(opened):
            panel.setVisible(opened)
            header.setText(('▼  ' if opened else '▶  ') + tr('inspector.'+key))
            self.store.setValue(key,opened)
        header.toggled.connect(toggle)
        opened = self.store.value(key,key=='size',type=bool)
        header.setChecked(opened)
        toggle(opened)

    def labelForField(self,widget):
        for form in self.forms.values():
            label = form.labelForField(widget)
            if label is not None:
                return label
        return None
