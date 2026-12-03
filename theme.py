"""Shared navy design tokens for QWidget painting, QSS, SVGs and QML."""
import json
import re
from pathlib import Path
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QLinearGradient, QPainter, QPainterPath, QPalette, QPixmap
from PySide6.QtWidgets import QFrame

ROOT = Path(__file__).resolve().parent
_DATA = json.loads((ROOT / 'theme_tokens.json').read_text())
PALETTE = _DATA['palette']
METRICS = _DATA['metrics']

def theme_color(name):
    return PALETTE[name]

def theme_css(text):
    """Resolve semantic @tokens in component-specific stylesheet rules."""
    return re.sub(r'@([A-Za-z]+)', lambda m: PALETTE[m[1]], text)

STANDARD_STYLE = '''
QWidget { color: TEXT; }
QLabel { background: transparent; }
QPushButton { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 BUTTONTOP,stop:1 BUTTONBOTTOM); color: TEXT;
 border: 1px solid BORDER; border-radius: 10px; padding: 8px 12px; }
QPushButton:hover { border-color: CYAN; background: INPUT; }
QPushButton:pressed { background: SECONDARY; }
QPushButton:focus { border-color: BLUE; }
QPushButton:disabled { background: DISABLED; color: MUTED; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox { background: qlineargradient(x1:0,y1:0,x2:0,y2:1,stop:0 BUTTONTOP,stop:1 BUTTONBOTTOM);
 color: TEXT; border: 1px solid BORDER; border-top-color: BEVEL; border-bottom-color: BORDER; border-radius: 9px; padding: 6px 9px; selection-background-color: BLUE; selection-color: WHITE; }
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus { border-color: CYAN; }
QLineEdit:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled { background: DISABLED; color: MUTED; }
QSpinBox QLineEdit, QDoubleSpinBox QLineEdit { border: none; background: transparent; padding: 0; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox::down-arrow { image: url(ICONS/chevron-down.svg); width: 14px; height: 14px; }
QSpinBox::up-button, QDoubleSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::down-button { border: none; width: 22px; background: transparent; }
QSpinBox::up-arrow, QDoubleSpinBox::up-arrow { image: url(ICONS/chevron-up.svg); width: 12px; height: 12px; }
QSpinBox::down-arrow, QDoubleSpinBox::down-arrow { image: url(ICONS/chevron-down.svg); width: 12px; height: 12px; }
QComboBox QAbstractItemView, QAbstractItemView, QMenu { background: INPUT; color: TEXT; border: 1px solid BORDER;
 selection-background-color: BLUE; selection-color: WHITE; outline: none; }
QMenu::item { padding: 8px 18px; }
QMenu::item:selected { background: BLUE; color: WHITE; }
QHeaderView::section { background: SECONDARY; color: TEXT; padding: 6px; border: 1px solid BORDER; }
QCheckBox { color: TEXT; spacing: 8px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid BORDER; border-radius: 5px; background: INPUT; }
QCheckBox::indicator:checked { background: BLUE; image: url(ICONS/light-check.svg); border-color: CYAN; }
QScrollBar:vertical { background: transparent; width: 7px; }
QScrollBar::handle:vertical { background: BORDER; border-radius: 3px; min-height: 24px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { background: HIGHLIGHT; color: TEXT; border: 1px solid BORDER; padding: 6px; }
QTabWidget::pane { border: none; background: transparent; }
QFrame#componentEditor, QFrame#specifications, QFrame#actionsCard, QFrame#palletSettings, QFrame#templateCard {
 background: qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 HIGHLIGHT,stop:1 PANEL); border: 1px solid BORDER; border-radius: 16px; }
QDialog, QMessageBox { background: PANEL; }
'''
STANDARD_STYLE = STANDARD_STYLE.replace('ICONS', (ROOT/'assets'/'icons').as_posix())
for _key in sorted(PALETTE, key=len, reverse=True):
    STANDARD_STYLE = re.sub(r'\b'+_key.upper()+r'\b',PALETTE[_key],STANDARD_STYLE)


