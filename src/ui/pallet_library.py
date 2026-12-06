"""Named pallet saves and a searchable, date-organized library."""

from src.config.paths import LIBRARY_DIR

from src.config.theme import theme_color, theme_css, STANDARD_STYLE, DialogContainer
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import re
import shutil
import qtawesome as qta

from PySide6.QtCore import Qt, QSize, QPointF, QRect, QEvent
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap, QPolygonF, QPen
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QCheckBox, QListWidget, QListWidgetItem, QListView, QAbstractItemView, QDialogButtonBox,
    QStyledItemDelegate, QMessageBox)

from src.core.xml_pallet import save_pallet_xml, load_pallet_xml




from src.config.localization import tr

class LibraryItemDelegate(QStyledItemDelegate):
    def __init__(self, library):
        super().__init__(library.tree)
        self.library = library
        self.delete_icon = qta.icon('mdi6.trash-can-outline', color=theme_color('white'))

    @staticmethod
    def delete_rect(rect):
        return QRect(rect.right()-31, rect.top()+5, 26, 26)

    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        rect = self.delete_rect(option.rect)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(theme_color('danger')))
        painter.drawRoundedRect(rect, 7, 7)
        self.delete_icon.paint(painter, rect.adjusted(4, 4, -4, -4))
        painter.restore()

    def editorEvent(self, event, model, option, index):
        if event.type() in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease,
                            QEvent.Type.MouseButtonDblClick):
            if event.button() == Qt.MouseButton.LeftButton and self.delete_rect(option.rect).contains(event.position().toPoint()):
                if event.type() == QEvent.Type.MouseButtonRelease:
                    path, is_folder = index.data(Qt.ItemDataRole.UserRole)
                    self.library.delete_item(Path(path), is_folder)
                return True
        return super().editorEvent(event, model, option, index)


def pallet_thumbnail(path):
    """Render an isometric preview directly from the project's board geometry."""
    parts = load_pallet_xml(path)
    def project(x, y, z):
        return QPointF((x-z)*0.866, (x+z)*0.5-y)
    boxes = []
    for p in parts:
        x0, x1 = p.x-p.length/2, p.x+p.length/2
        y0, y1 = p.y-p.thickness/2, p.y+p.thickness/2
        z0, z1 = p.z-p.width/2, p.z+p.width/2
        faces = [([project(x0,y0,z1), project(x1,y0,z1), project(x1,y1,z1), project(x0,y1,z1)], '#99703f'),
                 ([project(x1,y0,z0), project(x1,y0,z1), project(x1,y1,z1), project(x1,y1,z0)], '#b48750'),
                 ([project(x0,y1,z0), project(x1,y1,z0), project(x1,y1,z1), project(x0,y1,z1)], '#dfb77c')]
        boxes.append((p.x+p.z+p.y, faces))
    points = [point for _, faces in boxes for face, _ in faces for point in face]
    xmin, xmax = min(p.x() for p in points), max(p.x() for p in points)
    ymin, ymax = min(p.y() for p in points), max(p.y() for p in points)
    pixmap = QPixmap(320, 200)
    pixmap.fill(QColor(theme_color('secondary')))
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    scale = min(292/max(xmax-xmin, 1), 172/max(ymax-ymin, 1))
    painter.translate((320-(xmax-xmin)*scale)/2, (200-(ymax-ymin)*scale)/2)
    painter.scale(scale, scale)
    painter.translate(-xmin, -ymin)
    pen = QPen(QColor('#725333'))
    pen.setCosmetic(True)
    painter.setPen(pen)
    for _, faces in sorted(boxes, key=lambda box: box[0]):
        for face, color in faces:
            painter.setBrush(QColor(color))
            painter.drawPolygon(QPolygonF(face))
    painter.end()
    return QIcon(pixmap)


STYLE = STANDARD_STYLE + "QDialog { background: transparent; } QListWidget::item { padding: 9px; border-radius: 10px; }"


class SaveProjectDialog(DialogContainer):
<<<<<<< HEAD
    def __init__(self, parts, parent=None, library_dir=LIBRARY_DIR):
        super().__init__(parent)
        self.parts = parts
