"""Neon-painted widgets scoped to the Custom Panel sidebar."""

from src.config.paths import ASSETS_DIR

from src.config.theme import METRICS, theme_color, theme_css, paint_icon, raised_surface
from pathlib import Path
from PySide6.QtCore import QEvent, QEasingCurve, QRect, QRectF, QSize, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import (QDoubleSpinBox, QFrame, QHBoxLayout, QLabel, QListView,
    QPushButton, QSpinBox, QTabBar, QToolButton, QWidget, QSizePolicy)
from src.config.localization import QComboBox, tr
from src.ui.viewer_toolbar import HoverAnimation, outline, tint, button_surface

ICONS = ASSETS_DIR/'icons'/'panel'
<<<<<<< HEAD
=======
ORIENTATION_OPTIONS = (('Horizontal (0°)', 0), ('Vertical (90°)', 90), ('Custom', 'custom'))
>>>>>>> 033156a (Update nail placement settings and improve UI design)


def blend(first,second,amount):
    a,b=QColor(first),QColor(second)
    return QColor.fromRgbF(a.redF()+(b.redF()-a.redF())*amount,
        a.greenF()+(b.greenF()-a.greenF())*amount,a.blueF()+(b.blueF()-a.blueF())*amount)


def field_surface(painter, rect, strength=0, active=False, green=False):
    raised_surface(painter,rect,active=1 if green else 0,hover=strength)


class PanelBackground(QFrame):
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(3,3,-3,-3);shape=outline(rect,18)
        painter.setClipPath(shape)
        gradient=QLinearGradient(rect.topLeft(),rect.bottomRight())
        for position,value in ((0,theme_color('secondary')),(.35,theme_color('panel')),(1,theme_color('background'))):
            gradient.setColorAt(position,QColor(value))
        painter.fillPath(shape,gradient)
        light=QRadialGradient(self.width()*.5,self.height()*.65,self.width())
        light.setColorAt(0,tint(theme_color('activeTop'),35));light.setColorAt(1,tint(theme_color('activeTop'),0))
        painter.fillPath(shape,light)
        painter.setClipping(False);painter.setBrush(Qt.BrushStyle.NoBrush)
        for width,alpha in ((6,2),(3,6),(1.1,110)):
            painter.setPen(QPen(tint(theme_color('cyan'),alpha),width));painter.drawPath(shape)
        painter.setPen(QPen(tint(theme_color('bevel'),65),.6));painter.drawPath(outline(rect.adjusted(1.5,1.5,-1.5,-1.5),16.5))


class FieldBadge(QWidget):
    def __init__(self,icon,parent=None):
        super().__init__(parent);self.icon=QIcon(str(ICONS/f'{icon}.svg'));self.setFixedSize(34,34)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        button_surface(painter,QRectF(self.rect()).adjusted(2,2,-2,-2))
        paint_icon(painter,self.icon,QRect(7,7,20,20),active=(self.isChecked() if hasattr(self, 'isChecked') else False))


class FieldRow(QWidget):
    def __init__(self,caption,icon,field,parent=None):
        super().__init__(parent)
        layout=QHBoxLayout(self);layout.setContentsMargins(0,3,0,3);layout.setSpacing(10)
        layout.addWidget(FieldBadge(icon))
        self.label=QLabel(tr(caption));self.label.setWordWrap(True);self.label.setMinimumWidth(80)
        self.label.setBuddy(field)
        layout.addWidget(self.label,1)
        field.setMinimumWidth(142)
        layout.addWidget(field,2)
    def paintEvent(self,event):
        painter=QPainter(self)
        gradient=QLinearGradient(0,0,self.width(),0)
        gradient.setColorAt(0,tint(theme_color('secondary'),30));gradient.setColorAt(.5,tint(theme_color('secondary'),180));gradient.setColorAt(1,tint(theme_color('secondary'),30))
        painter.setPen(QPen(gradient,.8));painter.drawLine(0,self.height()-1,self.width(),self.height()-1)


class GlowField(HoverAnimation):
    def init_field(self):
        self.init_hover();self.setMinimumHeight(36)
        self.setFont(QFont('Segoe UI',10))
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        field_surface(painter,QRectF(self.rect()).adjusted(2.5,2.5,-2.5,-2.5),self.hover_progress,self.hasFocus())
        painter.end()
        super().paintEvent(event)


def spin_style(kind):
    icons=(ICONS.parent).as_posix()
    return f'''
        {kind} {{ color: @text; background: transparent; border: none; border-radius: 12px;
            padding: 0 28px 0 9px; min-height: 36px; font-size: 14px; }}
        {kind} QLineEdit {{ background: transparent; color: @text; border: none; }}
        {kind}::up-button, {kind}::down-button {{ subcontrol-origin: border; width: 27px; border: none; background: transparent; }}
        {kind}::up-button {{ subcontrol-position: top right; }}
        {kind}::down-button {{ subcontrol-position: bottom right; }}
        {kind}::up-arrow {{ image: url({icons}/chevron-up.svg); width: 14px; height: 14px; }}
        {kind}::down-arrow {{ image: url({icons}/chevron-down.svg); width: 14px; height: 14px; }}
    '''


class PanelSpin(GlowField,QSpinBox):
    def __init__(self,parent=None):
        super().__init__(parent);self.init_field();self.setStyleSheet(theme_css(spin_style('QSpinBox')))


