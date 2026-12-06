"""Neon main navigation with stable page identifiers and connection state."""

from src.config.theme import theme_color, theme_css
from PySide6.QtCore import Property, QRectF, Qt, Signal, Slot
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QHBoxLayout,
    QLabel, QScrollArea, QVBoxLayout, QWidget)

from src.config.localization import tr
from src.ui.sidebar_style import BrandLogo, ConnectionIndicator, NavigationButton, VersionBadge
from src.ui.viewer_toolbar import outline, tint


class SideMenu(QWidget):
    page_selected = Signal(str)
    currentPageChanged = Signal(str)
    connectionStateChanged = Signal(str)
    ITEMS = (('Home','home'),('Pallet Builder','builder'),('Pallet Library','library'),
             ('Layouts','layouts'),('Production','production'),('OPC UA','opc'))

<<<<<<< HEAD
    def __init__(self,parent=None):
=======
    def __init__(self, parent=None):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        super().__init__(parent)
        self.setObjectName('sideMenu')
        self.setFixedWidth(236)
        self._current_page=''
        layout=QVBoxLayout(self)
        layout.setContentsMargins(14,14,14,16)
        layout.setSpacing(8)
        header=QWidget()
        header.setMinimumHeight(64)
        brand=QHBoxLayout(header)
        brand.setContentsMargins(5,0,0,0);brand.setSpacing(9)
        brand.addWidget(BrandLogo())
        captions=QVBoxLayout();captions.setSpacing(3)
        title=QLabel(tr('Pallet Studio'));title.setObjectName('sidebarBrand')
        subtitle=QLabel(tr('Pallet Design & Production'));subtitle.setObjectName('sidebarSubtitle')
        subtitle.setWordWrap(True)
        captions.addWidget(title);captions.addWidget(subtitle)
        brand.addLayout(captions,1)
        layout.addWidget(header)
        self.navigation_scroll=QScrollArea()
        self.navigation_scroll.setWidgetResizable(True)
        self.navigation_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.navigation_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body=QWidget();body.setObjectName('navigationBody')
        navigation=QVBoxLayout(body)
        navigation.setContentsMargins(0,6,0,0);navigation.setSpacing(6)
        self.buttons=QButtonGroup(self);self.buttons.setExclusive(True)
        self.page_buttons={}
        for index,(label,icon) in enumerate(self.ITEMS):
            button=NavigationButton(label,icon)
            button.clicked.connect(lambda checked=False,name=label:self.page_selected.emit(name))
            self.buttons.addButton(button,index)
            self.page_buttons[label]=button
            navigation.addWidget(button)
