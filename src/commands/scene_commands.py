"""Undoable changes to the pallet scene."""

from dataclasses import replace
from PySide6.QtGui import QUndoCommand


class ResizeCommand(QUndoCommand):
    def __init__(self, controller, before, after):
        super().__init__('Resize pallet components')
        self.controller, self.before, self.after = controller, before, after

    def undo(self):
        self.controller._restore(self.before)

    def redo(self):
        self.controller._restore(self.after)


class GroupEditCommand(QUndoCommand):
    def __init__(self, controller, parts, nails=None, label='Edit selected objects'):
        super().__init__(label)
        self.controller = controller
        self.before = [replace(p) for p in controller._parts]
        self.after = [replace(p) for p in parts]
        self.before_nails = [replace(n) for n in controller._nails]
        self.after_nails = [replace(n) for n in (controller._nails if nails is None else nails)]
        self.before_selection = list(controller.selectedIds)
        valid_after = {p.id for p in parts}
        self.after_selection = [identifier for identifier in self.before_selection if identifier in valid_after]

    def apply(self, parts, nails, selection):
        self.controller._parts = [replace(p) for p in parts]
        self.controller._nails = [replace(n) for n in nails]
        self.controller._selected_ids = list(selection)
        self.controller._prune_selection()
        self.controller.partsChanged.emit()

    def redo(self): self.apply(self.after, self.after_nails, self.after_selection)
    def undo(self): self.apply(self.before, self.before_nails, self.before_selection)


class RotateComponentCommand(ResizeCommand):
    def __init__(self, controller, before, after, nail_before, nail_after):
        super().__init__(controller, before, after)
        self.setText('Rotate component 90°')
        self.nail_before, self.nail_after = nail_before, nail_after

    def apply_nails(self, state):
        for nail in self.controller._nails:
            if nail.id in state:
                nail.x, nail.z, nail.nx, nail.nz = state[nail.id]

    def undo(self):
        self.apply_nails(self.nail_before)
        super().undo()

    def redo(self):
        self.apply_nails(self.nail_after)
        super().redo()


class LoadTemplateCommand(QUndoCommand):
    def __init__(self, controller, parts, template):
        super().__init__('Load pallet template')
        self.controller = controller
        self.before = [replace(part) for part in controller._parts]
        self.before_template = controller.template_id
        self.before_selected = controller._selected
        self.before_selection = list(controller.selectedIds)
        self.after = [replace(part) for part in parts]
        self.after_template = template

    def _apply(self, parts, template, selected):
        self.controller._parts = [replace(part) for part in parts]
        self.controller.template_id = template
        self.controller._selected = selected
        self.controller._selected_ids = [selected] if selected else []
        self.controller.selectedChanged.emit()
        self.controller.partsChanged.emit()

    def redo(self):
        self._apply(self.after, self.after_template, '')

    def undo(self):
        self._apply(self.before, self.before_template, self.before_selected)
        self.controller._selected_ids = list(self.before_selection)
        self.controller._prune_selection()


class ClearPalletCommand(QUndoCommand):
    def __init__(self, controller):
        super().__init__('Clear pallet')
        self.controller = controller
        self.parts = [replace(part) for part in controller._parts]
        self.selected = controller._selected
        self.selection = list(controller.selectedIds)

    def redo(self):
        self.controller._parts = []
        self.controller._selected = ''
        self.controller._selected_ids = []
        self.controller.selectedChanged.emit()
        self.controller.partsChanged.emit()

    def undo(self):
        self.controller._parts = [replace(part) for part in self.parts]
        self.controller._selected = self.selected
        self.controller._selected_ids = list(self.selection)
        self.controller.selectedChanged.emit()
        self.controller.partsChanged.emit()


class AddLayerCommand(QUndoCommand):
    def __init__(self, controller, parts, shifted_ids=(), existing_shift=0, detached_ids=(), aligned_positions=None):
        super().__init__('Add layer')
        self.controller = controller
        self.parts = [replace(part) for part in parts]
        self.ids = {part.id for part in parts}
        self.existing_shift = existing_shift
        self.shifted_ids = set(shifted_ids)
        self.detached = {p.id: p.support_layer for p in controller._parts if p.id in detached_ids}
        self.aligned_positions = aligned_positions or {}
        self.original_positions = {p.id: (p.x, p.z) for p in controller._parts if p.id in self.aligned_positions}

    def redo(self):
        for part in self.controller._parts:
            if part.id in self.shifted_ids:
                part.y += self.existing_shift
            if part.id in self.detached:
                part.support_layer = ''
            if part.id in self.aligned_positions:
                part.x, part.z = self.aligned_positions[part.id]
        self.controller._parts.extend(replace(part) for part in self.parts)
        self.controller.partsChanged.emit()

    def undo(self):
        self.controller._parts = [part for part in self.controller._parts if part.id not in self.ids]
        for part in self.controller._parts:
            if part.id in self.shifted_ids:
                part.y -= self.existing_shift
            if part.id in self.detached:
                part.support_layer = self.detached[part.id]
            if part.id in self.original_positions:
                part.x, part.z = self.original_positions[part.id]
        self.controller._prune_selection()
        self.controller.partsChanged.emit()


class NailCommand(QUndoCommand):
    def __init__(self, controller, nail, adding=True):
        super().__init__('Add nail' if adding else 'Delete nail')
        self.controller, self.nail, self.adding = controller, nail, adding
    def _apply(self, add):
        if add: self.controller._nails.append(self.nail)
        else: self.controller._nails = [n for n in self.controller._nails if n.id != self.nail.id]
        self.controller.partsChanged.emit()
    def redo(self): self._apply(self.adding)
    def undo(self): self._apply(not self.adding)


class EditLayerCountCommand(QUndoCommand):
    def __init__(self, controller, parts):
        super().__init__('Edit layer count')
        self.controller = controller
        self.before = [replace(part) for part in controller._parts]
        self.after = parts
        self.nails = [replace(nail) for nail in controller._nails]
        self.original_selection = controller._selected

    def apply(self, parts):
        ids = {part.id for part in parts}
        self.controller._parts = [replace(part) for part in parts]
        self.controller._nails = [replace(nail) for nail in self.nails if nail.parent_id in ids]
        self.controller._prune_selection()
        self.controller.partsChanged.emit()

    def redo(self):
        self.apply(self.after)

    def undo(self):
        self.apply(self.before)


