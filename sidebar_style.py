"""Painted navigation capsules, branding, and a truthful OPC UA status light."""
from theme import METRICS, theme_color, theme_css, paint_icon, raised_surface
from pathlib import Path
from PySide6.QtCore import QEasingCurve, QRect, QRectF, QSize, Qt, QVariantAnimation, Slot
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QLabel, QSizePolicy, QToolButton, QWidget
from localization import tr
from viewer_toolbar import HoverAnimation, outline, tint

ICONS=Path(__file__).resolve().parent/'assets'/'icons'/'sidebar'


def blend(first,second,amount):
    a,b=QColor(first),QColor(second)
    return QColor.fromRgbF(a.redF()+(b.redF()-a.redF())*amount,
        a.greenF()+(b.greenF()-a.greenF())*amount,a.blueF()+(b.blueF()-a.blueF())*amount)


class NavigationButton(HoverAnimation,QToolButton):
    def __init__(self,page,icon,parent=None):
        super().__init__(parent)
        self.page_name=page
        self.setObjectName('menuButton')
        self.setText(tr(page));self.setToolTip(tr(page));self.setAccessibleName(tr(page))
        self.setIcon(QIcon(str(ICONS/f'{icon}.svg')))
        self.setIconSize(QSize(22,22));self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setFixedHeight(52)
        self.setSizePolicy(QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Fixed)
        self.setStyleSheet('QToolButton { background: transparent; border: none; }')
        self.selected_progress=0.
        self.selected_animation=QVariantAnimation(self)
        self.selected_animation.setDuration(METRICS['animationMs'])
        self.selected_animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.selected_animation.valueChanged.connect(self.frame)
        self.toggled.connect(self.animate_selection)
        self.init_hover()

    def frame(self,value):self.selected_progress=float(value);self.update()

    def animate_selection(self,checked):
        self.selected_animation.stop()
        self.selected_animation.setStartValue(self.selected_progress)
        self.selected_animation.setEndValue(1. if checked else 0.)
        self.selected_animation.start()

    def resizeEvent(self,event):
        super().resizeEvent(event)
        if hasattr(self,'status_indicator'):
            self.status_indicator.move(self.width()-35,(self.height()-24)//2)

    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(4,4,-4,-4);path=outline(rect,23)
        active=self.selected_progress;hover=self.hover_progress
        raised_surface(painter,rect,radius=23,active=active,hover=hover,pressed=self.isDown())
        paint_icon(painter,self.icon(),QRect(22,(self.height()-22)//2,22,22),active=(self.isChecked() if hasattr(self, 'isChecked') else False))
        font=QFont('Segoe UI');font.setPixelSize(14);font.setWeight(QFont.Weight.Bold if self.isChecked() else QFont.Weight.Medium)
        painter.setFont(font);painter.setPen(QColor(theme_color('white' if self.isChecked() else 'text')))
        reserve=32 if self.page_name=='OPC UA' else 12
        painter.drawText(QRectF(60,3,self.width()-60-reserve,self.height()-6),
                         Qt.AlignmentFlag.AlignVCenter|Qt.TextFlag.TextWordWrap,self.text())
        if self.hasFocus():
            painter.setPen(QPen(tint(theme_color('white'),130),.7,Qt.PenStyle.DotLine))
            painter.drawPath(outline(rect.adjusted(4,4,-4,-4),19))


class BrandLogo(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent);self.setFixedSize(40,48);self.icon=QIcon(str(ICONS/'logo.svg'))
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        halo=QRadialGradient(self.rect().center(),23)
        halo.setColorAt(0,tint(theme_color('cyan'),50));halo.setColorAt(1,tint(theme_color('cyan'),0))
        painter.fillRect(self.rect(),halo)
        self.icon.paint(painter,QRect(3,7,34,34))


class ConnectionIndicator(QWidget):
    COLORS={'connected':theme_color('success'),'disconnected':theme_color('danger'),'connecting':theme_color('connecting'),'unknown':theme_color('unknown')}
    CAPTIONS={'connected':'OPC UA: Connected','disconnected':'OPC UA: Disconnected',
              'connecting':'OPC UA: Connecting','unknown':'OPC UA: Unknown'}

    def __init__(self,parent=None):
        super().__init__(parent)
        self.setObjectName('statusIndicator');self.setFixedSize(24,24)
        self.state='unknown';self.pulse=0.
        self.animation=QVariantAnimation(self);self.animation.setDuration(1000)
        self.animation.setStartValue(0.);self.animation.setEndValue(1.)
        self.animation.setLoopCount(-1);self.animation.valueChanged.connect(self.frame)
        self.set_state('unknown')

    def frame(self,value):self.pulse=float(value);self.update()

    @Slot(str)
    def set_state(self,state):
        if state not in self.COLORS:raise ValueError(f'Unsupported OPC UA state: {state}')
        self.state=state
        self.setToolTip(tr(self.CAPTIONS[state]));self.setAccessibleName(tr(self.CAPTIONS[state]))
        self.animation.stop();self.pulse=0.
        if state=='connecting' and self.isVisible():self.animation.start()
        self.update()

    def showEvent(self,event):
        super().showEvent(event)
        if self.state=='connecting':self.animation.start()

    def hideEvent(self,event):
        self.animation.stop();super().hideEvent(event)

    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        value=self.COLORS[self.state]
        strength=.6+abs(2*self.pulse-1)*.4 if self.state=='connecting' else 1.
        halo=QRadialGradient(12,12,12)
        halo.setColorAt(0,tint(value,int(90*strength) if self.state!='unknown' else 18))
        halo.setColorAt(1,tint(value,0));painter.fillRect(self.rect(),halo)
        gradient=QLinearGradient(7,6,17,18)
        gradient.setColorAt(0,QColor(value).lighter(120));gradient.setColorAt(1,QColor(value).darker(125))
        painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(gradient)
        painter.setOpacity(strength);painter.drawEllipse(QRectF(6,6,12,12))


class VersionBadge(QLabel):
    def __init__(self,text,parent=None):
        super().__init__(text,parent);self.setObjectName('menuVersion')
        self.setFixedHeight(42);self.setMinimumWidth(125)
        self.icon=QIcon(str(ICONS/'info.svg'))
    def sizeHint(self):return QSize(132,42)
    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        paint_icon(painter,self.icon,QRect(16,11,20,20),active=(self.isChecked() if hasattr(self, 'isChecked') else False))
        font=QFont('Segoe UI');font.setPixelSize(13);painter.setFont(font);painter.setPen(QColor(theme_color('text')))
        painter.drawText(QRectF(46,0,self.width()-52,42),Qt.AlignmentFlag.AlignVCenter,self.text())
