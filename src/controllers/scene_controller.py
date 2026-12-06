"""Qt bridge between the editable component model and the 3D scene."""

from src.config.paths import PALLET_TEMPLATES_DIR
from dataclasses import replace
from uuid import uuid4
from PySide6.QtCore import QObject, Property, Signal, Slot
<<<<<<< HEAD
from PySide6.QtGui import QUndoStack
=======
from PySide6.QtGui import QUndoStack, QVector3D
>>>>>>> 033156a (Update nail placement settings and improve UI design)
from src.selection.selection_manager import SelectionManager
from src.commands.scene_commands import (ResizeCommand, GroupEditCommand, RotateComponentCommand,
    LoadTemplateCommand, ClearPalletCommand, AddLayerCommand, NailCommand, EditLayerCountCommand)
from src.core.layers import bounds, grouped_layers, preserve_spacing, stack_layers
from src.models.pallet import default_pallet
from src.geometry.alignment.support_alignment import realign_supported_layers
<<<<<<< HEAD
=======
from src.geometry.cutting import collision as solid_collision, vertical_bounds, world_bounds
>>>>>>> 033156a (Update nail placement settings and improve UI design)


class SceneController(QObject):
    partsChanged = Signal()
    selectedChanged = Signal()
    geometryError = Signal(str)
    alignmentInfo = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._parts = default_pallet()
        self._nails = []
<<<<<<< HEAD
=======
        self.nailing_settings = None
        self.nail_profiles = {}
        self._nailing_snapshot = None
        self._nailing_assembly = None
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        self.template_id = 'four_way'
        self._selection = SelectionManager()
        self._selected = ''
        self._selected_ids = []
        self._clipboard = []
        self.synchronize_layers = True
        self.auto_stack_layers = True
        self.anchor_selected_layer = False
        self.undo_stack = QUndoStack(self)

    @property
    def _selected(self):
        return self._selection.primary

    @_selected.setter
    def _selected(self, value):
        self._selection.primary = value

    @property
    def _selected_ids(self):
        return self._selection.ids

    @_selected_ids.setter
    def _selected_ids(self, value):
        self._selection.replace(value)

    @Property('QVariantList', notify=partsChanged)
    def parts(self):
        return [part.as_dict() for part in self._parts]

<<<<<<< HEAD
=======
    def snapshot_parts(self):
        return tuple(replace(part) for part in self._parts)

    def _pallet_origin(self):
        bounds = [world_bounds(part) for part in self._parts]
        return (min((box[0][0] for box in bounds), default=0),
                min((box[1][0] for box in bounds), default=0),
                max((box[2][1] for box in bounds), default=0))

    def plan_origin(self):
        """Return the pallet's lower-left footprint corner in model X/Z."""
        x, _, z = self._pallet_origin()
        return x, z

    @Property(QVector3D, notify=partsChanged)
    def palletOrigin(self):
        return QVector3D(*self._pallet_origin())

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    @Property('QVariantList', notify=partsChanged)
    def nails(self):
        parents = {p.id: p for p in self._parts}
        return [n.as_dict(parents[n.parent_id]) for n in self._nails if n.parent_id in parents]

    @Slot(str, float, float, float, float, float, float, float, float, float, float, result=str)
    def validateNail(self, parent, x, y, z, nx, ny, nz, length, diameter, head, depth):
        from src.core.nails import validate
        return validate(self._parts, self._nails, parent, (x,y,z), (nx,ny,nz), length, diameter, head, depth)

    @Slot(str, float, float, float, float, float, float, float, float, float, str, float, result=bool)
    def addNail(self, parent, x, y, z, nx, ny, nz, length, diameter, head, head_type, depth):
        from src.core.nails import Nail
        from src.geometry.planar import rotate_xz
        if self.validateNail(parent, x,y,z,nx,ny,nz,length,diameter,head,depth) or head_type not in ('flat', 'round', 'countersunk'):
            return False
        p = next(p for p in self._parts if p.id == parent)
        x, z = rotate_xz(x - p.x, z - p.z, -p.angle)
        nx, nz = rotate_xz(nx, nz, -p.angle)
        n = Nail(uuid4().hex, parent, x/p.length, (y-p.y)/p.thickness, z/p.width,
                 nx,ny,nz,length,diameter,head,head_type,depth)
        self.undo_stack.push(NailCommand(self, n))
        return True

    @Slot(str)
    def removeNail(self, identifier):
        nail = next((n for n in self._nails if n.id == identifier), None)
        if nail: self.undo_stack.push(NailCommand(self, nail, False))

<<<<<<< HEAD
=======
    def nailing_assembly(self):
        from src.core.nails import NailingAssembly

        if self._nailing_snapshot != tuple(self._parts):
            self._nailing_snapshot = tuple(replace(part) for part in self._parts)
            self._nailing_assembly = NailingAssembly(self._nailing_snapshot)
        return self._nailing_assembly

    @Slot(str, float, float, float, float, result='QVariantMap')
    def plannedNailPreview(self, parent, x, y, z, normal_y):
        from src.config.localization import tr
        from src.core.nails import NailLengthError

        settings = self.nailing_settings
        if settings is None:
            return {}
        try:
            result = self.nailing_assembly().resolve(parent, x, y, z, normal_y, settings, self._nails)
        except ValueError as exc:
            error = tr(str(exc))
            if isinstance(exc, NailLengthError):
                error += ' ' + tr('Recommended: {length} mm', length=f'{exc.recommended:.2f}')
            return dict(x=x, y=y, z=z, ny=settings.normal_y, length=settings.length,
                        depth=settings.length, error=error)
        result['error'] = ''
        result['readout'] = tr('Nail length: {length} mm · Recommended: {recommended} mm',
                               length=f"{result['length']:.2f}", recommended=f"{result['recommended']:.2f}")
        return result

    @Slot(str, float, float, float, float, result=bool)
    def addPlannedNail(self, parent_id, x, y, z, normal_y):
        from src.core.nails import attached_nail

        settings = self.nailing_settings
        if settings is None:
            return False
        result = self.plannedNailPreview(parent_id, x, y, z, normal_y)
        if result.get('error'):
            return False
        parent = self.nailing_assembly().parts[parent_id]
        self.undo_stack.push(NailCommand(self, attached_nail(parent, result, settings)))
        return True

    def plan_nail_batch(self, patterns, *, include_disabled=False):
        from src.core.nail_patterns import plan_nail_batch

        return plan_nail_batch(self.nailing_assembly(), patterns, self._nails, include_disabled=include_disabled)

    def set_nail_profiles(self, profiles):
        if profiles != self.nail_profiles:
            self.undo_stack.push(GroupEditCommand(self, self._parts, label='Save nail settings', nail_profiles=profiles))

    def nail_plan_state(self):
        return self.snapshot_parts(), tuple(replace(nail) for nail in self._nails)

    def auto_nail_pallet(self, patterns, *, profiles=None, preview=None):
        batch = preview[1] if preview and preview[0] == self.nail_plan_state() else self.plan_nail_batch(patterns)
        if batch.nails:
            self.undo_stack.push(GroupEditCommand(self, self._parts, [*self._nails, *batch.nails],
                                                  'Auto nail pallet', nail_profiles=profiles))
        elif profiles is not None:
            self.set_nail_profiles(profiles)
        return batch

    @Slot(QVector3D, QVector3D, bool, result='QVariantMap')
    def aimPlannedNail(self, origin, direction, drop):
        if self.nailing_settings is None or direction.lengthSquared() < 1e-8:
            return {}
        hit = self.nailing_assembly().pick(origin.toTuple(), direction.toTuple())
        if hit is None:
            return {}
        draft = self.plannedNailPreview(*hit)
        if drop and not draft.get('error'):
            self.addPlannedNail(*hit)
        return draft

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    @Property(str, notify=selectedChanged)
    def selectedId(self):
        return self._selected

    @Property('QVariantList', notify=selectedChanged)
    def selectedIds(self):
        valid = {p.id for p in self._parts if p.visible}
        return [identifier for identifier in self._selected_ids if identifier in valid]

    def _prune_selection(self):
        ids = {p.id for p in self._parts if p.visible}
        self._selection.retain(ids)
        self.selectedChanged.emit()

    @Slot(str)
    def select(self, identifier):
        self._selected = identifier if any(p.id == identifier and p.visible for p in self._parts) else ''
        self._selected_ids = [self._selected] if self._selected else []
        self.selectedChanged.emit()

    @Slot(str)
    def toggleSelection(self, identifier):
        if not identifier:
            self.select('')
            return
        if not any(p.id == identifier and p.visible for p in self._parts):
            return
        self._selection.toggle(identifier)
        self.selectedChanged.emit()

    @Slot()
    def selectAll(self):
        self._selected_ids = [p.id for p in self._parts if p.visible]
        self._selected = self._selected_ids[-1] if self._selected_ids else ''
        self.selectedChanged.emit()

