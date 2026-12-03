"""Painted neon settings, using real controls and the existing language manager."""

from src.config.paths import ASSETS_DIR

from src.config.theme import METRICS, theme_color, theme_css, paint_icon, raised_surface
from pathlib import Path
import json

from PySide6.QtCore import (QEvent, QEasingCurve, QIODevice, QPointF, QRect, QRectF, QSaveFile, QSize,
                            Qt, QVariantAnimation)
from PySide6.QtGui import (QColor, QFont, QIcon, QLinearGradient, QPainter,
                           QPainterPath, QPen, QRadialGradient)
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QDialog,
    QDialogButtonBox, QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel,
    QListView, QPushButton, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

from src.config.localization import QComboBox, install_language, tr
from src.ui.custom_panel_dialog import CustomPanelDialog, LAYER_DEFAULTS_PATH

ASSETS = ASSETS_DIR
ICONS = ASSETS / 'icons' / 'settings'


def color(value, alpha=255):
    result = QColor(value)
    result.setAlpha(alpha)
    return result


def rounded(rect, radius):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def neon(painter, path, accent=theme_color('cyan'), strength=1):
    """Wide low-opacity strokes soften a thin, sharply lit tube."""
    painter.save()
    painter.setBrush(Qt.BrushStyle.NoBrush)
    for width, alpha in ((3, 3), (1.5, 7), (.5, 110)):
        painter.setPen(QPen(color(accent, min(255, int(alpha*strength))), width))
        painter.drawPath(path)
    painter.restore()


def surface(painter, rect, radius, top, bottom, accent=theme_color('cyan'), intensity=1):
    raised_surface(painter,rect,radius=radius,top=top,bottom=bottom)


