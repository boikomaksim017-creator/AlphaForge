"""Display the bundled user manual without an internet connection."""
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtWidgets import QDialog, QVBoxLayout, QTextBrowser, QPushButton

from .i18n import LANGUAGE, tr


def show_user_manual(parent) -> None:
    language = 'en' if LANGUAGE == 'en' else 'ru'
    manual_path = Path(__file__).with_name('docs') / f'user_manual_{language}.html'
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr('manual.title'))
    dialog.resize(850, 680)
    layout = QVBoxLayout(dialog)
    browser = QTextBrowser(dialog)
    browser.setOpenExternalLinks(False)
    browser.setSource(QUrl.fromLocalFile(str(manual_path)))
    layout.addWidget(browser)
    close_button = QPushButton(tr('guide.close'), dialog)
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(close_button)
    dialog.exec()