<<<<<<< HEAD
=======
    def current_layer_members(self, anchor_id):
        anchor = next((p for p in self._parts if p.id == anchor_id and p.visible), None)
        if anchor is None:
            return []
        plane = vertical_bounds(anchor)[0]
        return [p for p in self._parts if p.layer == anchor.layer
                and abs(vertical_bounds(p)[0] - plane) < 1e-6]

    def select_current_layer(self, anchor_id):
        members = self.current_layer_members(anchor_id)
        if not members:
            return
        identifiers = [p.id for p in members if p.visible and p.id != anchor_id] + [anchor_id]
        if identifiers != self.selectedIds:
            self._selection.replace(identifiers)
            self.selectedChanged.emit()

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def resize_selection(self, dimension, value):
        ids = set(self.selectedIds)
        if len(ids) <= 1:
            return self.resize_selected_dimension(self._selected, dimension, value)
        if dimension not in ('length', 'width', 'thickness') or value <= 0:
            return False
        if dimension == 'thickness':
            return self._resize_heights(ids, value)
        from src.geometry.alignment.board_resize import resize_board
        parts = [replace(p) for p in self._parts]
        try:
            pending = set(ids)
            while pending:
                selected = next(p for p in parts if p.id in pending)
                group = {p.id for p in parts if p.id in pending and p.layer == selected.layer and abs(p.y-selected.y) < 1e-6}
                if dimension != 'thickness' and selected.kind in ('board', 'crossboard', 'stringer'):
                    changed = {p.id: p for p in resize_board(parts, selected, {dimension: value}, group)}
                    parts = [changed.get(p.id, p) for p in parts]
                else:
                    for p in parts:
                        if p.id in group:
                            setattr(p, dimension, value)
                pending -= group
            self._validate_group_geometry(parts)
        except ValueError as exc:
            self.partsChanged.emit()
            self.geometryError.emit(str(exc))
            return False
        self.undo_stack.push(GroupEditCommand(self, parts))
        return True

    def _validate_group_geometry(self, parts):
        from src.geometry.planar import overlap_plan
        old = {p.id: p for p in self._parts}
        def overlaps(a, b):
<<<<<<< HEAD
=======
            if a.cut_data or b.cut_data:
                (low, high), (other_low, other_high) = vertical_bounds(a), vertical_bounds(b)
                return min(high, other_high) - max(low, other_low) > 1e-6 and solid_collision(a, b)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            return abs(a.y-b.y) < (a.thickness+b.thickness)/2 - 1e-6 and overlap_plan(a, b, 1e-6)
        for i, part in enumerate(parts):
            for other in parts[i+1:]:
                if overlaps(part, other) and (part.id not in old or other.id not in old or not overlaps(old[part.id], old[other.id])):
                    raise ValueError('The operation would overlap another component.')

    def _group_transform(self, tool, first, second):
        from src.geometry.planar import rotate_xz
        ids = set(self.selectedIds)
        parts = [replace(p) for p in self._parts]
        chosen = [p for p in parts if p.id in ids]
        if not chosen:
            return False
        if tool == 'resize':
            from src.geometry.alignment.board_resize import resize_board
            pending = set(ids)
            try:
                while pending:
                    selected = next(p for p in parts if p.id in pending)
                    group = {p.id for p in parts if p.id in pending and p.layer == selected.layer and abs(p.y-selected.y) < 1e-6}
                    updates = {p.id: {'length': max(1, p.length+first), 'width': max(1, p.width+second)}
                               for p in parts if p.id in group}
                    changed = {p.id: p for p in resize_board(parts, selected, {}, group, updates)}
                    parts = [changed.get(p.id, p) for p in parts]
                    pending -= group
                self._validate_group_geometry(parts)
            except ValueError as exc:
                self.geometryError.emit(str(exc))
                return False
            self.undo_stack.push(GroupEditCommand(self, parts))
            return True
        cx = sum(p.x for p in chosen) / len(chosen)
        cz = sum(p.z for p in chosen) / len(chosen)
        for p in chosen:
            if tool == 'move':
                p.x += first
                p.z += second
            elif tool == 'rotate':
                x, z = rotate_xz(p.x-cx, p.z-cz, 90)
                p.x, p.z, p.angle = cx+x, cz+z, (p.angle+90) % 360
        try:
            self._validate_group_geometry(parts)
        except ValueError as exc:
            self.geometryError.emit(str(exc))
            return False
        self.undo_stack.push(GroupEditCommand(self, parts))
        return True

    def copy_selection(self):
        ids = set(self.selectedIds)
        self._clipboard = [replace(p) for p in self._parts if p.id in ids]

    def paste_selection(self):
        if not self._clipboard:
            return
<<<<<<< HEAD
        from src.geometry.planar import projected_size
        right = max(p.x + projected_size(p.length, p.width, p.angle)[0]/2 for p in self._parts) if self._parts else 0
        left = min(p.x - projected_size(p.length, p.width, p.angle)[0]/2 for p in self._clipboard)
=======
        right = max((world_bounds(p)[0][1] for p in self._parts), default=0)
        left = min(world_bounds(p)[0][0] for p in self._clipboard)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        copies = [replace(p, id=uuid4().hex, x=p.x+right-left+30) for p in self._clipboard]
        parts = [replace(p) for p in self._parts] + copies
        try:
            self._validate_group_geometry(parts)
        except ValueError as exc:
            self.geometryError.emit(str(exc))
            return
        command = GroupEditCommand(self, parts, label='Paste objects')
        command.after_selection = [p.id for p in copies]
        self.undo_stack.push(command)

    def set_selection_appearance(self, **updates):
        ids = set(self.selectedIds)
        if ids:
            parts = [replace(p, **updates) if p.id in ids else replace(p) for p in self._parts]
            self.undo_stack.push(GroupEditCommand(self, parts, label='Change appearance'))

    def delete_selection(self):
        ids = set(self.selectedIds)
        if not ids:
            return
        parts = [p for p in self._parts if p.id not in ids]
        nails = [n for n in self._nails if n.parent_id not in ids]
        self.undo_stack.push(GroupEditCommand(self, parts, nails, 'Delete objects'))

<<<<<<< HEAD
=======
    def delete_current_layer(self, anchor_id):
        members = self.current_layer_members(anchor_id)
        if not members:
            return False
        removed = {part.id for part in members}
        layer = members[0].layer
        remaining = [part for part in self._parts if part.id not in removed]
        layer_still_exists = any(part.layer == layer for part in remaining)
        assembly = None
        nails = []
        for nail in self._nails:
            if nail.parent_id in removed:
                continue
            if layer in nail.connected_layers:
                if not layer_still_exists:
                    continue
                if assembly is None:
                    assembly = self.nailing_assembly()
                parent = assembly.parts.get(nail.parent_id)
                if parent is not None:
                    world = nail.as_dict(parent)
                    contacts = assembly._shaft_contacts(world['x'], world['z'], world['y'],
                                                        world['y'] - world['ny'] * nail.depth)
                    if removed & contacts:
                        continue
            nails.append(nail)
        self.undo_stack.push(GroupEditCommand(self, remaining, nails, 'Delete current layer'))
        return True

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def load_template(self, template):
        from pathlib import Path
        from src.core.xml_pallet import load_pallet_xml
        filenames = {'four_way': 'four_way.xml', 'two_way': 'two_way.xml',
                     'perimeter': 'perimiter.xml',
                     'reversible_two_way': 'reversible_two_way.xml'}
        if template not in filenames:
            raise ValueError('No XML template is available for this pallet type.')
        path = PALLET_TEMPLATES_DIR / filenames[template]
        parts = load_pallet_xml(path)
        self.undo_stack.push(LoadTemplateCommand(self, parts, template))

    def load_project(self, path):
        from src.core.xml_pallet import load_pallet_xml