def install_theme(app):
    if app.property('palletNavyTheme'): return
    app.setProperty('palletNavyTheme',True)
    app.setStyle('Fusion')
    font=QFont('Segoe UI');font.setPixelSize(METRICS['fontPx']);app.setFont(font)
    p=QPalette()
    for role,key in [(QPalette.ColorRole.Window,'background'),(QPalette.ColorRole.WindowText,'text'),
        (QPalette.ColorRole.Base,'input'),(QPalette.ColorRole.AlternateBase,'secondary'),
        (QPalette.ColorRole.Text,'text'),(QPalette.ColorRole.Button,'panel'),(QPalette.ColorRole.ButtonText,'text'),
        (QPalette.ColorRole.Highlight,'blue'),(QPalette.ColorRole.HighlightedText,'white'),
        (QPalette.ColorRole.ToolTipBase,'highlight'),(QPalette.ColorRole.ToolTipText,'text')]:
        p.setColor(role,QColor(PALETTE[key]))
    p.setColor(QPalette.ColorGroup.Disabled,QPalette.ColorRole.Text,QColor(PALETTE['muted']))
    app.setPalette(p);app.setStyleSheet(STANDARD_STYLE)


def paint_glass(widget,painter,radius=16,waves=True):
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    rect=QRectF(widget.rect()).adjusted(1,1,-1,-1)
    path=QPainterPath();path.addRoundedRect(rect,radius,radius)
    gradient=QLinearGradient(rect.topLeft(),rect.bottomRight())
    gradient.setColorAt(0,QColor(PALETTE['highlight']));gradient.setColorAt(1,QColor(PALETTE['panel']))
    painter.fillPath(path,gradient)
    painter.save();painter.setClipPath(path)
    if waves:
        w,h=widget.width(),widget.height();wave=QPainterPath();wave.moveTo(0,h*.15)
        wave.cubicTo(w*.34,h*.3,w*.52,-h*.02,w,h*.22);wave.lineTo(w,0);wave.lineTo(0,0)
        g=QLinearGradient(0,0,w,h);g.setColorAt(0,QColor(PALETTE['panel']));g.setColorAt(1,QColor(PALETTE['wave']))
        painter.fillPath(wave,g)
        for offset,opacity in ((0.,70),(.14,38)):
            curve=QPainterPath();curve.moveTo(0,h*(.98-offset))
            curve.cubicTo(w*.3,h*(1.25-offset),w*.36,h*(.1-offset),w*.63,h*(.12-offset))
            curve.cubicTo(w*.8,-h*.12,w*.93,h*.2,w,h*.6)
            band=QPainterPath(curve);band.lineTo(w,h);band.lineTo(0,h);band.closeSubpath()
            color=QColor(PALETTE['wave']);color.setAlpha(opacity);painter.fillPath(band,color)
            from PySide6.QtGui import QPen
            color=QColor(PALETTE['white']);color.setAlpha(90)
            painter.setPen(QPen(color,.8));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(curve)

    painter.restore();painter.setPen(QColor(PALETTE['border']));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(path)


class GlassPanel(QFrame):
    def paintEvent(self,event):
        painter=QPainter(self);paint_glass(self,painter)


def paint_icon(painter,icon,rect,active=False):
    """Recolor monochrome SVG icons at device resolution without changing flag/wood assets."""
    ratio=painter.device().devicePixelRatioF()
    size=rect.size();pix=icon.pixmap(size*ratio);pix.setDevicePixelRatio(ratio)
    p=QPainter(pix);p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    p.fillRect(pix.rect(),QColor(PALETTE['white' if active else 'text']));p.end()
    painter.drawPixmap(rect,pix)

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QToolButton, QWidget

