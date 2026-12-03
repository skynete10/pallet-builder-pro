"""Expose the existing caption catalog to the viewer's QML overlays."""
from PySide6.QtCore import QObject, Property, Signal, Slot
from PySide6.QtWidgets import QApplication
from src.config.localization import install_language, tr


class ViewerCaptions(QObject):
    revisionChanged = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._revision = 0
        install_language(QApplication.instance()).languageChanged.connect(self.language_changed)

    def language_changed(self, code):
        self._revision += 1
        self.revisionChanged.emit()

    @Property(int, notify=revisionChanged)
    def revision(self):
        return self._revision

    @Slot(str, result=str)
    def translate(self, text):
        return tr(text)