<<<<<<< HEAD
        parts = load_pallet_xml(path)
        command = LoadTemplateCommand(self, parts, '')
=======
        parts, nails, profiles = load_pallet_xml(path, preserve_ids=True, include_nails=True, include_nail_patterns=True)
        command = LoadTemplateCommand(self, parts, '', nails=nails, nail_profiles=profiles)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        command.setText('Open pallet project')
        self.undo_stack.push(command)

    def clear_all(self):
        if self._parts:
            self.undo_stack.push(ClearPalletCommand(self))

<<<<<<< HEAD
=======
    def apply_object_cut(self, original, result):
        if result is None or original not in self._parts or result.id != original.id or not result.cut_data:
            return False
        changed = [result if part.id == original.id else part for part in self._parts]
        self.undo_stack.push(GroupEditCommand(self, changed, label='Cut object'))
        return True

    def commit_smart_board(self, placement):
        from src.geometry.positioning.smart_placement import EPSILON, SmartPlacementEngine

        if not placement.valid:
            return False
        engine = SmartPlacementEngine(self._parts)
        surface, draft = placement.surface, placement.board
        if surface.layer is not None and not any(
                any(p.layer == surface.layer for p in members) and abs(base - surface.base) <= EPSILON
                for members, base, _ in engine.layers):
            return False
        checked = engine.evaluate(draft, surface, engine.obstacles(surface, draft.thickness),
                                  engine.supports(surface), placement.snapped_axes)
        if not checked.valid:
            return False
        names = {part.name for part in self._parts}
        number = 1
        while f'Board {number}' in names:
            number += 1
        new_board = replace(draft, id=uuid4().hex, name=f'Board {number}',
                            layer=surface.layer or 'custom-' + uuid4().hex,
                            reference_layer=surface.reference)
        command = AddLayerCommand(self, [new_board])
        command.setText('Place board')
        self.undo_stack.push(command)
        return True

    def commit_smart_move(self, placement, *, transform='move'):
        from src.geometry.positioning.smart_placement import SmartPlacementEngine

        if not placement.valid or not placement.objects:
            return False
        drafts = {part.id: part for part in placement.objects}
        originals = {part.id: part for part in self._parts if part.id in drafts and part.visible}
        if drafts.keys() != originals.keys():
            return False
        drafts = {identifier: replace(originals[identifier], x=draft.x, y=draft.y, z=draft.z, angle=draft.angle,
                                      length=draft.length if transform == 'resize' else originals[identifier].length,
                                      width=draft.width if transform == 'resize' else originals[identifier].width)
                  for identifier, draft in drafts.items()}
        stationary = [p for p in self._parts if p.id not in drafts]
        floor = min(vertical_bounds(p)[0] for p in self._parts)
        engine = SmartPlacementEngine(stationary, floor=floor)
        status, _, _ = engine.evaluate_move(tuple(drafts.values()), placement.surface, placement.snapped_axes,
                                            engine.move_dependents(originals.values()))
        if status == 'invalid':
            return False
        new_layers = {}
        occupied_layers = {p.layer for p in stationary}
        destinations = {identifier: engine.destination_layer(originals[identifier], draft, placement.surface)
                        for identifier, draft in drafts.items()}
        tiers = {identifier: (originals[identifier].layer, round(vertical_bounds(draft)[0], 5))
                 for identifier, draft in drafts.items()}
        tier_layers = {tiers[identifier]: layer for identifier, layer in destinations.items() if layer}
        for identifier, draft in drafts.items():
            original = originals[identifier]
            if original == draft:
                continue
            if transform != 'move':
                drafts[identifier] = replace(draft, support_layer='')
                continue
            key = tiers[identifier]
            layer = destinations[identifier] or tier_layers.get(key, '')
            if not layer and original.layer not in occupied_layers:
                layer = original.layer
            if not layer:
                if key not in new_layers:
                    new_layers[key] = 'custom-' + uuid4().hex
                layer = new_layers[key]
            drafts[identifier] = replace(draft, layer=layer, support_layer='',
                                         reference_layer=placement.surface.reference or original.reference_layer)
        if all(drafts[identifier] == original for identifier, original in originals.items()):
            return False
        parts = [drafts.get(part.id, part) for part in self._parts]
        label = {'move': 'Move selected objects', 'resize': 'Resize selected object',
                 'rotate': 'Rotate selected objects'}[transform]
        self.undo_stack.push(GroupEditCommand(self, parts, label=label))
        return True

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def _snapshot(self):
        return {p.id: (p.length, p.width, p.thickness, p.x, p.y, p.z) for p in self._parts}

    def _restore(self, state):
        for p in self._parts:
            if p.id in state:
                p.length, p.width, p.thickness, p.x, p.y, p.z = state[p.id]
        self.partsChanged.emit()

    def _commit_resize(self, before):
        after = self._snapshot()
        if before != after:
            self.undo_stack.push(ResizeCommand(self, before, after))

    def _resize_dimensions(self, selected, updates):
        if 'thickness' in updates:
            targets = ([p for p in self._parts if p.layer == selected.layer]
                       if self.synchronize_layers else [selected])
            return self._resize_heights({p.id for p in targets}, updates['thickness'],
                                        {key: value for key, value in updates.items() if key != 'thickness'})
        layers = grouped_layers(self._parts)
        layer = next(group for group in layers if selected in group)
        from src.geometry.alignment.automatic_alignment import auto_align_layer_objects, layer_footprint
        anchor = layers.index(layer) if self.anchor_selected_layer else 0
        anchor_bottom = bounds(layers[anchor])[0]
        before = self._snapshot()
        original_layer_bottom = bounds(layer)[0]
        # Use the touching layer below as the reference, or the one above for
        # the bottom layer. Preserve whichever pair of ends was closest.
        reference = None
        edge = None
        if 'length' in updates and updates['length'] != selected.length:
            index = layers.index(layer)
            candidates = []
            for neighbor_index in (index - 1, index + 1):
                if 0 <= neighbor_index < len(layers):
                    neighbor = layers[neighbor_index]
                    separation = (abs(bounds(layer)[0] - bounds(neighbor)[1])
                                  if neighbor_index < index else
                                  abs(bounds(neighbor)[0] - bounds(layer)[1]))
                    if separation < 1e-6:
                        candidates.append(neighbor)
            if candidates:
                reference = candidates[0]
                layer_ends = (min(p.x - p.length / 2 for p in layer),
                              max(p.x + p.length / 2 for p in layer))
                reference_ends = (min(p.x - p.length / 2 for p in reference),
                                  max(p.x + p.length / 2 for p in reference))
                edge = min(range(2), key=lambda i: abs(layer_ends[i] - reference_ends[i]))
        for dimension, value in updates.items():
            if value <= 0:
                return False
        for dimension, value in updates.items():
            targets = layer if self.synchronize_layers else [selected]
            old_sizes = {p.id: getattr(p, dimension) for p in layer}
            for p in targets:
                setattr(p, dimension, value)
                if dimension == 'thickness' and self.auto_stack_layers:
                    p.y = original_layer_bottom + value / 2
            preserve_spacing(layer, selected, dimension, old_sizes)
        if self.auto_stack_layers:
            stack_layers(layers, anchor, anchor_bottom)
        try:
            realign_supported_layers(self._parts)
            if reference is not None:
                sign = -1 if edge == 0 else 1
                layer_edge = (min if edge == 0 else max)(p.x + sign * p.length / 2 for p in layer)
                reference_edge = (min if edge == 0 else max)(p.x + sign * p.length / 2 for p in reference)
                for part in layer:
                    part.x += reference_edge - layer_edge
                if any(p.support_layer == selected.layer for p in self._parts):
                    realign_supported_layers(self._parts)
                # A linked deck must retain the contact required by its support.
                for board in layer:
                    if board.support_layer:
                        blocks = [p for p in self._parts if p.layer == board.support_layer and p.kind == 'block']
                        if not any(all(
                            min(getattr(board, axis) + getattr(board, size) / 2,
                                getattr(block, axis) + getattr(block, size) / 2) -
                            max(getattr(board, axis) - getattr(board, size) / 2,
                                getattr(block, axis) - getattr(block, size) / 2) + 1e-7 >=
                            0.25 * min(getattr(board, size), getattr(block, size))
                            for axis, size in (('x', 'length'), ('z', 'width')))
                            for block in blocks):
                            raise ValueError('The resized layer cannot align with its support while maintaining contact.')
            if any(dimension in updates for dimension in ('length', 'width')):
                auto_align_layer_objects(layer, layer_footprint(layer),
                                         [p for p in self._parts if p.layer != selected.layer])
        except ValueError as exc:
            self._restore(before)
            self.geometryError.emit(str(exc))
            return False
        self._commit_resize(before)
        return True

    def adjust_layers(self):
        from src.geometry.alignment.automatic_alignment import adjust_layers
        before = self._snapshot()
        try:
            adjust_layers(self._parts)
        except ValueError as exc:
            self._restore(before)
            self.geometryError.emit(str(exc))
            return False
        self._commit_resize(before)
        return True

    @Slot(str, float, float, float, result=bool)
    def resize(self, identifier, length, width, thickness):
        selected = next((p for p in self._parts if p.id == identifier), None)
        if not selected:
            return False
        updates = {name: value for name, value in (('length', length), ('width', width), ('thickness', thickness))
                   if getattr(selected, name) != value}
        if selected.kind in ('board', 'crossboard', 'stringer') and updates and 'thickness' not in updates:
            return self._resize_single_board(selected, updates)
        return self._resize_dimensions(selected, updates) if updates else True

    def resize_layer_dimension(self, identifier, dimension, value):
        selected = next((p for p in self._parts if p.id == identifier), None)
        if selected is None or dimension not in ('length', 'width', 'thickness'):
            return False
        return self._resize_dimensions(selected, {dimension: value})

    def resize_selected_dimension(self, identifier, dimension, value):
        """Resize only the selected component, retaining an undoable edit."""
        selected = next((p for p in self._parts if p.id == identifier and p.visible), None)
        if selected is None or dimension not in ('length', 'width', 'thickness') or value <= 0:
            return False
        if abs(getattr(selected, dimension) - value) < 1e-9:
            return True
        if dimension == 'thickness':
            return self._resize_heights({identifier}, value)
        if dimension in ('length', 'width') and selected.kind in ('board', 'crossboard', 'stringer'):
            return self._resize_single_board(selected, {dimension: value})
        before = self._snapshot()
        setattr(selected, dimension, value)
        self._commit_resize(before)
        return True

    def _resize_heights(self, identifiers, height, extra_updates=None):
        """Snap resized components to actual overlapping boards, using Y as up."""
        from math import isfinite
        from src.geometry.planar import overlap_plan

        updates = extra_updates or {}
        if not isfinite(height) or height <= 0 or any(not isfinite(v) or v <= 0 for v in updates.values()):
            return False
        originals = {p.id: p for p in self._parts}
        parts = [replace(p) for p in self._parts]
        by_id = {p.id: p for p in parts}
        identifiers = set(identifiers) & by_id.keys()
        if not identifiers:
            return False
        for identifier in identifiers:
            part = by_id[identifier]
            part.thickness = height
            for name, value in updates.items():
                setattr(part, name, value)

        # Choose a supporting board from the original vertical arrangement;
        # a footprint overlap must exist in the proposed geometry.
        supports = {}
        for identifier in identifiers:
            old, part = originals[identifier], by_id[identifier]
            bottom, top = old.y - old.thickness/2, old.y + old.thickness/2
            candidates = [p for p in parts if p.id != identifier and p.kind in ('board', 'crossboard', 'stringer')
                          and overlap_plan(part, p, 1e-6)]
            below = [p for p in candidates if originals[p.id].y + originals[p.id].thickness/2 <= bottom + 1e-6]
            above = [p for p in candidates if originals[p.id].y - originals[p.id].thickness/2 >= top - 1e-6]
            def unobstructed(candidate, side):
                old_support = originals[candidate.id]
                low, high = ((old_support.y + old_support.thickness/2, bottom) if side == 'below'
                             else (top, old_support.y - old_support.thickness/2))
                return not any(
                    p.id not in (identifier, candidate.id) and overlap_plan(part, p, 1e-6)
                    and originals[p.id].y + originals[p.id].thickness/2 > low + 1e-6
                    and originals[p.id].y - originals[p.id].thickness/2 < high - 1e-6
                    for p in parts)
            below = [p for p in below if unobstructed(p, 'below')]
            above = [p for p in above if unobstructed(p, 'above')]
            if below:
                support = max(below, key=lambda p: originals[p.id].y + originals[p.id].thickness/2)
                supports[identifier] = (support.id, 'below')
            elif above:
                support = min(above, key=lambda p: originals[p.id].y - originals[p.id].thickness/2)
                supports[identifier] = (support.id, 'above')

        # Resolve resized supports before their dependants. Two selected boards
        # may support each other; anchor the lower one's original bottom face.
        visiting, done = set(), set()
        def snap(identifier):
            if identifier in done:
                return
            if identifier in visiting:
                part, old = by_id[identifier], originals[identifier]
                part.y = old.y - old.thickness/2 + part.thickness/2
                return
            visiting.add(identifier)
            if identifier in supports:
                support_id, side = supports[identifier]
                if support_id in identifiers:
                    snap(support_id)
                part, support = by_id[identifier], by_id[support_id]
                part.y = (support.y + support.thickness/2 + part.thickness/2 if side == 'below'
                          else support.y - support.thickness/2 - part.thickness/2)
            visiting.remove(identifier)
            done.add(identifier)

        try:
            for identifier in identifiers:
                snap(identifier)
            for identifier in identifiers:
                part = by_id[identifier]
                for other in parts:
                    if (other.id != identifier and
                            abs(part.y - other.y) < (part.thickness + other.thickness)/2 - 1e-6 and
                            overlap_plan(part, other, 1e-6)):
                        raise ValueError('The height change would intersect another component.')
        except ValueError as exc:
            self.partsChanged.emit()
            self.geometryError.emit(str(exc))
            return False
        self.undo_stack.push(GroupEditCommand(self, parts, label='Change height'))
        return True

    def _resize_single_board(self, selected, updates):
        from src.geometry.alignment.board_resize import resize_board
        if any(value <= 0 for value in updates.values()):
            return False
        try:
            changed = resize_board(self._parts, selected, updates)
        except ValueError as exc:
            self.partsChanged.emit()
            self.geometryError.emit(str(exc))
            return False
        before = self._snapshot()
        by_id = {p.id: p for p in changed}
        for part in self._parts:
            if part.id in by_id:
                result = by_id[part.id]
                part.x, part.z = result.x, result.z
                part.length, part.width = result.length, result.width
        self._commit_resize(before)
        return True

    def adjacent_layers(self):
        """Find the closest layers above and below the selected layer (Y is up)."""
        selected = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        if not selected:
            return {}
        # A layer can contain objects at several heights (including after an
        # individual resize or an XML round trip). Its overall bounds must not
        # hide a nearby object on either side of the selection.
        others = [p for p in self._parts if p.visible and p.id != selected.id]
        result = {}
        for direction, sign in (('above', 1), ('below', -1)):
            candidates = [p for p in others if sign * (p.y - selected.y) > 1e-6]
            if candidates:
                nearest = min(candidates, key=lambda p: sign * (p.y - selected.y))
                result[direction] = [p for p in candidates
                                     if p.layer == nearest.layer and abs(p.y - nearest.y) < 1e-6]
        return result

    def align_custom_layer(self, side, direction=None):
        """Align a selected component's horizontal edge with an adjacent layer."""
        if side not in ('left', 'right', 'front', 'back'):
            return False
        selected = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        if not selected:
            self.geometryError.emit('Select an object to align.')
            return False
        references = self.adjacent_layers()
        if not references:
            self.geometryError.emit('There is no adjacent layer above or below the selected object.')
            return False
        if len(references) == 1:
            direction, reference = next(iter(references.items()))
        elif direction in references:
            reference = references[direction]
        else:
            self.geometryError.emit('Choose the layer above or below as the alignment reference.')
            return False
        if len(self.selectedIds) > 1:
            from src.geometry.planar import projected_size
            ids = set(self.selectedIds)
            parts = [replace(p) for p in self._parts]
            chosen = [p for p in parts if p.id in ids]
            axis, index = ('x', 0) if side in ('left', 'right') else ('z', 1)
            sign = -1 if side in ('left', 'front') else 1
            edge = min if sign < 0 else max
            def bound(p):
                return getattr(p, axis) + sign * projected_size(p.length, p.width, p.angle)[index] / 2
            delta = edge(map(bound, reference)) - edge(map(bound, chosen))
            for p in chosen:
                setattr(p, axis, getattr(p, axis) + delta)
            try:
                self._validate_group_geometry(parts)
            except ValueError as exc:
                self.geometryError.emit(str(exc))
                return False
            self.undo_stack.push(GroupEditCommand(self, parts, label='Align objects'))
            return True
        if selected.kind == 'block':
            panels = [p for p in reference if p.kind in ('board', 'crossboard', 'stringer')]
            if panels:
                def panel_distance(panel):
                    overlaps = []
                    distances = []
                    for axis, size in (('x', 'length'), ('z', 'width')):
                        separation = abs(getattr(panel, axis) - getattr(selected, axis))
                        reach = (getattr(panel, size) + getattr(selected, size)) / 2
                        distances.append(max(0.0, separation - reach))
                        overlaps.append(max(0.0, reach - separation))
                    return (sum(distance * distance for distance in distances),
                            -overlaps[0] * overlaps[1],
                            abs(panel.x - selected.x) + abs(panel.z - selected.z))
                reference = [min(panels, key=panel_distance)]
        axis, dimension = ('x', 'length') if side in ('left', 'right') else ('z', 'width')
        sign = -1 if side in ('left', 'front') else 1
        edge = min if sign == -1 else max
        reference_edge = edge(getattr(p, axis) + sign * getattr(p, dimension) / 2 for p in reference)
        target = reference_edge - sign * getattr(selected, dimension) / 2
        if abs(target - getattr(selected, axis)) < 1e-9:
            self.alignmentInfo.emit(f'The selected object is already aligned with the {side} edge of the {direction} layer.')
            return True
        moved = replace(selected, **{axis: target})
        others = [p for p in self._parts if p.id != selected.id]
        from src.geometry.alignment.automatic_alignment import _overlap
        if any(all(_overlap(moved, other, axis, size) > 1e-6 for axis, size in
                   (('x', 'length'), ('y', 'thickness'), ('z', 'width'))) for other in others):
            self.geometryError.emit('Cannot align the object because it would overlap another object.')
            return False
        scene = [moved] + others
        for board in scene:
            if not board.support_layer or (board.id != selected.id and
                                            not (selected.kind == 'block' and board.support_layer == selected.layer)):
                continue
            supports = [p for p in scene if p.layer == board.support_layer and p.kind == 'block']
            if not any(abs(block.y + block.thickness / 2 - board.y + board.thickness / 2) < 1e-6 and
                       all(_overlap(board, block, axis, size) + 1e-6 >= .25 * min(getattr(board, size), getattr(block, size))
                           for axis, size in (('x', 'length'), ('z', 'width'))) for block in supports):
                self.geometryError.emit('Cannot align the object without losing board support.')
                return False
        before = self._snapshot()
        setattr(selected, axis, target)
        self._commit_resize(before)
        return True

    @Slot(str, float, float, result=bool)
    def move_horizontal(self, identifier, x, z):
        part = next((p for p in self._parts if p.id == identifier), None)
        if part is None:
            return False
        before = self._snapshot()
        part.x, part.z = x, z
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._restore(before)
            self.geometryError.emit(str(exc))
            return False
        self._commit_resize(before)
        return True

    @Slot(str, float, float, result=bool)
    def transformSelected(self, tool, first, second):
        """Commit one viewport gesture as one undoable geometry operation."""
        if len(self.selectedIds) > 1:
            return self._group_transform(tool, first, second)
        selected = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        if selected is None:
            return False
        if tool == 'move':
            return self.move_horizontal(selected.id, selected.x + first, selected.z + second)
        if tool == 'resize':
            return self.resize(selected.id, max(1, selected.length + first),
                               max(1, selected.width + second), selected.thickness)
        if tool != 'rotate' or int(first) % 2 == 0:
            return False
        before = self._snapshot()
        selected.length, selected.width = selected.width, selected.length
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._restore(before)
            self.geometryError.emit(str(exc))
            return False
        nail_before = {n.id: (n.x, n.z, n.nx, n.nz) for n in self._nails if n.parent_id == selected.id}
        nail_after = {key: (z, -x, nz, -nx) for key, (x, z, nx, nz) in nail_before.items()}
        self.undo_stack.push(RotateComponentCommand(self, before, self._snapshot(), nail_before, nail_after))
        return True