class DialogContainer(QDialog):
    """Frameless glass shell with a keyboard-accessible close button and draggable title."""
    def __init__(self,parent=None,header=True):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog|Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._header_enabled=header;self._header=None;self._drag=None
        self.setStyleSheet(STANDARD_STYLE+' QDialog { background: transparent; }')

    def paintEvent(self,event):
        painter=QPainter(self);paint_glass(self,painter,18)

    def showEvent(self,event):
        if self._header_enabled and self._header is None and self.layout():
            self._header=QWidget(self);row=QHBoxLayout(self._header);row.setContentsMargins(0,0,0,8)
            title=QLabel(self.windowTitle());font=title.font();font.setPixelSize(19);font.setBold(True);title.setFont(font)
            row.addWidget(title,1)
            from localization import tr
            close=QToolButton();close.setText('×');close.setAccessibleName(tr('Close'));close.setToolTip(tr('Close'))
            close.setFixedSize(28,28);close.clicked.connect(self.reject);row.addWidget(close)
            self.layout().insertWidget(0,self._header)
            title.installEventFilter(self);self._header.installEventFilter(self)
        super().showEvent(event)
        if self.parentWidget():
            center=self.parentWidget().window().frameGeometry().center();bounds=self.screen().availableGeometry()
            self.move(max(bounds.left(),min(center.x()-self.width()//2,bounds.right()-self.width()+1)),
                      max(bounds.top(),min(center.y()-self.height()//2,bounds.bottom()-self.height()+1)))

    def eventFilter(self,obj,event):
        if event.type()==QEvent.Type.MouseButtonPress and event.button()==Qt.MouseButton.LeftButton:
            self._drag=event.globalPosition().toPoint()-self.pos();return True
        if event.type()==QEvent.Type.MouseMove and self._drag is not None:
            self.move(event.globalPosition().toPoint()-self._drag);return True
        if event.type()==QEvent.Type.MouseButtonRelease:self._drag=None
        return super().eventFilter(obj,event)


def raised_surface(painter, rect, radius=METRICS['controlRadius'], active=0., hover=0., pressed=False,
                   danger=False, top=None, bottom=None):
    """Shared raised glass finish: ambient shadow, bevel, inner highlight and recess."""
    from PySide6.QtGui import QPen
    painter.save();painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    active=max(0.,min(1.,float(active)))
    def path(box):
        result=QPainterPath();result.addRoundedRect(box,radius,radius);return result
    def tinted(key,alpha):
        color=QColor(PALETTE[key]);color.setAlpha(alpha);return color
    def mix(first,second,amount):
        a,b=QColor(first),QColor(second)
        return QColor.fromRgbF(a.redF()+(b.redF()-a.redF())*amount,
            a.greenF()+(b.greenF()-a.greenF())*amount,a.blueF()+(b.blueF()-a.blueF())*amount)
    shape=path(rect)
    if not pressed:
        for spread,alpha in ((2.5,int(METRICS['shadowOpacity']*.18)),(1.5,int(METRICS['shadowOpacity']*.34)),(.5,int(METRICS['shadowOpacity']*.65))):
            painter.setPen(Qt.PenStyle.NoPen);painter.setBrush(tinted('shadow',alpha))
            painter.drawPath(path(rect.adjusted(-spread,1,-0+spread,2.5+spread)))
    top=top or mix(PALETTE['buttonTop'],PALETTE['activeTop'],active)
    bottom=bottom or mix(PALETTE['buttonBottom'],PALETTE['activeBottom'],active)
    if danger:top,bottom=PALETTE['danger'],PALETTE['dangerBottom']
    gradient=QLinearGradient(rect.topLeft(),rect.bottomLeft())
    gradient.setColorAt(0,QColor(bottom if pressed else top))
    gradient.setColorAt(.48,mix(top,bottom,.43))
    gradient.setColorAt(1,QColor(top if pressed else bottom))
    painter.fillPath(shape,gradient)
    if hover:painter.fillPath(shape,tinted('white',int(hover*24)))
    edge=QLinearGradient(rect.topLeft(),rect.bottomLeft())
    edge.setColorAt(0,QColor(PALETTE['cyan' if active else 'bevel']))
    edge.setColorAt(.45,QColor(PALETTE['cyan' if active else 'border']))
    edge.setColorAt(1,QColor(PALETTE['cyan' if active else 'border']))
    painter.setPen(QPen(edge,1.1));painter.setBrush(Qt.BrushStyle.NoBrush);painter.drawPath(shape)
    inner=QLinearGradient(rect.topLeft(),rect.bottomLeft())
    inner.setColorAt(0,tinted('white',40 if not pressed else 12))
    inner.setColorAt(.45,tinted('white',18));inner.setColorAt(1,tinted('shadow',55 if not pressed else 95))
    painter.setPen(QPen(inner,.8));painter.drawPath(path(rect.adjusted(1.4,1.4,-1.4,-1.4)))
    if active:
        painter.setPen(QPen(tinted('cyan',32),4));painter.drawPath(shape)
    painter.restore()


def add_soft_shadow(widget):
    from PySide6.QtWidgets import QGraphicsDropShadowEffect
    effect=QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(8);effect.setOffset(0,METRICS['shadowOffset'])
    color=QColor(PALETTE['shadow']);color.setAlpha(100);effect.setColor(color)
    widget.setGraphicsEffect(effect)