=======
    def __init__(self, parts, parent=None, library_dir=LIBRARY_DIR, *, nails=(), nail_patterns=()):
        super().__init__(parent)
        self.parts = parts
        self.nails = nails
        self.nail_patterns = tuple(nail_patterns)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.library_dir = Path(library_dir)
        self.saved_path = None
        self.setWindowTitle(tr('Save Pallet Project'))
        self.setMinimumWidth(440)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)
        layout.addWidget(QLabel(tr('Project name')))
        self.name_field = QLineEdit()
        self.name_field.setPlaceholderText(tr('e.g. Warehouse pallet'))
        self.name_field.setMaxLength(120)
        layout.addWidget(self.name_field)
        self.date_folder = datetime.now(ZoneInfo('Asia/Beirut')).date().isoformat()
        layout.addWidget(QLabel(tr(f'Saved in pallets_lib / {self.date_folder}')))
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.setStyleSheet(theme_css('color: @text;'))
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.save_button = buttons.button(QDialogButtonBox.StandardButton.Save)
        self.save_button.setStyleSheet('background: '+theme_color('blue')+'; color: white;')
        self.save_button.setEnabled(False)
        self.name_field.textChanged.connect(lambda text: self.save_button.setEnabled(bool(text.strip())))
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        name = self.name_field.text().strip()
        if not name or name in ('.', '..') or re.search(r'[<>:"/\\|?*\x00-\x1f]', name) or name.endswith('.'):
            self.error.setText(tr('Enter a project name without file path characters.'))
            return
        folder = self.library_dir / self.date_folder
        path = folder / f'{name}.xml'
        try:
            folder.mkdir(parents=True, exist_ok=True)
            # Reserve a new file so existing projects are never silently replaced.
            with path.open('xb'):
                pass
            try:
<<<<<<< HEAD
                save_pallet_xml(path, self.parts, name=name)
=======
                save_pallet_xml(path, self.parts, name=name, nails=self.nails, nail_patterns=self.nail_patterns)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            except Exception:
                path.unlink(missing_ok=True)
                raise
        except FileExistsError:
            self.error.setText(tr('This project name already exists today. Choose another name.'))
            return
        except (OSError, ValueError) as exc:
            self.error.setText(tr(str(exc)))
            return
        self.saved_path = path
        self.accept()