<<<<<<< HEAD
=======
    def set_selected_orientation(self, orientation):
        from math import isfinite

        if len(self.selectedIds) != 1 or not isfinite(orientation):
            return False
        selected = next(p for p in self._parts if p.id == self._selected)
        # Older templates encode vertical boards with their long edge on local Z.
        offset = 90 if selected.width > selected.length else 0
        angle = (orientation - offset) % 360
        if abs(angle - selected.angle) < 1e-7:
            return True
        parts = [replace(p, angle=angle) if p.id == selected.id else p for p in self._parts]
        try:
            self._validate_group_geometry(parts)
        except ValueError as exc:
            self.geometryError.emit(str(exc))
            return False
        self.undo_stack.push(GroupEditCommand(self, parts, label='Rotate component'))
        return True

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    @Slot(str, result=str)
    def duplicate(self, identifier):
        part = next((p for p in self._parts if p.id == identifier), None)
        if not part:
            return ''
<<<<<<< HEAD
=======
        if part.cut_data:
            right = max(world_bounds(p)[0][1] for p in self._parts)
            left = world_bounds(part)[0][0]
            copy = replace(part, id=uuid4().hex, name=part.name + ' copy', x=part.x + right - left + 30)
            self.undo_stack.push(GroupEditCommand(self, self._parts + [copy], label='Duplicate object'))
            return copy.id
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        new = replace(part, id=uuid4().hex, name=part.name + ' copy', x=part.x + 30)
        before = self._snapshot()
        self._parts.append(new)
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._parts.remove(new)
            self._restore(before)
            self.geometryError.emit(str(exc))
            return ''
        self.undo_stack.clear()
        self.partsChanged.emit()
        return new.id

    @Slot(str)
    def remove(self, identifier):
        before = [replace(p) for p in self._parts]
        self._parts = [p for p in self._parts if p.id != identifier]
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._parts = before
            self.partsChanged.emit()
            self.geometryError.emit(str(exc))
            return
        self._nails = [n for n in self._nails if n.parent_id != identifier]
        self.undo_stack.clear()
        if self._selected == identifier:
            self.select('')
        self.partsChanged.emit()

    @Slot(str, bool)
    def setVisible(self, identifier, visible):
        part = next((p for p in self._parts if p.id == identifier), None)
        if part:
            part.visible = visible
            self._prune_selection()
            self.partsChanged.emit()

    @Property('QVariantMap', notify=selectedChanged)
    def selectedPart(self):
        part = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        return part.as_dict() if part else {}

    @Slot(result='QVariantMap')
    def nearestGap(self):
        """Return closest surface points to the nearest visible component of the same category."""
        from math import sqrt
        selected = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        if not selected:
            return {}
        def category(p):
            if p.name.startswith('Top board '): return 'top'
            if p.name.startswith('Bottom board '): return 'bottom'
            return p.kind
        candidates = [p for p in self._parts if p.id != selected.id and p.visible and category(p) == category(selected)]
        if not candidates:
            return {}
        def gap(part):
            start, end = [], []
            for position, size in (('x', 'length'), ('y', 'thickness'), ('z', 'width')):
                a, b = getattr(selected, position), getattr(part, position)
                ah, bh = getattr(selected, size)/2, getattr(part, size)/2
                if a + ah < b - bh:
                    start.append(a + ah); end.append(b - bh)
                elif b + bh < a - ah:
                    start.append(a - ah); end.append(b + bh)
                else:
                    overlap = (max(a-ah, b-bh) + min(a+ah, b+bh)) / 2
                    start.append(overlap); end.append(overlap)
            return sqrt(sum((a-b)**2 for a,b in zip(start,end))), start, end
        other = min(candidates, key=lambda p: gap(p)[0])
        distance, start, end = gap(other)
        return {'distance': distance, 'start': start, 'end': end, 'name': other.name}

    def add_custom_layer(self, length, width, height, block_count, orientation=0, layer_type='block',
<<<<<<< HEAD
                         placement='top', object_dimensions=None, *, object_height=None):
