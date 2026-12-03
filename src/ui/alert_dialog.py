"""Consistent, accessible alerts for the pallet designer."""

from src.config.theme import theme_color, theme_css
import qtawesome as qta
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QDialog, QFrame, QGraphicsDropShadowEffect, QHBoxLayout,
                               QLabel, QPushButton, QScrollArea, QToolButton, QVBoxLayout)


from src.config.localization import tr

class AlertDialog(QDialog):
    STYLES = {
        'warning': ('mdi6.alert-outline', theme_color('danger'), 'ATTENTION'),
        'error': ('mdi6.alert-circle-outline', theme_color('danger'), 'ERROR'),
        'info': ('mdi6.information-outline', theme_color('blue'), 'INFORMATION'),
    }

    def __init__(self, parent, title, message, severity='warning'):
        super().__init__(parent)
        icon, accent, label = self.STYLES[severity]
        self.setWindowTitle(tr(title))
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        self.setMinimumWidth(400)
        self.setMaximumWidth(520)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        card = QFrame()
        card.setObjectName('alertCard')
        shadow = QGraphicsDropShadowEffect(card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 7)
        shadow.setColor(QColor(theme_color('shadow')))
        card.setGraphicsEffect(shadow)
        outer.addWidget(card)
        content = QVBoxLayout(card)
        content.setContentsMargins(24, 22, 24, 22)
        content.setSpacing(16)
        header = QHBoxLayout()
        badge = QLabel()
        badge.setObjectName('alertIcon')
        badge.setFixedSize(48, 48)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setPixmap(qta.icon(icon, color=accent).pixmap(QSize(27, 27)))
        header.addWidget(badge)
        heading = QVBoxLayout()
        heading.setSpacing(3)
        eyebrow = QLabel(tr(label))
        eyebrow.setObjectName('alertEyebrow')
        title_label = QLabel(tr(title))
        title_label.setObjectName('alertTitle')
        title_label.setWordWrap(True)
        heading.addWidget(eyebrow)
        heading.addWidget(title_label)
        header.addLayout(heading, 1)
        close = QToolButton()
        close.setObjectName('alertClose')
        close.setIcon(qta.icon('mdi6.close', color=theme_color('text')))
        close.setAccessibleName(tr('Close alert'))
        close.setToolTip(tr('Close'))
        close.clicked.connect(self.reject)
        header.addWidget(close, 0, Qt.AlignmentFlag.AlignTop)
        content.addLayout(header)

        message_label = QLabel(tr(message))
        message_label.setObjectName('alertMessage')
        message_label.setTextFormat(Qt.TextFormat.PlainText)
        message_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse | Qt.TextInteractionFlag.TextSelectableByKeyboard)
        message_label.setWordWrap(True)
        scroll = QScrollArea()
        scroll.setObjectName('alertScroll')
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(message_label)
        scroll.setMinimumHeight(56)
        scroll.setMaximumHeight(220)
        content.addWidget(scroll)
        actions = QHBoxLayout()
        actions.addStretch()
        ok = QPushButton(tr('Got it'))
        ok.setObjectName('alertConfirm')
        ok.setMinimumWidth(110)
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        actions.addWidget(ok)
        content.addLayout(actions)
        self.setStyleSheet(theme_css('''
            #alertCard { background: @panel; border: 1px solid @border; border-radius: 18px; }
            
            #alertIcon { background: @secondary; border: 1px solid @border; border-radius: 14px; }
            #alertEyebrow { color: ACCENT; font-size: 10px; font-weight: 700; letter-spacing: 1px; }
            #alertTitle { color: @text; font-size: 19px; font-weight: 700; }
            #alertMessage { color: @muted; font-size: 14px; line-height: 1.4; background: transparent; }
            #alertScroll, #alertScroll > QWidget > QWidget { background: transparent; border: 0; }
            #alertClose { background: transparent; border: 0; border-radius: 8px; padding: 5px; }
            #alertClose:hover { background: @secondary; }
            #alertConfirm { color: white; background: @activeTop; border: 1px solid @cyan;
                            border-radius: 10px; padding: 10px 20px; font-weight: 700; }
            #alertConfirm:hover { background: @activeBottom; }
            #alertConfirm:focus { border: 2px solid @text; }
        '''.replace('ACCENT', accent)))
        self._fade = QPropertyAnimation(self, b'windowOpacity', self)
        self._fade.setDuration(180)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)

    def showEvent(self, event):
        super().showEvent(event)
        self._fade.start()

    @classmethod
    def warning(cls, parent, title, message):
        return cls(parent, title, message, 'warning').exec()

    @classmethod
    def critical(cls, parent, title, message):
        return cls(parent, title, message, 'error').exec()

    @classmethod
    def information(cls, parent, title, message):
        return cls(parent, title, message, 'info').exec()