<<<<<<< HEAD
=======
            if label == 'Pallet Builder':
                self.nail_button = NavigationButton('Add Nails', '../toolbar/nail')
                navigation.addWidget(self.nail_button)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            if label=='OPC UA':
                self.status_indicator=ConnectionIndicator(button)
                button.status_indicator=self.status_indicator
        navigation.addStretch(1)
        self.buttons.buttonToggled.connect(self._selection_changed)
        self.set_current_page('Pallet Builder')
        self.navigation_scroll.setWidget(body)
        layout.addWidget(self.navigation_scroll,1)
        self.version_badge=VersionBadge('')
        self.refresh_version()
        layout.addWidget(self.version_badge,0,Qt.AlignmentFlag.AlignLeft)
        app=QApplication.instance()
        if app and hasattr(app,'applicationVersionChanged'):
            app.applicationVersionChanged.connect(self.refresh_version)
        self.setStyleSheet(theme_css('''
            #sidebarBrand { color: @text; background: transparent; font-size: 19px; font-weight: 700; }
            #sidebarSubtitle { color: @muted; background: transparent; font-size: 10px; }
            QScrollArea, QScrollArea > QWidget > QWidget, #navigationBody { background: transparent; border: none; }
            QScrollBar:vertical { width: 5px; background: transparent; }
            QScrollBar::handle:vertical { background: @border; border-radius: 2px; min-height: 20px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
            QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
            QToolTip { background: @panel; color: @text; border: 1px solid @border; padding: 6px; }
        '''))

    def _selection_changed(self,button,checked):
        if checked and self._current_page!=button.page_name:
            self._current_page=button.page_name
            self.currentPageChanged.emit(self._current_page)

    @Property(str,notify=currentPageChanged)
    def currentPage(self):return self._current_page

    @Slot(str)
    def set_current_page(self,page):
        if page not in self.page_buttons:raise ValueError(f'Unknown navigation page: {page}')
        self.page_buttons[page].setChecked(True)

    @Property(str,notify=connectionStateChanged)
    def connectionState(self):return self.status_indicator.state

    @Slot(str)
    def set_connection_state(self,state):
        before=self.connectionState
        self.status_indicator.set_state(state)
        if before!=state:self.connectionStateChanged.emit(state)

    @Slot(str)
    def set_opc_state(self,state):self.set_connection_state(state)

    @Slot()
    def refresh_version(self):
        version=QApplication.applicationVersion() or '2.0.0'
        self.version_badge.setText(version if version.startswith('v') else 'v'+version)

    def paintEvent(self,event):
        painter=QPainter(self);painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect=QRectF(self.rect()).adjusted(3,3,-3,-3);shape=outline(rect,16)
        painter.setClipPath(shape)
        background=QLinearGradient(0,0,self.width(),self.height())
        background.setColorAt(0,QColor(theme_color('highlight')));background.setColorAt(.6,QColor(theme_color('panel')));background.setColorAt(1,QColor(theme_color('background')))
        painter.fillPath(shape,background)
        w,h=self.width(),self.height()
        ambient=QRadialGradient(w*.85,h*.65,w*1.2)
        ambient.setColorAt(0,tint(theme_color('cyan'),24));ambient.setColorAt(1,tint(theme_color('cyan'),0))
        painter.fillPath(shape,ambient)
        # Header curve and its fading illuminated baseline.
        header=QPainterPath();header.moveTo(w*.12,90);header.lineTo(w*.65,90)
        header.cubicTo(w*.76,90,w*.84,46,w,17)
        for width,alpha in ((7,5),(3,15),(1,140)):
            painter.setPen(QPen(tint(theme_color('cyan'),alpha),width));painter.drawPath(header)
        # Crossing ribbons occupy the free lower area, remaining behind navigation.
        for crossing in (False,True):
            def ribbon(offset):
                curve=QPainterPath()
                if not crossing:
                    curve.moveTo(-12,h*.79+offset)
                    curve.cubicTo(w*.35,h*.76+offset,w*.65,h*.65+offset,w+12,h*.61+offset)
                else:
                    curve.moveTo(-12,h*.91+offset)
                    curve.cubicTo(w*.35,h*.86+offset,w*.65,h*.55+offset,w+12,h*.56+offset)
                return curve
            edge=ribbon(0)
            fill=QPainterPath(edge)
            bottom=ribbon(h*.065)
            fill.connectPath(bottom.toReversed());fill.closeSubpath()
            gradient=QLinearGradient(0,h*.86,w,h*.59)
            gradient.setColorAt(0,tint(theme_color('border'),40));gradient.setColorAt(.55,tint(theme_color('cyan'),135));gradient.setColorAt(1,tint(theme_color('wave'),80))
            painter.fillPath(fill,gradient)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for index in range(7):
                painter.setPen(QPen(tint(theme_color('cyan'),35 if index%3 else 58),.6))
                painter.drawPath(ribbon(h*.065*index/6))
            for width,alpha in ((8,2),(4,6),(2,12),(1,95)):
                painter.setPen(QPen(tint(theme_color('cyan'),alpha),width));painter.drawPath(edge)
        painter.setClipping(False);painter.setBrush(Qt.BrushStyle.NoBrush)
        edge=QLinearGradient(0,0,w,h)
        edge.setColorAt(0,QColor(theme_color('border')));edge.setColorAt(.3,QColor(theme_color('cyan')));edge.setColorAt(1,QColor(theme_color('border')))
        for width,alpha in ((8,5),(4,12)):
            painter.setPen(QPen(tint(theme_color('cyan'),alpha),width));painter.drawPath(shape)
        painter.setPen(QPen(edge,1.5));painter.drawPath(shape)
        painter.setPen(QPen(tint(theme_color('white'),45),.6));painter.drawPath(outline(rect.adjusted(1.5,1.5,-1.5,-1.5),14.5))