=======
                         placement='top', object_dimensions=None, *, object_height=None, target_id=None,
                         boundary_settings=None):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        import math
        from src.models.pallet import Component, custom_pallet
        from src.geometry.planar import rotate_parts
        from uuid import uuid4
        if object_height is not None and (not math.isfinite(object_height) or object_height <= 0):
            raise ValueError('Object height must be greater than zero.')
        if not math.isfinite(orientation):
            raise ValueError('Orientation must be a finite angle.')
<<<<<<< HEAD
=======
        if boundary_settings is not None:
            parts = self.plan_boundary_layer(length, width, height, block_count, orientation,
                                             layer_type=layer_type, placement=placement,
                                             object_dimensions=object_dimensions, object_height=object_height,
                                             target_id=target_id, boundary_settings=boundary_settings)
            self.undo_stack.push(AddLayerCommand(self, parts))
            return
        if target_id is not None:
            self._add_to_existing_layer(target_id, block_count, layer_type, object_dimensions,
                                        object_height, orientation)
            return
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        orientation %= 360
        custom_angle = orientation if orientation not in (0, 90) else 0
        orientation = 0 if custom_angle else orientation
        # Validate dimensions consistently with complete-pallet generation.
        generated = custom_pallet(length, width, height, block_count, orientation)
        if placement not in ('top', 'bottom'):
            raise ValueError('Unsupported layer placement.')
        layers = grouped_layers(self._parts)
        selected = next((p for p in self._parts if p.id == self._selected and p.visible), None)
        reference = next((layer for layer in layers if selected in layer), None)
        if reference is None and layers:
            reference = layers[-1] if placement == 'top' else layers[0]
        boards = [part for part in reference or () if part.kind in ('board', 'crossboard', 'stringer')]
        blocks_per_board = layer_type == 'block' and bool(boards)
        above_selected_blocks = (layer_type == 'top' and placement == 'top' and
                                 selected is not None and selected.kind == 'block')
        insert_index = len(layers) if placement == 'top' else 0
        if above_selected_blocks:
            insert_index = layers.index(reference) + 1
        lower_layers = layers[:insert_index]
        support_top = max((bounds(layer)[1] for layer in lower_layers), default=None)
        support = []
        if layer_type == 'top' and (selected is None or above_selected_blocks):
            for layer in reversed(lower_layers):
                support = [part for part in layer if part.kind == 'block' and
                           abs(part.y + part.thickness / 2 - support_top) < 1e-7]
                if support:
                    break
        if blocks_per_board:
            from src.geometry.positioning.layer_placement import place_blocks_on_boards

            block = next(part for part in generated if part.kind == 'block')
            block.angle = custom_angle
            if object_dimensions is not None:
                block.length, block.width = object_dimensions if orientation == 0 else object_dimensions[::-1]
            if min(block.length, block.width) <= 0:
                raise ValueError('Invalid object dimensions or layer type.')
            parts = [replace(block, id=uuid4().hex) for _ in range(block_count * len(boards))]
            place_blocks_on_boards(parts, boards, block_count)
        elif object_dimensions is not None:
            object_length, object_width = object_dimensions
            if object_length <= 0 or object_width <= 0 or layer_type not in ('block', 'top', 'stringer'):
                raise ValueError('Invalid object dimensions or layer type.')
            size_x, size_z = ((object_length, object_width) if orientation == 0
                              else (object_width, object_length))
            span_x, span_z = (length, width) if orientation == 0 else (width, length)
            center_x = center_z = 0.0
            if reference and selected is None:
                from src.geometry.alignment.automatic_alignment import layer_footprint

                (min_x, max_x), (min_z, max_z) = layer_footprint(self._parts)
                span_x, span_z = max_x - min_x, max_z - min_z
                center_x, center_z = (min_x + max_x) / 2, (min_z + max_z) / 2
            max_rows, max_cols = int(span_x // size_x), int(span_z // size_z)
            if support or selected is not None:
                # Support alignment and in-layer placement validate the actual geometry.
                max_rows = max_cols = block_count
            choices = [(rows, math.ceil(block_count / rows)) for rows in range(1, block_count + 1)
                       if rows <= max_rows and math.ceil(block_count / rows) <= max_cols]
            if not choices:
                raise ValueError('The requested objects do not fit within the panel dimensions. Reduce their size or count.')
            rows, cols = min(choices, key=lambda pair: abs(pair[0] / pair[1] - span_x / span_z))
            thickness = height - 3 * min(22.0, height / 6) if layer_type == 'block' else min(22.0, height / 6)
            kind = {'block': 'block', 'top': 'board', 'stringer': 'stringer'}[layer_type]
            parts = []
            for index in range(block_count):
                row, col = divmod(index, cols)
                x = 0 if rows == 1 else -span_x / 2 + size_x / 2 + row * (span_x - size_x) / (rows - 1)
                z = 0 if cols == 1 else -span_z / 2 + size_z / 2 + col * (span_z - size_z) / (cols - 1)
                parts.append(Component(uuid4().hex, '', kind, size_x, size_z, thickness,
                                       center_x + x, thickness / 2, center_z + z))
        elif layer_type == 'block':
            parts = [part for part in generated if part.layer == 'blocks']
        elif layer_type in ('top', 'stringer'):
            thickness = min(22.0, height / 6)
            board_width = min(145.0, width * 0.9 / block_count)
            parts = []
            for index in range(block_count):
                z = 0 if block_count == 1 else -width/2 + board_width/2 + index*(width-board_width)/(block_count-1)
                x, board_length, board_depth = 0, length, board_width
                if orientation == 90:
                    x, z, board_length, board_depth = -z, x, board_depth, board_length
                parts.append(Component(uuid4().hex, '', 'board' if layer_type == 'top' else 'stringer',
                                       board_length, board_depth, thickness, x, thickness/2, z))
        else:
            raise ValueError('Unsupported layer type.')
        in_existing_layer = selected is not None and not blocks_per_board and not above_selected_blocks
        if custom_angle and not blocks_per_board:
            if in_existing_layer:
                for part in parts:
                    part.angle = custom_angle
            else:
                from src.geometry.alignment.automatic_alignment import layer_footprint

                (min_x, max_x), (min_z, max_z) = layer_footprint(parts)
                rotate_parts(parts, custom_angle, (min_x + max_x) / 2, (min_z + max_z) / 2)
        if object_height is not None:
            for part in parts:
                part.y += (object_height - part.thickness) / 2
                part.thickness = object_height
        base = min((part.y - part.thickness / 2 for part in self._parts), default=0.0)
        bottom = min(part.y - part.thickness / 2 for part in parts)
        layer_height = max(part.y + part.thickness / 2 for part in parts) - bottom
        custom_group = uuid4().hex
        if in_existing_layer:
            from src.geometry.positioning.layer_placement import place_in_layer, seed_parallel_boards
            from src.geometry.alignment.automatic_alignment import auto_align_layer_objects, layer_footprint
            selected_layer = next(layer for layer in layers if selected in layer)
            footprint = layer_footprint(selected_layer)
            aligned = [replace(part) for part in selected_layer]
            if any(part.angle for part in selected_layer + parts):
                place_in_layer(parts, selected_layer, self._parts, footprint=footprint)
            else:
                if layer_type != 'top' or not seed_parallel_boards(parts, selected_layer, footprint):
                    place_in_layer(parts, selected_layer, self._parts)
                auto_align_layer_objects(aligned + parts, footprint,
                                         [p for p in self._parts if p.layer != selected.layer])
            layer_id = selected.layer
            prefix = {'top': 'Top board ', 'block': 'Block ', 'stringer': 'Stringer '}[layer_type]
            next_number = sum(part.name.startswith(prefix) for part in self._parts) + 1
            for index, part in enumerate(parts):
                part.layer = layer_id
                part.name = f'{prefix}{next_number + index}'
                part.custom_group = custom_group
                part.reference_layer = selected.layer
            positions = {part.id: (part.x, part.z) for part in aligned}
            self.undo_stack.push(AddLayerCommand(self, parts, aligned_positions=positions))
            return
        target_bottom = support_top if insert_index else base
        if blocks_per_board:
            insert_index = layers.index(reference) + (placement == 'top')
            target_bottom = bounds(reference)[1 if placement == 'top' else 0]
        shifted = [part for layer in layers[insert_index:] for part in layer]
        shifted_ids = {part.id for part in shifted}
        lower_ids = {part.layer for layer in layers[:insert_index] for part in layer}
        detached_ids = {part.id for part in shifted if part.support_layer in lower_ids}
        layer_id = 'custom-' + uuid4().hex
        reference_layer = support[0].layer if support else reference[0].layer if reference else ''
        prefix = {'top': 'Top board ', 'block': 'Block ', 'stringer': 'Stringer '}[layer_type]
        next_number = sum(part.name.startswith(prefix) for part in self._parts) + 1
        for index, part in enumerate(parts):
            part.y += target_bottom - bottom
            part.layer = layer_id
            part.name = f'{prefix}{next_number + index}'
            part.custom_group = custom_group
            part.reference_layer = reference_layer
        if support:
            for part in parts:
                part.support_layer = support[0].layer
                part.support_orientation = custom_angle or orientation
            try:
                realign_supported_layers(support + parts)
            except ValueError:
                if object_dimensions is not None:
                    raise
                # Choose the widest practical board that fits the actual supports.
                cross_dimension = 'width' if orientation == 0 else 'length'
                original_width = getattr(parts[0], cross_dimension)
                minimum_width = min(40.0, original_width)
                for part in parts:
                    setattr(part, cross_dimension, minimum_width)
                realign_supported_layers(support + parts)
                best = minimum_width
                low, high = minimum_width, original_width
                for _ in range(20):
                    candidate = (low + high) / 2
                    for part in parts:
                        setattr(part, cross_dimension, candidate)
                    try:
                        realign_supported_layers(support + parts)
                        best = candidate
                        low = candidate
                    except ValueError:
                        high = candidate
                for part in parts:
                    setattr(part, cross_dimension, best)
                realign_supported_layers(support + parts)
        self.undo_stack.push(AddLayerCommand(self, parts, shifted_ids, layer_height, detached_ids))

<<<<<<< HEAD
=======
    def plan_boundary_layer(self, length, width, _height, count, orientation, *, layer_type, placement,
                            object_dimensions, object_height, target_id, boundary_settings):
        from math import isfinite
        from src.geometry.alignment.automatic_alignment import layer_footprint
        from src.geometry.planar import overlap_plan
        from src.geometry.positioning.layer_placement import boundary_layout
        from src.models.pallet import Component

        kinds = {'top': ('board', 'Board'), 'block': ('block', 'Block'), 'stringer': ('stringer', 'Stringer')}
        if (layer_type not in kinds or not 1 <= count <= 30 or not isfinite(orientation)
                or object_dimensions is None or object_height is None
                or not all(isfinite(value) and value > 0 for value in (*object_dimensions, object_height))):
            raise ValueError('Invalid object dimensions or layer type.')
        if placement not in ('top', 'bottom'):
            raise ValueError('Unsupported layer placement.')
        reference = self.current_layer_members(target_id if target_id is not None else self.selectedId)
        if target_id is not None and not reference:
            raise ValueError('Select an object in the layer you want to add to.')
        if not reference and self._parts:
            layers = grouped_layers(self._parts)
            reference = layers[-1 if placement == 'top' else 0]
        footprint = layer_footprint(reference) if reference else ((-length / 2, length / 2), (-width / 2, width / 2))
        bottom, top = bounds(reference) if reference else (0, 0)
        offsets, distribution, gaps = boundary_settings
        supports = reference
        if target_id is not None:
            supports = [p for p in self._parts if abs(p.y + p.thickness / 2 - bottom) < 1e-6]
        positions = boundary_layout(object_dimensions, orientation, count, footprint, offsets,
                                    distribution, gaps, supports)
        kind, prefix = kinds[layer_type]
        layer_id = 'custom-' + uuid4().hex
        ref_id = reference[0].layer if reference else ''
        group = uuid4().hex
        existing_names = {p.name for p in self._parts}
        parts = []
        number = 1
        for x, z in positions:
            while f'{prefix} {number}' in existing_names:
                number += 1
            parts.append(Component(uuid4().hex, f'{prefix} {number}', kind, *object_dimensions, object_height,
                                   x, 0, z, layer=layer_id, angle=orientation % 360,
                                   custom_group=group, reference_layer=ref_id))
            number += 1

        def fits(base):
            for part in parts:
                part.y = base + object_height / 2
                if any(abs(part.y - other.y) < (object_height + other.thickness) / 2 - 1e-6
                       and overlap_plan(part, other, 1e-6) for other in self._parts):
                    return False
            return True

        if target_id is not None and reference and object_height <= top - bottom + 1e-6 and fits(bottom):
            for part in parts:
                part.layer = ref_id
        else:
            if target_id is not None and distribution == 'supports':
                above_positions = boundary_layout(object_dimensions, orientation, count, footprint, offsets,
                                                  distribution, gaps, reference)
                for part, (x, z) in zip(parts, above_positions):
                    part.x, part.z = x, z
            base = bottom - object_height if placement == 'bottom' and reference and target_id is None else top
            if not fits(base):
                raise ValueError('The proposed layer overlaps existing objects at that elevation.')
        return parts

    def _add_to_existing_layer(self, target_id, count, layer_type, dimensions, thickness, orientation):
        from math import isfinite
        from src.geometry.alignment.automatic_alignment import layer_footprint
        from src.geometry.planar import rotate_parts
        from src.geometry.positioning.layer_placement import LayerSpaceError, place_above_layer, place_in_layer
        from src.models.pallet import Component

        members = self.current_layer_members(target_id)
        if not members:
            raise ValueError('Select an object in the layer you want to add to.')
        if (layer_type not in ('top', 'block', 'stringer') or not 1 <= count <= 30
                or dimensions is None or thickness is None
                or not all(isfinite(size) and size > 0 for size in (*dimensions, thickness))):
            raise ValueError('Invalid object dimensions or layer type.')

        anchor = next(p for p in members if p.id == target_id)
        kind, prefix = {'top': ('board', 'Board'), 'block': ('block', 'Block'),
                        'stringer': ('stringer', 'Stringer')}[layer_type]
        if kind == 'board':
            prefix = {'top': 'Top board', 'bottom': 'Bottom board'}.get(anchor.layer, prefix)
        used_names = {p.name for p in self._parts}
        parts = []
        number = 1
        for _ in range(count):
            while f'{prefix} {number}' in used_names:
                number += 1
            parts.append(Component(uuid4().hex, f'{prefix} {number}', kind, *dimensions, thickness,
                                   0, 0, 0, layer=anchor.layer, angle=orientation % 360))
            number += 1

        # Work in the layer's orientation so its footprint follows angled decks.
        frame = anchor.angle if all(abs((p.angle - anchor.angle + 90) % 180 - 90) < 1e-6
                                    for p in members) else 0
        scene = [replace(p) for p in self._parts] if frame else self._parts
        if frame:
            rotate_parts(scene, -frame)
            rotate_parts(parts, -frame)
        member_ids = {p.id for p in members}
        layer = [p for p in scene if p.id in member_ids]
        footprint = layer_footprint(layer)
        plane = anchor.y - anchor.thickness / 2
        supports = []
        for part in scene:
            if part.id in member_ids or abs(part.y + part.thickness / 2 - plane) >= 1e-6:
                continue
            if all(min(high, end) > max(low, start)
                   for (low, high), (start, end) in zip(footprint, layer_footprint([part]))):
                supports.append(part)
        shifted_ids, detached_ids = set(), set()
        try:
            place_in_layer(parts, layer, scene, footprint=footprint, supporting_plane=plane, supports=supports)
        except LayerSpaceError:
            elevation = bounds(layer)[1]
            place_above_layer(parts, footprint, elevation)
            layer_id = 'custom-' + uuid4().hex
            for part in parts:
                part.layer = layer_id
                part.reference_layer = anchor.layer
            shifted_ids = {p.id for p in scene if p.y - p.thickness / 2 >= elevation - 1e-6}
            lower_layers = {p.layer for p in scene if p.id not in shifted_ids}
            detached_ids = {p.id for p in scene if p.id in shifted_ids and p.support_layer in lower_layers}
        if frame:
            rotate_parts(parts, frame)
        if shifted_ids or parts[0].layer != anchor.layer:
            shifted_scene = [replace(p, y=p.y + thickness) if p.id in shifted_ids else p for p in self._parts]
            self._validate_group_geometry(shifted_scene + parts)
        self.undo_stack.push(AddLayerCommand(self, parts, shifted_ids, thickness, detached_ids))

>>>>>>> 033156a (Update nail placement settings and improve UI design)
    def generate_custom(self, length, width, height, block_count, orientation=0):
        from src.models.pallet import custom_pallet
        parts = custom_pallet(length, width, height, block_count, orientation)
        self._parts = parts
        self._nails = []
        self.template_id = ''
        self.undo_stack.clear()
        if self._selected:
            self._selected = ''
            self.selectedChanged.emit()
        self.partsChanged.emit()

    def resize_pallet(self, length, width, height):
        if not self._parts or min(length, width, height) <= 0:
            return False
        before = self._snapshot()
        bounds = [(min(getattr(p, pos) - getattr(p, dim) / 2 for p in self._parts),
                   max(getattr(p, pos) + getattr(p, dim) / 2 for p in self._parts))
                  for pos, dim in (('x', 'length'), ('z', 'width'), ('y', 'thickness'))]
        for (position, dimension), (low, high), target in zip(
                (('x', 'length'), ('z', 'width'), ('y', 'thickness')),
                bounds, (length, width, height)):
            if high <= low:
                continue
            factor = target / (high - low)
            for part in self._parts:
                setattr(part, position, low + (getattr(part, position) - low) * factor)
                setattr(part, dimension, getattr(part, dimension) * factor)
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._restore(before)
            self.geometryError.emit(str(exc))
            return False
        self._commit_resize(before)
        return True

<<<<<<< HEAD
    def editable_layer_members(self):
        selected = next((part for part in self._parts if part.id == self._selected and part.visible), None)
=======
    def editable_layer_members(self, identifier=None):
        identifier = self._selected if identifier is None else identifier
        selected = next((part for part in self._parts if part.id == identifier and part.visible), None)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        if selected is None or selected.kind not in ('board', 'crossboard', 'block'):
            return []
        return [part for part in self._parts
                if part.visible and part.layer == selected.layer and part.kind == selected.kind
                and abs(part.y - selected.y) < 1e-6
                and abs((part.angle - selected.angle + 90) % 180 - 90) < 1e-6]

    def block_reference_boards(self, blocks):
        """Find the boards used for a block layer, including older pallet layouts."""
        if not blocks or blocks[0].kind != 'block':
            return []
        bottom, top = bounds(blocks)
        reference = next((part.reference_layer for part in blocks
                          if part.reference_layer and part.reference_layer != part.layer), '')
        adjacent = []
        for layer in grouped_layers(self._parts):
            for below in (True, False):
                boards = [part for part in layer
                          if part.visible and part.kind in ('board', 'crossboard', 'stringer')
                          and (abs(part.y + part.thickness / 2 - bottom) < 1e-6 if below
                               else abs(part.y - part.thickness / 2 - top) < 1e-6)]
                if boards:
                    adjacent.append((layer[0].layer == reference, below, boards))
        if adjacent:
            return max(adjacent, key=lambda candidate: (candidate[0], candidate[1]))[2]
        return []

    def layer_edit_count(self, members):
        boards = self.block_reference_boards(members)
        count = max(1, round(len(members) / len(boards))) if boards else len(members)
        return count, bool(boards)

    def edit_layer_count(self, count):
        from src.geometry.alignment.automatic_alignment import _overlap, layer_footprint
        from src.geometry.positioning.layer_placement import distribute_layer_members, place_blocks_on_boards
        from src.geometry.planar import overlap_plan, rotate_xz

        members = self.editable_layer_members()
        if not members or count < 1:
            raise ValueError('Select a board or block and enter a positive count.')
        boards = self.block_reference_boards(members)
        total = count * len(boards) if boards else count
        if total == len(members):
            return
        selected = next(part for part in members if part.id == self._selected)
        kept = sorted(members, key=lambda part: part.id != selected.id)[:total]
        copies = [replace(part) for part in kept]
        names = {part.name for part in self._parts}
        for _ in range(len(copies), total):
            number = 1
            prefix = selected.name.rstrip('0123456789').rstrip()
            while f'{prefix} {number}' in names:
                number += 1
            name = f'{prefix} {number}'
            names.add(name)
            copies.append(replace(selected, id=uuid4().hex, name=name))

        layer_id = selected.layer
        member_ids = {part.id for part in members}
        remaining = [replace(part) for part in self._parts if part.id not in member_ids]
        footprint = layer_footprint(members if len(members) > 1 else self._parts)
        if boards:
            place_blocks_on_boards(copies, boards, count)
            for part in copies:
                part.reference_layer = boards[0].layer
        elif not selected.support_layer:
            angle = selected.angle
            if angle and all(part.angle == angle for part in members):
                def in_frame(part):
                    x, z = rotate_xz(part.x, part.z, -angle)
                    return replace(part, x=x, z=z, angle=0)

                local = [in_frame(part) for part in copies]
                limits = members if len(members) > 1 else self._parts
                local_footprint = layer_footprint([in_frame(part) for part in limits])
                distribute_layer_members(local, in_frame(selected), local_footprint)
                for part, local_part in zip(copies, local):
                    part.x, part.z = rotate_xz(local_part.x, local_part.z, angle)
            else:
                distribute_layer_members(copies, selected, footprint)
        linked = [part for part in remaining if part.support_layer == layer_id]
        support = [part for part in remaining if selected.support_layer and part.layer == selected.support_layer]
        realign_supported_layers(copies + linked + support)
        updated = remaining + copies
        changed = copies + linked
        for part in changed:
            if any(other is not part and _overlap(part, other, 'y', 'thickness') > 1e-6
                   and overlap_plan(part, other, 1e-6) for other in updated):
                raise ValueError('The requested count does not fit without overlapping other objects.')
        self.undo_stack.push(EditLayerCountCommand(self, updated))

    def set_component_count(self, category, count):
        prefixes = {'top': 'Top board ', 'bottom': 'Bottom board ', 'block': 'Block '}
        prefix = prefixes[category]
        matches = [p for p in self._parts if p.name.startswith(prefix)]
        count = max(0, count)
        if len(matches) == count:
            return
        old_parts = [replace(p) for p in self._parts]
        old_selected = self._selected
        if len(matches) > count:
            removed = {p.id for p in matches[count:]}
            self._parts = [p for p in self._parts if p.id not in removed]
            if self._selected in removed:
                self.select('')
            matches = matches[:count]
        else:
            template = matches[0] if matches else next(p for p in default_pallet() if p.name.startswith(prefix))
            while len(matches) < count:
                part = replace(template, id=uuid4().hex, name=f'{prefix}{len(matches)+1}')
                self._parts.append(part)
                matches.append(part)
        # Spread deck boards across the existing footprint; arrange blocks in rows of three.
        all_parts = self._parts
        low = min(p.z - p.width / 2 for p in all_parts)
        high = max(p.z + p.width / 2 for p in all_parts)
        if category != 'block':
            for i, part in enumerate(matches):
                part.z = (low + high) / 2 if count == 1 else low + part.width / 2 + i * max(0, high - low - part.width) / (count - 1)
        else:
            xmin = min(p.x - p.length / 2 for p in all_parts)
            xmax = max(p.x + p.length / 2 for p in all_parts)
            rows = (count + 2) // 3
            for i, part in enumerate(matches):
                part.x = (xmin + xmax) / 2 if rows == 1 else xmin + part.length / 2 + (i // 3) * max(0, xmax - xmin - part.length) / (rows - 1)
                part.z = low + part.width / 2 + (i % 3) * max(0, high - low - part.width) / 2
        try:
            realign_supported_layers(self._parts)
        except ValueError as exc:
            self._parts = old_parts
            self._selected = old_selected
            self.selectedChanged.emit()
            self.partsChanged.emit()
            self.geometryError.emit(str(exc))
            return
        self.undo_stack.clear()
        self.partsChanged.emit()
