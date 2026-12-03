"""JSON captions with live widget updates and stable combobox model values."""

from src.config.paths import CONFIG_DIR
import json
import re
from pathlib import Path
from string import Formatter

from PySide6.QtCore import QObject, QEvent, QSettings, Signal
from PySide6.QtWidgets import (QApplication, QWidget, QLabel, QAbstractButton, QLineEdit,
    QTabBar, QComboBox as QtComboBox, QStyledItemDelegate, QStyleOptionComboBox,
    QStylePainter, QStyle)

CATALOG = json.loads((CONFIG_DIR / 'lang.json').read_text(encoding='utf-8'))
_language = 'en'
_manager = None


def _match_template(text, source, target):
    if '{' not in source:
        return None
    fields = list(Formatter().parse(source))
    if not any(field is not None for _, field, _, _ in fields):
        return None
    pattern = ''
    names = []
    for literal, field, _, _ in fields:
        pattern += re.escape(literal)
        if field is not None:
            pattern += '(.*?)'
            names.append(field)
    match = re.fullmatch(pattern, text, re.DOTALL)
    return target.format(**dict(zip(names, match.groups()))) if match else None


def tr(text, **values):
    if not isinstance(text, str):
        return text
    if not text or _language == 'en':
        return text.format(**values) if values else text
    result = CATALOG[_language].get(text)
    if result is None:
        for source, target in CATALOG[_language].items():
            result = _match_template(text, source, target)
            if result is not None:
                break
    if result is None:
        # Component names are model data; translate only their displayed caption.
        for prefix in ('Selected: ',):
            if text.startswith(prefix):
                result = tr(prefix) + tr(text[len(prefix):])
                break
    if result is None and text.endswith(' (mm)'):
        result = tr(text[:-5]) + ' (mm)'
    result = text if result is None else result
    return result.format(**values) if values else result


def source_text(text):
    if not text or text in CATALOG['en']:
        return text
    for code in ('it', 'fr'):
        prefix = CATALOG[code]['Selected: ']
        if text.startswith(prefix):
            return 'Selected: ' + source_text(text[len(prefix):])
    for code in ('it', 'fr'):
        for source, target in CATALOG[code].items():
            if text == target:
                return source
            result = _match_template(text, target, source)
            if result is not None:
                return result
    return text


class LanguageManager(QObject):
    languageChanged = Signal(str)

    def __init__(self, app):
        super().__init__(app)
        global _language
        self.settings = QSettings('PalletBuilderPro', 'PalletBuilderPro')
        saved = self.settings.value('language', 'en')
        _language = saved if saved in CATALOG else 'en'
        app.installEventFilter(self)
        self.updating = False

    @property
    def language(self):
        return _language

    def set_language(self, code):
        global _language
        if code not in CATALOG:
            raise ValueError('Unsupported language')
        # Capture English sources before switching language.
        self.refresh()
        _language = code
        self.settings.setValue('language', code)
        self.refresh()
        self.languageChanged.emit(code)

    def translate_widget(self, widget):
        pairs = [('windowTitle', widget.windowTitle, widget.setWindowTitle),
                 ('toolTip', widget.toolTip, widget.setToolTip),
                 ('accessibleName', widget.accessibleName, widget.setAccessibleName)]
        if isinstance(widget, (QLabel, QAbstractButton)):
            pairs.append(('text', widget.text, widget.setText))
        if isinstance(widget, QLineEdit):
            pairs.append(('placeholder', widget.placeholderText, widget.setPlaceholderText))
        for key, getter, setter in pairs:
            current = getter()
            previous = widget.property('_caption_' + key)
            if previous and current == previous[1]:
                source = previous[0]
            else:
                source = source_text(current)
            translated = tr(source)
            widget.setProperty('_caption_' + key, [source, translated])
            if current != translated:
                setter(translated)
        if isinstance(widget, QTabBar):
            for index in range(widget.count()):
                key = '_caption_tab_' + str(index)
                current = widget.tabText(index)
                previous = widget.property(key)
                source = previous[0] if previous and current == previous[1] else source_text(current)
                translated = tr(source)
                widget.setProperty(key, [source, translated])
                if current != translated:
                    widget.setTabText(index, translated)

    def refresh(self):
        if self.updating:
            return
        self.updating = True
        try:
            for widget in QApplication.allWidgets():
                self.translate_widget(widget)
                widget.update()
        finally:
            self.updating = False

    def eventFilter(self, obj, event):
        if not self.updating and isinstance(obj, QWidget) and event.type() in (
                QEvent.Type.Show, QEvent.Type.Polish, QEvent.Type.ToolTip):
            self.updating = True
            try:
                self.translate_widget(obj)
            finally:
                self.updating = False
        return False


def install_language(app):
    global _manager
    if _manager is None:
        _manager = LanguageManager(app)
    return _manager


class CaptionDelegate(QStyledItemDelegate):
    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        option.text = tr(option.text)


class QComboBox(QtComboBox):
    """Translate presentation while currentText/currentData remain model values."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.view().setItemDelegate(CaptionDelegate(self.view()))

    def setView(self, view):
        super().setView(view)
        view.setItemDelegate(CaptionDelegate(view))

    def paintEvent(self, event):
        painter = QStylePainter(self)
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        option.currentText = tr(option.currentText)
        painter.drawComplexControl(QStyle.ComplexControl.CC_ComboBox, option)
        painter.drawControl(QStyle.ControlElement.CE_ComboBoxLabel, option)