class AnimatedControl:
    def init_animation(self):
        self.progress = 0.0
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(METRICS['animationMs'])
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.valueChanged.connect(self._animate)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)

    def _animate(self, value):
        self.progress = float(value)
        self.update()

    def animate_to(self, target):
        self.animation.stop()
        self.animation.setStartValue(self.progress)
        self.animation.setEndValue(float(target))
        self.animation.start()

    def event(self, event):
        if hasattr(self, 'animation') and event.type() in (
                QEvent.Type.Enter, QEvent.Type.Leave, QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            active = event.type() in (QEvent.Type.Enter, QEvent.Type.FocusIn)
            self.animate_to(1 if active or self.hasFocus() else 0)
        return super().event(event)


class SettingsPanel(QFrame):
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(5, 5, -5, -5)
        shape = rounded(rect, 24)
        painter.setClipPath(shape)
        gradient = QLinearGradient(rect.topLeft(), rect.bottomRight())
        for position, value in ((0, theme_color('panel')), (.38, theme_color('panel')), (1, theme_color('highlight'))):
            gradient.setColorAt(position, QColor(value))
        painter.fillPath(shape, gradient)
        lighting = QRadialGradient(QPointF(self.width()*.58, self.height()*.95), self.width()*.7)
        lighting.setColorAt(0, color(theme_color('activeTop'), 55))
        lighting.setColorAt(1, color(theme_color('activeTop'), 0))
        painter.fillPath(shape, lighting)
        w, h = self.width(), self.height()
        for upper in (True, False):
            curve = QPainterPath()
            curve.moveTo(5, h*.22 if upper else h*.89)
            if upper:
                curve.cubicTo(w*.12, h*.12, w*.19, 5, w*.39, 5)
            else:
                curve.cubicTo(w*.22, h*.69, w*.33, h*1.03, w*.62, h-5)
            wave = QPainterPath(curve)
            wave.lineTo(5, 5 if upper else h-5)
            wave.closeSubpath()
            fill = QLinearGradient(0, 0 if upper else h, w*.4, h*.25 if upper else h*.8)
            fill.setColorAt(0, QColor(theme_color('border')))
            fill.setColorAt(1, color(theme_color('secondary'), 80))
            painter.fillPath(wave, fill)
            neon(painter, curve, strength=.55)
        painter.setClipping(False)
        neon(painter, shape, strength=.9)
        painter.setPen(QPen(color(theme_color('white'), 80), .4))
        painter.drawPath(rounded(rect.adjusted(1.8, 1.8, -1.8, -1.8), 22))


class IconBadge(QWidget):
    def __init__(self, filename, size, parent=None):
        super().__init__(parent)
        self.icon = QIcon(str(ICONS / filename))
        self.setFixedSize(size, size)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(5, 5, -5, -5)
        surface(painter, rect, 17, theme_color('border'), theme_color('panel'))
        side = int(self.width()*.56)
        paint_icon(painter, self.icon, QRect((self.width()-side)//2, (self.height()-side)//2, side, side))


class GlowDivider(QWidget):
    def __init__(self, reverse=False):
        super().__init__()
        self.reverse = reverse
        self.setFixedHeight(13)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0 if self.reverse else 1, QColor(theme_color('white')))
        gradient.setColorAt(1 if self.reverse else 0, color(theme_color('cyan'), 0))
        for width, opacity in ((12, .04), (7, .08), (3, .25), (1.5, 1)):
            painter.setOpacity(opacity)
            painter.setPen(QPen(gradient, width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawLine(QPointF(5, 8), QPointF(self.width()-5, 8))


class NeonButton(AnimatedControl, QPushButton):
    def __init__(self, text, kind, parent=None):
        super().__init__(text, parent)
        self.kind = kind
        self.setIcon(QIcon(str(ICONS / ('check.svg' if kind == 'apply' else 'close.svg'))))
        self.setMinimumSize(134, 53)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        font = QFont(self.font())
        font.setPixelSize(15)
        font.setWeight(QFont.Weight.DemiBold)
        self.setFont(font)
        self.init_animation()
        self.pressed.connect(lambda: self.animate_to(.25))
        self.released.connect(lambda: self.animate_to(1 if self.underMouse() or self.hasFocus() else 0))

    def sizeHint(self):
        return QSize(max(134, self.fontMetrics().horizontalAdvance(self.text())+69), 53)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(.8, .8)
        width, height = self.width()/.8, self.height()/.8
        rect = QRectF(0, 0, width, height).adjusted(7, 7, -7, -7)
        apply = self.kind == 'apply'
        top, bottom, accent = (theme_color('activeTop'), theme_color('activeBottom'), theme_color('cyan')) if apply else (theme_color('secondary'), theme_color('panel'), theme_color('cyan'))
        surface(painter, rect, 17, top, bottom, accent, .85+self.progress*.7)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color(theme_color('white'), int(self.progress*17)))
        painter.drawPath(rounded(rect, 17))
        if self.isDown():
            painter.fillPath(rounded(rect, 17), color(theme_color('highlight'), 60))
        from PySide6.QtGui import QFontMetrics
        text_font = QFont(self.font())
        text_font.setPixelSize(19)
        text_width = QFontMetrics(text_font).horizontalAdvance(self.text())
        x = (width - text_width - 43)/2
        self.icon().paint(painter, QRect(int(x), (height-30)//2, 30, 30))
        text_font = QFont(self.font())
        text_font.setPixelSize(19)
        painter.setFont(text_font)
        painter.setPen(QColor(theme_color('white' if apply else 'text')))
        painter.drawText(QRectF(x+43, 0, text_width+2, height), Qt.AlignmentFlag.AlignVCenter, self.text())
        if self.hasFocus():
            painter.setPen(QPen(color(theme_color('white'), 120), .5, Qt.PenStyle.DotLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(rounded(rect.adjusted(4, 4, -4, -4), 13))


class LanguageItemDelegate(QStyledItemDelegate):
    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.hovered = -1
        self.progress = 0.
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(170)
        self.animation.setStartValue(0.)
        self.animation.setEndValue(1.)
        self.animation.valueChanged.connect(self.advance)
        view.setMouseTracking(True)
        view.entered.connect(self.hover)
        view.viewport().installEventFilter(self)

    def advance(self, value):
        self.progress = float(value)
        self.view.viewport().update()

    def hover(self, index):
        if self.hovered != index.row():
            self.hovered = index.row()
            self.animation.stop()
            self.animation.start()

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.Leave:
            self.hovered = -1
            self.view.viewport().update()
        return False

    def sizeHint(self, option, index):
        return QSize(192, 43)

    def paint(self, painter, option, index):
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(option.rect).adjusted(3, 2, -3, -2)
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        hovered = index.row() == self.hovered
        if selected or hovered:
            painter.fillPath(rounded(rect, 10), color(theme_color('border'), 180 if selected else int(125*self.progress)))
            painter.setPen(QPen(color(theme_color('cyan'), 100 if selected else int(60*self.progress)), .4))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(rounded(rect, 10))
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        if isinstance(icon, QIcon):
            icon.paint(painter, QRect(int(rect.left()+14), int(rect.center().y()-12), 36, 24))
        painter.setPen(QColor(theme_color('text')))
        font = QFont(option.font)
        font.setPixelSize(13)
        painter.setFont(font)
        painter.drawText(rect.adjusted(66, 0, -12, 0), Qt.AlignmentFlag.AlignVCenter, tr(index.data()))
        painter.restore()


class LanguageCombo(AnimatedControl, QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(62)
        self.setIconSize(QSize(35, 24))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chevron = QIcon(str(ASSETS / 'icons' / 'chevron-down.svg'))
        view = QListView(self)
        self.setView(view)
        view.setItemDelegate(LanguageItemDelegate(view))
        view.setSpacing(3)
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        view.setStyleSheet(theme_css('QListView { background: @panel; color: @text; border: 1px solid @border; border-radius: 12px; padding: 7px; outline: none; }'))
        self.init_animation()
        self.popup_open = False

    def showPopup(self):
        self.popup_open = True
        self.animate_to(1)
        super().showPopup()

    def hidePopup(self):
        self.popup_open = False
        super().hidePopup()
        self.animate_to(1 if self.hasFocus() or self.underMouse() else 0)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(.8, .8)
        width, height = self.width()/.8, self.height()/.8
        rect = QRectF(0, 0, width, height).adjusted(6, 6, -6, -6)
        surface(painter, rect, 18, theme_color('secondary'), theme_color('panel'), intensity=.8+self.progress*.6)
        painter.fillPath(rounded(rect, 18), color(theme_color('white'), int(self.progress*9)))
        self.itemIcon(self.currentIndex()).paint(painter, QRect(30, (height-30)//2, 44, 30))
        font = QFont(self.font())
        font.setPixelSize(21)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        painter.setPen(QColor(theme_color('text')))
        painter.drawText(QRectF(94, 0, width-154, height), Qt.AlignmentFlag.AlignVCenter, tr(self.currentText()))
        self.chevron.paint(painter, QRect(width-53, (height-24)//2, 24, 24))


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.manager = install_language(QApplication.instance())
        self.setWindowTitle(tr('Settings'))
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.resize(608, 558)
        self.setMinimumWidth(480)
        self._centered = False
        self._drag_offset = None
        outer = QVBoxLayout(self)
        outer.setContentsMargins(13, 13, 13, 13)
        self.panel = SettingsPanel()
        shadow = QGraphicsDropShadowEffect(self.panel)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 5)
        shadow.setColor(QColor(theme_color('shadow')))
        self.panel.setGraphicsEffect(shadow)
        outer.addWidget(self.panel)
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(35, 13, 35, 22)
        layout.setSpacing(10)
        gear = IconBadge('gear.svg', 64)
        layout.addWidget(gear, 0, Qt.AlignmentFlag.AlignHCenter)
        heading = QHBoxLayout()
        heading.setSpacing(19)
        self.title = QLabel(tr('Settings'))
        self.title.setObjectName('settingsTitle')
        self.title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        heading.addWidget(GlowDivider(), 1)
        heading.addWidget(self.title)
        heading.addWidget(GlowDivider(True), 1)
        layout.addLayout(heading)
        layout.addSpacing(11)
        introduction = QHBoxLayout()
        introduction.setSpacing(11)
        globe = IconBadge('globe.svg', 50)
        introduction.addWidget(globe)
        copy = QVBoxLayout()
        copy.setSpacing(5)
        subtitle = QLabel(tr('Application language'))
        subtitle.setObjectName('languageTitle')
        copy.addWidget(subtitle)
        hint = QLabel(tr('Choose the language used throughout the application.'))
        hint.setObjectName('languageHint')
        hint.setWordWrap(True)
        copy.addWidget(hint)
        introduction.addLayout(copy, 1)
        layout.addLayout(introduction)
        self.language = LanguageCombo()
        self.language.setObjectName('languageSelector')
        self.language.setAccessibleName(tr('Application language'))
        for code, caption, flag in (('en', 'English', 'gb'), ('it', 'Italian', 'it'), ('fr', 'French', 'fr')):
            self.language.addItem(QIcon(str(ASSETS / 'flags' / f'{flag}.svg')), caption, code)
        self.language.setCurrentIndex(self.language.findData(self.manager.language))
        layout.addWidget(self.language)
        self.layer_defaults_changed = False
        self.layer_fields = {}
        self.layer_defaults = None
        self.add_layer_defaults_section(layout)
        layout.addStretch(1)
        # Retain standard button roles and signals while painting each control ourselves.
        self.buttons = QDialogButtonBox()
        self.buttons.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        apply = NeonButton(tr('Apply'), 'apply')
        apply.setObjectName('settingsApply')
        close = NeonButton(tr('Close'), 'close')
        close.setObjectName('settingsClose')
        self.buttons.addButton(apply, QDialogButtonBox.ButtonRole.ApplyRole)
        self.buttons.addButton(close, QDialogButtonBox.ButtonRole.RejectRole)
        self.buttons.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        for button in (apply, close):
            button.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        actions = QHBoxLayout()
        actions.addStretch(1)
        actions.addWidget(self.buttons)
        layout.addLayout(actions)
        apply.clicked.connect(self.apply_settings)
        close.clicked.connect(self.reject)
        self.setStyleSheet(theme_css('''
            QLabel { background: transparent; color: @text; }
            #settingsTitle { font-size: 23px; font-weight: 700; }
            #languageTitle, #layerDefaultsTitle { font-size: 17px; font-weight: 600; }
            #languageHint { font-size: 12px; color: @muted; }
            #layerDefaultsError { color: @text; }
        '''))
        self.drag_header = (self.panel, gear, self.title)
        for widget in self.drag_header:
            widget.installEventFilter(self)
    def add_layer_defaults_section(self, layout):
        title = QLabel(tr('Layer Defaults'))
        title.setObjectName('layerDefaultsTitle')
        layout.addWidget(title)
        self.layer_defaults_error = QLabel()
        self.layer_defaults_error.setObjectName('layerDefaultsError')
        self.layer_defaults_error.setWordWrap(True)
        try:
            defaults = json.loads(LAYER_DEFAULTS_PATH.read_text(encoding='utf-8'))
            rows = [('top_board', 'Board'), ('block', 'Block'), ('stringer', 'Stringer')]
            values = {
                key: (int(defaults[key]['count']), float(defaults[key]['length']), float(defaults[key]['width']))
                for key, _ in rows
            }
        except (OSError, ValueError, KeyError, TypeError, OverflowError):
            self.layer_defaults_error.setText(tr('Could not read layer defaults.'))
        else:
            self.layer_defaults = defaults
            grid = QGridLayout()
            grid.setHorizontalSpacing(10)
            grid.setVerticalSpacing(5)
            for column, caption in enumerate(('Count', 'Length', 'Width'), 1):
                grid.addWidget(QLabel(tr(caption)), 0, column)
            for row, (key, label) in enumerate(rows, 1):
                grid.addWidget(QLabel(tr(label)), row, 0)
                fields = (CustomPanelDialog.number_field(1, 30, ''),
                          CustomPanelDialog.dimension_field(),
                          CustomPanelDialog.dimension_field())
                for column, (field, value, caption) in enumerate(zip(
                        fields, values[key], ('Blocks per Board' if key == 'block' else 'Count', 'Length', 'Width')), 1):
                    field.setAccessibleName(f'{tr(label)} · {tr(caption)}')
                    field.setValue(value)
                    grid.addWidget(field, row, column)
                self.layer_fields[key] = fields
            layout.addLayout(grid)
        self.layer_defaults_error.setVisible(bool(self.layer_defaults_error.text()))
        layout.addWidget(self.layer_defaults_error)

    def apply_settings(self):
        if self.layer_defaults is not None:
            updated = dict(self.layer_defaults)
            for key, fields in self.layer_fields.items():
                for field in fields:
                    field.interpretText()
                count, length, width = (field.value() for field in fields)
                updated[key] = dict(updated[key], count=count, length=length, width=width)
            if updated != self.layer_defaults:
                output = QSaveFile(str(LAYER_DEFAULTS_PATH))
                data = (json.dumps(updated, indent=2) + '\n').encode('utf-8')
                if not output.open(QIODevice.OpenModeFlag.WriteOnly) or output.write(data) != len(data) or not output.commit():
                    self.layer_defaults_error.setText(tr('Could not save layer defaults.'))
                    self.layer_defaults_error.show()
                    return
                self.layer_defaults_changed = True
        self.manager.set_language(self.language.currentData())
        self.accept()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._centered:
            parent = self.parentWidget()
            screen = self.screen().availableGeometry()
            center = parent.window().frameGeometry().center() if parent else screen.center()
            x = max(screen.left(), min(center.x()-self.width()//2, screen.right()-self.width()+1))
            y = max(screen.top(), min(center.y()-self.height()//2, screen.bottom()-self.height()+1))
            self.move(x, y)
            self._centered = True

    def eventFilter(self, obj, event):
        if obj in getattr(self, 'drag_header', ()):
            if event.type() == QEvent.Type.MouseButtonPress and event.button() == Qt.MouseButton.LeftButton:
                local = self.mapFromGlobal(event.globalPosition().toPoint())
                if local.y() < self.title.mapTo(self, self.title.rect().bottomLeft()).y()+12:
                    self._drag_offset = event.globalPosition().toPoint()-self.frameGeometry().topLeft()
                    return True
            elif event.type() == QEvent.Type.MouseMove and self._drag_offset is not None:
                self.move(event.globalPosition().toPoint()-self._drag_offset)
                return True
            elif event.type() == QEvent.Type.MouseButtonRelease and self._drag_offset is not None:
                self._drag_offset = None
                return True
        return super().eventFilter(obj, event)