class PanelDoubleSpin(GlowField,QDoubleSpinBox):
    def __init__(self,parent=None):
        super().__init__(parent);self.init_field();self.setStyleSheet(theme_css(spin_style('QDoubleSpinBox')))


class PanelCombo(GlowField,QComboBox):
    def __init__(self,parent=None):
        super().__init__(parent);self.init_field()
        self.setView(QListView(self))
        chevron=(ICONS.parent/'chevron-down.svg').as_posix()
        self.setStyleSheet(theme_css('''QComboBox { color: @text; background: transparent; border: none;
            padding: 0 28px 0 12px; min-height: 36px; font-size: 14px; }
            QComboBox::drop-down { border: none; width: 28px; }
            QComboBox::down-arrow { image: url(CHEVRON); width: 16px; height: 16px; }
            QComboBox QAbstractItemView { background: @panel; color: @text; border: 1px solid @border;
                selection-background-color: @activeTop; padding: 5px; outline: none; }
            QComboBox QAbstractItemView::item { min-height: 34px; padding: 0 8px; }
        '''.replace('CHEVRON',chevron)))


class PanelTabs(QTabBar):
    def __init__(self,parent=None):
        super().__init__(parent);self.previous=0;self.progress=1.
        self.animation=QVariantAnimation(self);self.animation.setDuration(METRICS['animationMs'])
        self.animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.animation.setStartValue(0.);self.animation.setEndValue(1.)
        self.animation.valueChanged.connect(self.frame)
        self.currentChanged.connect(self.changed)
        self.setExpanding(True);self.setDrawBase(False);self.setFixedHeight(44)
        self.last_index=0
    def frame(self,value):self.progress=float(value);self.update()
    def changed(self,index):
        self.previous=self.last_index;self.last_index=index
        self.animation.stop();self.animation.start()
<<<<<<< HEAD
    def tabSizeHint(self,index):return QSize(max(100,self.width()//max(1,self.count())),44)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index in range(self.count()):
=======
    def tabSizeHint(self,index):
        visible_tabs = sum(self.isTabVisible(i) for i in range(self.count()))
        return QSize(max(100, self.width() // max(1, visible_tabs)), 44)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for index in range(self.count()):
            if not self.isTabVisible(index):
                continue
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            rect=QRectF(self.tabRect(index)).adjusted(3,4,-3,-4)
            active=self.progress if index==self.currentIndex() else 1-self.progress if index==self.previous else 0
            raised_surface(painter,rect,radius=11,active=active)
            font=QFont(self.font());font.setPixelSize(16);font.setWeight(QFont.Weight.Bold);painter.setFont(font)
            painter.setPen(QColor(theme_color('white' if self.currentIndex()==index else 'text')));painter.drawText(rect,Qt.AlignmentFlag.AlignCenter,self.tabText(index))


class PanelAction(HoverAnimation,QPushButton):
    def __init__(self,text,icon='',generate=False,parent=None):
        super().__init__(tr(text),parent)
        self.generate=generate;self.setIcon(QIcon(str(ICONS/f'{icon}.svg')) if icon else QIcon())
        self.setMinimumHeight(42);self.setMinimumWidth(128 if generate else 106)
        font=QFont('Segoe UI');font.setPixelSize(14);font.setWeight(QFont.Weight.DemiBold);self.setFont(font)
        self.setStyleSheet(theme_css('QPushButton { background: transparent; border: none; }'));self.init_hover()
    def sizeHint(self):return QSize(self.fontMetrics().horizontalAdvance(self.text())+(54 if not self.icon().isNull() else 26),42)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(3,3,-3,-3)
        if self.generate:field_surface(painter,rect,self.hover_progress,True,True)
        else:button_surface(painter,rect,self.hover_progress)
        if self.isDown():painter.fillPath(outline(rect),tint(theme_color('highlight'),75))
        font=self.font();painter.setFont(font);painter.setPen(QColor(theme_color('white' if self.generate else 'text')))
        text_width=self.fontMetrics().horizontalAdvance(self.text())
        with_icon=not self.icon().isNull();total=text_width+(31 if with_icon else 0);x=(self.width()-total)/2
        if with_icon:paint_icon(painter,self.icon(),QRect(int(x),(self.height()-22)//2,22,22),active=self.generate)
        painter.drawText(QRectF(x+(31 if with_icon else 0),0,text_width+2,self.height()),Qt.AlignmentFlag.AlignVCenter,self.text())
        if self.hasFocus():
            painter.setPen(QPen(tint(theme_color('white'),150),.7,Qt.PenStyle.DotLine));painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(outline(rect.adjusted(3,3,-3,-3),9))


class LayerChoice(HoverAnimation,QToolButton):
    def __init__(self,text,icon,parent=None):
        super().__init__(parent);self.setText(tr(text));self.setIcon(QIcon(str(ICONS/f'{icon}.svg')))
        self.setCheckable(True);self.setMinimumHeight(68);self.setMinimumWidth(86)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed);self.init_hover()
        self.setStyleSheet(theme_css('QToolButton { background: transparent; border: none; }'))
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        button_surface(painter,QRectF(self.rect()).adjusted(3,3,-3,-3),self.hover_progress,self.isChecked())
        paint_icon(painter,self.icon(),QRect((self.width()-32)//2,11,32,32),active=(self.isChecked() if hasattr(self, 'isChecked') else False))
        painter.setPen(QColor(theme_color('white' if self.isChecked() else 'text')));painter.drawText(QRectF(4,44,self.width()-8,24),Qt.AlignmentFlag.AlignCenter,self.text())
