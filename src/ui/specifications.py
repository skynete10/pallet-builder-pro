"""Live summary of the pallet's component geometry."""

from src.config.theme import theme_color, theme_css, STANDARD_STYLE
from src.geometry.planar import projected_size

import qtawesome as qta
from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget


from src.config.localization import tr


class SpecificationsCard(QFrame):
    def __init__(self, controller, parent=None):
        super().__init__(parent)
        self.controller = controller
        self.setObjectName('specifications')
        self.setMaximumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(2)
        heading = QHBoxLayout()
        icon = QLabel()
        icon.setPixmap(qta.icon('mdi6.server-outline', color=theme_color('cyan')).pixmap(QSize(24, 24)))
        heading.addWidget(icon)
        title = QLabel(tr('Specifications'))
        title.setObjectName('specTitle')
        heading.addWidget(title)
        heading.addStretch()
        layout.addLayout(heading)
        self.values = {}
        for label in ('Size (L × W × H)', 'Blocks', 'Top Boards', 'Bottom Boards', 'Estimated Weight'):
            row = QWidget()
            row.setObjectName('specRow')
            line = QHBoxLayout(row)
            line.setContentsMargins(2, 3, 2, 3)
            line.addWidget(QLabel(tr(label)))
            value = QLabel()
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            if label == 'Estimated Weight':
                value.setObjectName('specWeight')
                value.setToolTip(tr('Estimated from component volume at 500 kg/m³; actual wood density varies.'))
            line.addWidget(value)
            self.values[label] = value
            layout.addWidget(row)
        self.setStyleSheet(STANDARD_STYLE + theme_css('#specTitle { font-size: 17px; font-weight: 700; } #specWeight { color: @cyan; } #specRow { border-bottom: 1px solid @secondary; }'))
        controller.partsChanged.connect(self.update_values)
        self.update_values()

    def update_values(self):
        parts = self.controller.parts
        if parts:
<<<<<<< HEAD
            plan = [(p, *projected_size(p['length'], p['width'], p['angle'])) for p in parts]
            length = max(p['x'] + l/2 for p, l, _ in plan) - min(p['x'] - l/2 for p, l, _ in plan)
            width = max(p['z'] + w/2 for p, _, w in plan) - min(p['z'] - w/2 for p, _, w in plan)
            height = max(p['y'] + p['thickness']/2 for p in parts) - min(p['y'] - p['thickness']/2 for p in parts)
=======
            bounds = []
            for part in parts:
                l, w = projected_size(part['length'], part['width'], part['angle'])
                h = part['thickness']
                local = part.get('cutBounds', ((-l/2, l/2), (-h/2, h/2), (-w/2, w/2)))
                bounds.append([(part[key] + lo, part[key] + hi) for key, (lo, hi) in zip(('x', 'y', 'z'), local)])
            length, height, width = (max(b[axis][1] for b in bounds) - min(b[axis][0] for b in bounds) for axis in range(3))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            size = ' × '.join(f'{n:,.0f}' if n.is_integer() else f'{n:,.1f}' for n in (length, width, height)) + ' mm'
        else:
            size = '0 × 0 × 0 mm'
        self.values['Size (L × W × H)'].setText(tr(size))
        self.values['Blocks'].setText(tr(str(sum(p['kind'] == 'block' for p in parts))))
        self.values['Top Boards'].setText(tr(str(sum(p['name'].startswith('Top board ') for p in parts))))
        self.values['Bottom Boards'].setText(tr(str(sum(p['name'].startswith('Bottom board ') for p in parts))))
<<<<<<< HEAD
        weight = sum(p['length'] * p['width'] * p['thickness'] for p in parts) * 500 / 1_000_000_000
=======
        weight = sum(p.get('volume', p['length'] * p['width'] * p['thickness']) for p in parts) * 500 / 1_000_000_000
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.values['Estimated Weight'].setText(tr(f'≈ {weight:,.1f} kg'))