class PalletLibraryDialog(DialogContainer):
    def __init__(self, parent=None, library_dir=LIBRARY_DIR):
        super().__init__(parent)
        self.library_dir = Path(library_dir)
        self.selected_path = None
        self.current_folder = self.library_dir
        self.thumbnail_cache = {}
        self.setWindowTitle(tr('Pallet Library'))
        self.resize(660, 520)
        self.setStyleSheet(STYLE)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('Filter projects or dates…'))
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.show_all = QCheckBox(tr('Show all pallets without date folders'))
        layout.addWidget(self.show_all)
        navigation = QHBoxLayout()
        self.back_button = QPushButton(tr('Back'))
        self.back_button.clicked.connect(self.go_back)
        navigation.addWidget(self.back_button)
        self.location = QLabel(tr('Pallet Library'))
        navigation.addWidget(self.location, 1)
        layout.addLayout(navigation)
        self.tree = QListWidget()
        self.tree.setItemDelegate(LibraryItemDelegate(self))
        self.tree.setViewMode(QListView.ViewMode.IconMode)
        self.tree.setResizeMode(QListView.ResizeMode.Adjust)
        self.tree.setMovement(QListView.Movement.Static)
        self.tree.setGridSize(QSize(190, 150))
        self.tree.setSpacing(10)
        self.tree.setWordWrap(True)
        self.tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.tree.setIconSize(QSize(160, 100))
        layout.addWidget(self.tree)
        self.status = QLabel()
        layout.addWidget(self.status)
        actions = QHBoxLayout()
        refresh = QPushButton(tr('Refresh'))
        refresh.clicked.connect(self.refresh)
        actions.addWidget(refresh)
        actions.addStretch()
        close = QPushButton(tr('Close'))
        close.clicked.connect(self.reject)
        actions.addWidget(close)
        self.open_button = QPushButton(tr('Open project'))
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self.open_selected)
        actions.addWidget(self.open_button)
        layout.addLayout(actions)
        self.search.textChanged.connect(self.refresh)
        self.show_all.toggled.connect(self.refresh)
        self.tree.itemSelectionChanged.connect(self.update_selection)
        self.tree.itemDoubleClicked.connect(lambda *_: self.open_selected())
        self.refresh()

    def go_back(self):
        self.current_folder = self.current_folder.parent
        self.refresh()

    def refresh(self):
        self.tree.clear()
        self.open_button.setEnabled(False)
        flat = self.show_all.isChecked()
        self.back_button.setEnabled(not flat and self.current_folder != self.library_dir)
        self.location.setText(tr('All pallets' if flat else 'Pallet Library' if self.current_folder == self.library_dir
                              else str(self.current_folder.relative_to(self.library_dir))))
        query = self.search.text().strip().casefold()
        count = 0
        try:
            if flat:
                paths = list(self.library_dir.rglob('*.xml'))
            else:
                paths = list(self.current_folder.iterdir()) if self.current_folder.exists() else []
            paths.sort(key=lambda p: (not p.is_dir(), p.name.casefold()))
            for path in paths:
                is_folder = path.is_dir()
                if not is_folder and path.suffix.lower() != '.xml':
                    continue
                relative = path.relative_to(self.library_dir)
                if query not in str(relative).casefold():
                    if not is_folder or not any(query in str(child.relative_to(self.library_dir)).casefold()
                                               for child in path.rglob('*.xml')):
                        continue
                item = QListWidgetItem(path.name if is_folder else path.stem)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                item.setSizeHint(QSize(180, 140))
                if is_folder:
                    item.setIcon(qta.icon('mdi6.folder', color='#e4b65f'))
                else:
                    try:
                        stamp = path.stat().st_mtime_ns
                        cached = self.thumbnail_cache.get(path)
                        if cached is None or cached[0] != stamp:
                            cached = (stamp, pallet_thumbnail(path))
                            self.thumbnail_cache[path] = cached
                        item.setIcon(cached[1])
                    except (OSError, ValueError):
                        item.setText(tr(f'{path.stem} (preview unavailable)'))
                item.setData(Qt.ItemDataRole.UserRole, (str(path), is_folder))
                item.setToolTip(tr(f'{relative}\nUse the trash icon to delete this item.'))
                self.tree.addItem(item)
                count += 1
            self.status.setText(tr(f'{count} item(s)' if count else 'No matching items. Save a pallet to add it here.'))
        except OSError as exc:
            self.status.setText(tr('Cannot read library: {error}', error=str(exc)))

    def delete_item(self, path, is_folder):
        message = (f'Delete folder "{path.name}" and all projects inside it?'
                   if is_folder else f'Delete project "{path.stem}"?')
        answer = QMessageBox.question(self, tr('Delete library item'), tr(message),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            # Only allow deletion of entries inside this library.
            path.absolute().relative_to(self.library_dir.absolute())
            if path.absolute() == self.library_dir.absolute():
                raise ValueError('The library root cannot be deleted.')
            if is_folder and not path.is_symlink():
                shutil.rmtree(path)
            else:
                path.unlink()
            self.thumbnail_cache.clear()
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr('Delete failed'), tr(str(exc)))
        self.refresh()

    def update_selection(self):
        item = self.tree.currentItem()
        data = item.data(Qt.ItemDataRole.UserRole) if item else None
        self.open_button.setEnabled(bool(data))
        self.open_button.setText(tr('Open folder' if data and data[1] else 'Open project'))

    def open_selected(self):
        item = self.tree.currentItem()
        data = item.data(Qt.ItemDataRole.UserRole) if item else None
        if data:
            path, is_folder = data
            if is_folder:
                self.current_folder = Path(path)
                self.refresh()
            else:
                self.selected_path = Path(path)
                self.accept()
