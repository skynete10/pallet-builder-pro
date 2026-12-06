"""Painted, animated controls for the main toolbar above the live 3D viewport."""

from src.config.paths import ASSETS_DIR

from src.config.theme import METRICS, theme_color, theme_css, paint_icon, raised_surface
from pathlib import Path

from PySide6.QtCore import QEvent, QEasingCurve, QRect, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QHBoxLayout, QListView,
                               QToolButton, QWidget)
from src.config.localization import QComboBox, tr

ICONS = ASSETS_DIR / 'icons' / 'toolbar'


def tint(value, alpha):
    result = QColor(value)
    result.setAlpha(alpha)
    return result


def outline(rect, radius=12):
    path = QPainterPath()
    path.addRoundedRect(rect, radius, radius)
    return path


def button_surface(painter, rect, progress=0, active=False, red=False, pressed=False):
    raised_surface(painter,rect,active=active,hover=progress,pressed=pressed,danger=red)


def ui_font():
    font = QFont('Segoe UI')
    font.setPixelSize(14)
    font.setWeight(QFont.Weight.Medium)
    return font


class HoverAnimation:
    def init_hover(self):
        self.hover_progress = 0.
        self.hover_animation = QVariantAnimation(self)
        self.hover_animation.setDuration(METRICS['animationMs'])
        self.hover_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.hover_animation.valueChanged.connect(self._hover_frame)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _hover_frame(self, value):
        self.hover_progress = float(value)
        self.update()

    def event(self, event):
        if hasattr(self, 'hover_animation') and event.type() in (
                QEvent.Type.Enter,QEvent.Type.Leave,QEvent.Type.FocusIn,QEvent.Type.FocusOut):
            active = event.type() in (QEvent.Type.Enter,QEvent.Type.FocusIn) or self.hasFocus()
            self.hover_animation.stop()
            self.hover_animation.setStartValue(self.hover_progress)
            self.hover_animation.setEndValue(1. if active else 0.)
            self.hover_animation.start()
        return super().event(event)


class ToolbarButton(HoverAnimation, QToolButton):
    def __init__(self, icon_name, tooltip, text='', red=False, parent=None):
        super().__init__(parent)
        self.red = red
<<<<<<< HEAD
        self.setIcon(QIcon(str(ICONS / f'{icon_name}.svg')))
=======
        self.use_color_icon = icon_name == 'nail'
        icon = ASSETS_DIR / 'icons' / 'nail.png' if self.use_color_icon else ICONS / f'{icon_name}.svg'
        self.setIcon(QIcon(str(icon)))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.setIconSize(QSize(24,24))
        self.setText(tr(text))
        self.setToolTip(tr(tooltip))
        self.setAccessibleName(tr(text or tooltip))
        self.setFont(ui_font())
        self.setFixedSize(136 if text else 45,44)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setStyleSheet(theme_css('QToolButton { background: transparent; border: none; }'))
        self.init_hover()
        self.active_progress = 0.
        self.state_animation = QVariantAnimation(self)
        self.state_animation.setDuration(METRICS['animationMs'])
        self.state_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.state_animation.valueChanged.connect(self._active_frame)
        self.toggled.connect(self._active_toggle)

    def _active_frame(self, value):
        self.active_progress = float(value)
        self.update()

    def _active_toggle(self, checked):
        self.state_animation.stop()
        self.state_animation.setStartValue(self.active_progress)
        self.state_animation.setEndValue(1. if checked else 0.)
        self.state_animation.start()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        button_surface(painter,QRectF(self.rect()).adjusted(3,3,-3,-3),self.hover_progress,
                       self.active_progress,self.red,self.isDown())
        if self.text():
            painter.setFont(self.font())
            width = self.fontMetrics().horizontalAdvance(self.text())
            x = max(12,(self.width()-width-34)/2)
<<<<<<< HEAD
            paint_icon(painter,self.icon(),QRect(int(x),10,24,24),active=(self.red or self.isChecked()))
