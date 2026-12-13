"""Offline, localized background-removal reference."""
from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton
from .i18n import tr
from html import escape


def show_background_help(parent):
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr('guide.title'))
    dialog.resize(780, 650)
    layout = QVBoxLayout(dialog)
    browser = QTextBrowser(dialog)
    browser.setOpenExternalLinks(False)
    sections = ('intro', 'u2net', 'isnet', 'biref', 'lite', 'color', 'external', 'settings', 'alpha', 'workflow', 'loading', 'fitting')
    browser.setHtml(''.join('<h2>'+escape(tr('guide.'+s+'.title'))+'</h2>'+''.join('<p>'+escape(p)+'</p>' for p in tr('guide.'+s+'.body').split('\n')) for s in sections))
    layout.addWidget(browser)
    close = QPushButton(tr('guide.close'), dialog)
    close.clicked.connect(dialog.accept)
    layout.addWidget(close)
    dialog.exec()