=======
            icon_rect = QRect(int(x),10,24,24)
            if self.use_color_icon:
                self.icon().paint(painter, icon_rect)
            else:
                paint_icon(painter,self.icon(),icon_rect,active=(self.red or self.isChecked()))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            painter.setPen(QColor(theme_color('white' if self.isChecked() else 'text')))
            text = self.fontMetrics().elidedText(self.text(),Qt.TextElideMode.ElideRight,self.width()-int(x)-45)
            painter.drawText(QRectF(x+34,0,self.width()-x-40,44),Qt.AlignmentFlag.AlignVCenter,text)
        else:
            paint_icon(painter,self.icon(),QRect((self.width()-24)//2,10,24,24),active=(self.red or self.isChecked()))
        if self.hasFocus():
            painter.setPen(QPen(tint(theme_color('white'),180),.8,Qt.PenStyle.DotLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(outline(QRectF(self.rect()).adjusted(6,6,-6,-6),9))


class NailsToggle(QCheckBox):
    """Retains checkbox signals and keyboard semantics with a painted switch."""
    def __init__(self,parent=None):
        super().__init__(tr('Show Nails'),parent)
        self.setObjectName('showNailsToggle')
        self.setFont(ui_font())
        self.setFixedHeight(44)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.position = 0.
        self.animation = QVariantAnimation(self)
        self.animation.setDuration(METRICS['animationMs'])
        self.animation.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self.animation.valueChanged.connect(self._frame)
        self.toggled.connect(self._toggle)
        self.setStyleSheet(theme_css('QCheckBox { background: transparent; }'))

    def _frame(self,value):
        self.position=float(value)
        self.update()

    def _toggle(self,checked):
        self.animation.stop()
        self.animation.setStartValue(self.position)
        self.animation.setEndValue(1. if checked else 0.)
        self.animation.start()

    def sizeHint(self):
        return QSize(60+self.fontMetrics().horizontalAdvance(self.text()),44)

    def minimumSizeHint(self): return self.sizeHint()

    def hitButton(self,point): return self.rect().contains(point)

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(4,11,44,22)
        progress=self.position
        base=QColor(theme_color('panel'))
        target=QColor(theme_color('activeBottom'))
        track=QColor.fromRgbF(base.redF()+(target.redF()-base.redF())*progress,
            base.greenF()+(target.greenF()-base.greenF())*progress,
            base.blueF()+(target.blueF()-base.blueF())*progress)
        path=outline(rect,11)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        for width,alpha in ((9,5),(5,13),(1,190)):
            painter.setPen(QPen(tint(theme_color('cyan'),int(alpha*progress)),width))
            painter.drawPath(path)
        painter.fillPath(path,track)
        painter.setPen(QPen(QColor(theme_color('white')) if self.hasFocus() else tint(theme_color('white'),int(125*progress)+30),1))
        painter.drawPath(path)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme_color('white')))
        painter.drawEllipse(QRectF(7+22*progress,14,16,16))
        painter.setFont(self.font());painter.setPen(QColor(theme_color('text')))
        painter.drawText(QRectF(60,0,self.width()-60,44),Qt.AlignmentFlag.AlignVCenter,self.text())


class ToolbarCombo(HoverAnimation,QComboBox):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setFixedSize(174,44)
        self.setStyleSheet(theme_css('''QComboBox { background: transparent; border: none; padding: 0;
            min-width: 174px; max-width: 174px; min-height: 44px; max-height: 44px; }'''))
        self.setFont(ui_font())
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.chevron=QIcon(str(ICONS/'chevron.svg'))
        view=QListView(self)
        self.setView(view)
        view.setSpacing(3)
        view.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        view.setStyleSheet(theme_css('''QListView { background: @highlight; color: @text; border: 1px solid @cyan;
            border-radius: 10px; padding: 6px; outline: none; font-size: 14px; }
            QListView::item { min-height: 34px; padding: 0 10px; border-radius: 7px; }
            QListView::item:selected { background: @secondary; color: @text; }
            QListView::item:hover { background: @secondary; }'''))
        self.init_hover()

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        button_surface(painter,QRectF(self.rect()).adjusted(3,3,-3,-3),self.hover_progress,self.hasFocus())
        painter.setFont(self.font());painter.setPen(QColor(theme_color('text')))
        painter.drawText(QRectF(19,0,self.width()-55,44),Qt.AlignmentFlag.AlignVCenter,tr(self.currentText()))
        paint_icon(painter,self.chevron,QRect(self.width()-34,13,18,18),active=False)


class ToolbarSeparator(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setFixedSize(1,30)

    def paintEvent(self,event):
        painter=QPainter(self)
        gradient=QLinearGradient(0,0,0,self.height())
        gradient.setColorAt(0,tint(theme_color('secondary'),40))
        gradient.setColorAt(.5,QColor(theme_color('secondary')))
        gradient.setColorAt(1,tint(theme_color('secondary'),40))
        painter.fillRect(self.rect(),gradient)


class ViewerToolbar(QWidget):
<<<<<<< HEAD
    def __init__(self,parent=None):
=======
    def __init__(self, parent=None, *, show_nail_button=True):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        super().__init__(parent)
        self.setObjectName('mainViewerToolbar')
        self.setFixedHeight(70)
        layout=QHBoxLayout(self)
        layout.setContentsMargins(12,0,12,0)
        layout.setSpacing(9)
        self.top_view_button=ToolbarButton('top-view','Show 2D top view')
        self.top_view_button.setObjectName('topViewButton')
        self.top_view_button.setCheckable(True)
        self.clear_button=ToolbarButton('delete','Clear all pallet components (undo available)',red=True)
        self.clear_button.setObjectName('clearPalletButton')
<<<<<<< HEAD
        self.nail_button=ToolbarButton('nail','Click on wooden components to insert nails.','Add Nails')
        self.nail_button.setCheckable(True)
=======
        self.nail_button = None
        if show_nail_button:
            self.nail_button = ToolbarButton('nail', 'Click on wooden components to insert nails.', 'Add Nails')
            self.nail_button.setCheckable(True)
        self.drag_board_button = ToolbarButton('../viewer/wood', 'Place a board using the Custom Layer dimensions', 'Drag & Drop Board')
        self.drag_board_button.setObjectName('dragBoardButton')
        self.drag_board_button.setCheckable(True)
        self.drag_board_button.setFixedWidth(max(160, self.drag_board_button.fontMetrics().horizontalAdvance(
            self.drag_board_button.text()) + 56))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.show_nails=NailsToggle()
        self.show_nails.setChecked(True)
        self.rendering=ToolbarCombo()
        self.rendering.setObjectName('renderingMode')
        self.rendering.addItems(['Realistic','CAD','Exploded'])
        self.rendering.setToolTip(tr('Rendering style'))
        self.rendering.setAccessibleName(tr('Rendering style'))
        self.table_button=ToolbarButton('visibility-off','Show glass platform')
        self.table_button.setCheckable(True)
        self.environment_button=ToolbarButton('settings','Environment settings')
        self.open_xml_button=ToolbarButton('open','Open pallet project (XML)')
        self.save_xml_button=ToolbarButton('save','Save pallet as XML')
<<<<<<< HEAD
        for widget in (self.top_view_button,self.clear_button,self.nail_button,ToolbarSeparator(),self.show_nails):
            layout.addWidget(widget,0,Qt.AlignmentFlag.AlignVCenter)
=======
        for widget in (self.top_view_button, self.clear_button, self.drag_board_button, self.nail_button,
                       ToolbarSeparator(), self.show_nails):
            if widget is not None:
                layout.addWidget(widget, 0, Qt.AlignmentFlag.AlignVCenter)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        layout.addStretch(1)
        for widget in (self.rendering,ToolbarSeparator(),self.table_button,self.environment_button,self.open_xml_button,self.save_xml_button):
            layout.addWidget(widget,0,Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumWidth(layout.minimumSize().width())

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(.7,.7,-.7,-.7)
        path=outline(rect,10)
        painter.setClipPath(path)
        gradient=QLinearGradient(0,0,0,self.height())
        gradient.setColorAt(0,QColor(theme_color('panel')))
        gradient.setColorAt(.5,QColor(theme_color('highlight')))
        gradient.setColorAt(1,QColor(theme_color('panel')))
        painter.fillPath(path,gradient)
        painter.setClipping(False)
        painter.setPen(QPen(tint(theme_color('cyan'),110),.8));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)
        for width,alpha in ((8,5),(4,20),(1,110)):
            painter.setPen(QPen(tint(theme_color('cyan'),alpha),width))
            painter.drawLine(9,self.height()-2,self.width()-9,self.height()-2)
