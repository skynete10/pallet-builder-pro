"""Ray-based, non-destructive placement of a board on the pallet scene."""

from dataclasses import dataclass, replace
from itertools import product
from math import hypot

from src.geometry.planar import overlap_plan, projected_size, rotate_xz
from src.geometry.cutting import (collision as cut_collision, contact_area as cut_contact_area, dimensions,
                                  local_bounds, plan_features, support_heights, vertical_bounds, world_bounds)
from src.models.pallet import Component

EPSILON = 1e-5
RESIZE_HANDLES = {'resize-left': (0, -1), 'resize-right': (0, 1),
                  'resize-front': (1, -1), 'resize-back': (1, 1)}


@dataclass(frozen=True)
class Bounds:
    left: float
    right: float
    front: float
    back: float

    @classmethod
    def of(cls, part):
        if part.cut_data:
            (left, right), _, (front, back) = world_bounds(part)
            return cls(left, right, front, back)
        length, width = projected_size(part.length, part.width, part.angle)
        return cls(part.x - length / 2, part.x + length / 2,
                   part.z - width / 2, part.z + width / 2)

    def adjusted(self, offsets):
        left, right, front, back = offsets
        return Bounds(self.left - left, self.right + right, self.front - front, self.back + back)

    def distance(self, x, z):
        return hypot(max(self.left - x, x - self.right, 0), max(self.front - z, z - self.back, 0))

    def overlaps(self, other):
        return (min(self.right, other.right) - max(self.left, other.left) > EPSILON
                and min(self.back, other.back) - max(self.front, other.front) > EPSILON)


@dataclass(frozen=True)
class Surface:
    base: float
    bounds: Bounds
    layer: str | None
    reference: str
    priority: float


@dataclass(frozen=True)
class Placement:
    board: Component
    surface: Surface
    status: str
    reason: str
    support_ids: tuple = ()
    snapped_axes: tuple = ()
    objects: tuple = ()

    @property
    def valid(self):
        return self.status != 'invalid'


def _footprint(parts, extents):
    boxes = [extents[part.id] for part in parts]
    return Bounds(min(box.left for box in boxes), max(box.right for box in boxes),
                  min(box.front for box in boxes), max(box.back for box in boxes))


def _plan_corners(part):
    for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        dx, dz = rotate_xz(x * part.length / 2, z * part.width / 2, part.angle)
        yield part.x + dx, part.z + dz


def _contact_area(board, support):
    """Clip the support rectangle against the board's local footprint."""
    if board.cut_data or support.cut_data:
        return cut_contact_area(board, support)
    polygon = [rotate_xz(x - board.x, z - board.z, -board.angle) for x, z in _plan_corners(support)]
    for axis, limit in ((0, board.length / 2), (1, board.width / 2)):
        for sign in (-1, 1):
            if not polygon:
                return 0.0
            clipped = []
            previous = polygon[-1]
            for point in polygon:
                before = sign * previous[axis] <= limit
                inside = sign * point[axis] <= limit
                if before != inside:
                    fraction = (sign * limit - previous[axis]) / (point[axis] - previous[axis])
                    clipped.append(tuple(a + fraction * (b - a) for a, b in zip(previous, point)))
                if inside:
                    clipped.append(point)
                previous = point
            polygon = clipped
    return abs(sum(x1 * z2 - x2 * z1 for (x1, z1), (x2, z2)
                   in zip(polygon, polygon[1:] + polygon[:1]))) / 2


def _has_contact(upper, lower):
    if upper.cut_data or lower.cut_data:
        return Bounds.of(upper).overlaps(Bounds.of(lower)) and _contact_area(upper, lower) > EPSILON
    return overlap_plan(upper, lower, EPSILON)


class SmartPlacementEngine:
    def __init__(self, parts, *, floor=None):
        self.parts = tuple(parts)
        self.by_id = {part.id: part for part in self.parts if part.visible}
        self.extents = {part.id: Bounds.of(part) for part in self.parts}
        heights = {part.id: vertical_bounds(part) for part in self.parts}
        self.bottoms = {key: value[0] for key, value in heights.items()}
        self.tops = {key: value[1] for key, value in heights.items()}
        self.support_levels = {part.id: support_heights(part) for part in self.parts}
        self.floor = min(self.bottoms.values(), default=0) if floor is None else floor
        self.ceiling = max(self.tops.values(), default=self.floor)
        layers = {}
        for p in self.parts:
            layers.setdefault((p.layer, round(self.bottoms[p.id], 5)), []).append(p)
        self.layers = tuple((members, self.bottoms[members[0].id], _footprint(members, self.extents))
                            for members in layers.values())

    @staticmethod
    def ray_plane(origin, direction, elevation, hit_point=None):
        if hit_point is not None and abs(direction[1]) < 0.05:
            return hit_point[0], hit_point[2]
        if abs(direction[1]) < 1e-9:
            return None
        distance = (elevation - origin[1]) / direction[1]
        if distance < 0:
            return None
        return origin[0] + direction[0] * distance, origin[2] + direction[2] * distance

    def surfaces(self, origin, direction, hit_id, hit_point, target_id, offsets, tolerance):
        """Find existing layers and plausible support faces along the picking ray."""
        hit = self.by_id.get(hit_id)
        scene_height = max(1, self.ceiling - self.floor)
        near_face = min(abs(self.floor - origin[1]), abs(self.ceiling - origin[1]))
        hovered_elevations = next(((base, max(self.tops[p.id] for p in members))
                                   for members, base, _ in self.layers if hit in members), None)
        groups = []
        for members, base, footprint in self.layers:
            target = target_id and any(part.id == target_id for part in members)
            if target_id and not target:
                continue
            hovered = hit in members if hit is not None else False
            adjusted = footprint.adjusted(offsets)
            if adjusted.left >= adjusted.right or adjusted.front >= adjusted.back:
                continue
            top_levels = sorted({level for p in members for level in self.support_levels[p.id]}, reverse=True)
            if hovered:
                face = hit_point[1] if hit_point is not None and hit.cut_data else self.tops[hit.id]
                top_levels.sort(key=lambda level: abs(level - face))
            for index, elevation in enumerate([base] if target_id else [base, *top_levels]):
                if (not hovered and not target and hovered_elevations is not None
                        and not hovered_elevations[0] - tolerance <= elevation <= hovered_elevations[1] + tolerance):
                    continue
                point = self.ray_plane(origin, direction, elevation, hit_point)
                if point is None:
                    continue
                proximity = adjusted.distance(*point)
                if proximity > tolerance and not hovered and not target:
                    continue
                layer = members[0].layer if index == 0 else None
                priority = (0 if hovered or target else 2) + (0 if layer is not None else 1 + index / 10)
                if hit is None:
                    priority += max(0, abs(elevation - origin[1]) - near_face) / scene_height * 0.5
                groups.append((priority + proximity / max(1, tolerance),
                               Surface(elevation, adjusted, layer, members[0].layer, priority)))
        groups.sort(key=lambda pair: pair[0])
        return [surface for _, surface in groups[:8]]

    def obstacles(self, surface, thickness):
        return [p for p in self.parts if self.bottoms[p.id] < surface.base + thickness - EPSILON
                and self.tops[p.id] > surface.base + EPSILON]

    def supports(self, surface):
        return [p for p in self.parts if any(abs(level - surface.base) <= EPSILON for level in self.support_levels[p.id])]

    @staticmethod
    def _axis_targets(cursor, values, tolerance):
        nearby = sorted({round(value, 6) for value in values if abs(value - cursor) <= tolerance},
                        key=lambda value: (abs(value - cursor), value))[:5]
        return [cursor, *[value for value in nearby if abs(value - cursor) > EPSILON]]

    def candidate_positions(self, point, board, surface, neighbors, supports, tolerance):
        x, z = point
        if tolerance <= 0:
            return {(x, z): ()}
        length, width = projected_size(board.length, board.width, board.angle)
        b = surface.bounds
        xs = [b.left + length / 2, b.right - length / 2, (b.left + b.right) / 2]
        zs = [b.front + width / 2, b.back - width / 2, (b.front + b.back) / 2]
        for part in neighbors:
            box = self.extents[part.id]
            xs.extend((box.left - length / 2, box.right + length / 2))
            zs.extend((box.front - width / 2, box.back + width / 2))
            if part.cut_data:
                for dx, dz in plan_features(part.cut_data, dimensions(part), part.angle):
                    px, pz = part.x + dx, part.z + dz
                    if abs(pz - z) <= width / 2 + tolerance:
                        xs.extend((px - length / 2, px + length / 2))
                    if abs(px - x) <= length / 2 + tolerance:
                        zs.extend((pz - width / 2, pz + width / 2))
        xs.extend(part.x for part in supports)
        zs.extend(part.z for part in supports)

        def gap_centers(intervals, size):
            edge = None
            for low, high in sorted(intervals):
                if edge is not None and low - edge >= size - EPSILON:
                    yield (edge + low) / 2
                edge = high if edge is None else max(edge, high)

        boxes = [self.extents[p.id] for p in neighbors]
        xs.extend(gap_centers(((box.left, box.right) for box in boxes
                               if box.front < z + width / 2 and box.back > z - width / 2), length))
        zs.extend(gap_centers(((box.front, box.back) for box in boxes
                               if box.left < x + length / 2 and box.right > x - length / 2), width))

        def candidates(px, pz, x_targets, z_targets, angle):
            result = {}
            for cx, cz in product(self._axis_targets(px, x_targets, tolerance), self._axis_targets(pz, z_targets, tolerance)):
                if hypot(cx - px, cz - pz) <= tolerance + EPSILON:
                    world_x, world_z = rotate_xz(cx, cz, angle)
                    axes = tuple(axis for axis, value, targets in (('x', cx, x_targets), ('z', cz, z_targets))
                                 if any(abs(value - target) <= EPSILON for target in targets))
                    result[world_x, world_z] = axes
            return result

        result = candidates(x, z, xs, zs, 0)
        if abs(board.angle % 90) > EPSILON:
            lx, lz = rotate_xz(x, z, -board.angle)
            local_x, local_z = [], []
            for part in neighbors + supports:
                px, pz = rotate_xz(part.x, part.z, -board.angle)
                if part in supports:
                    local_x.append(px)
                    local_z.append(pz)
                else:
                    pl, pw = projected_size(part.length, part.width, part.angle - board.angle)
                    local_x.extend((px - (pl + board.length) / 2, px + (pl + board.length) / 2))
                    local_z.extend((pz - (pw + board.width) / 2, pz + (pw + board.width) / 2))
            for key, axes in candidates(lx, lz, local_x, local_z, board.angle).items():
                if axes:
                    result.setdefault(key, ('rotated',))
        return result

    def evaluate(self, board, surface, obstacles, supports, axes=(), *, allow_floor_outside=False):
        box = Bounds.of(board)
        if any(box.overlaps(self.extents[p.id]) and
               (cut_collision(board, p) if board.cut_data or p.cut_data else overlap_plan(board, p, EPSILON))
               for p in obstacles):
            return Placement(board, surface, 'invalid', 'Board overlaps an existing object.')
        ground = abs(surface.base - self.floor) <= EPSILON
        support_bounds = {p.id: self.extents.get(p.id) or Bounds.of(p) for p in supports}
        contacts = [(p, _contact_area(board, p)) for p in supports
                    if box.overlaps(support_bounds[p.id]) and (board.cut_data or p.cut_data or overlap_plan(board, p, EPSILON))]
        contacts = [(p, area) for p, area in contacts if area > EPSILON]
        if not contacts and not ground:
            return Placement(board, surface, 'invalid', 'No supporting surface at this position.')
        if ground and self.parts and not allow_floor_outside and not box.overlaps(surface.bounds):
            return Placement(board, surface, 'invalid', 'Position is outside the pallet boundary.')

        coverage = sum(area for _, area in contacts) / (board.length * board.width)
        stable = ground or (coverage >= 0.15 and
                             _footprint([p for p, _ in contacts], support_bounds).distance(board.x, board.z) <= EPSILON)
        outside = (box.left < surface.bounds.left - EPSILON or box.right > surface.bounds.right + EPSILON
                   or box.front < surface.bounds.front - EPSILON or box.back > surface.bounds.back + EPSILON)
        reason = ('Limited support' if not stable else 'Overhang beyond reference' if outside else
                  'Aligned and supported' if axes else 'Supported, free position')
        return Placement(board, surface, 'valid' if stable and axes and not outside else 'warning', reason,
                         tuple(p.id for p, _ in contacts), snapped_axes=axes)

    def nearest_gaps(self, placement):
        box = Bounds.of(placement.board)
        distances = {}
        neighbors = self.obstacles(placement.surface, placement.board.thickness)
        for part in neighbors:
            other = self.extents[part.id]
            for side, distance, aligned in (
                    ('Left', box.left - other.right, min(box.back, other.back) > max(box.front, other.front)),
                    ('Right', other.left - box.right, min(box.back, other.back) > max(box.front, other.front)),
                    ('Front', box.front - other.back, min(box.right, other.right) > max(box.left, other.left)),
                    ('Back', other.front - box.back, min(box.right, other.right) > max(box.left, other.left))):
                if aligned and distance >= -EPSILON:
                    distances[side] = min(distances.get(side, float('inf')), max(0, distance))
        if not distances and neighbors:
            def vertex_distance(vertices, edges):
                distance = float('inf')
                for (ax, az), (bx, bz) in zip(edges, edges[1:] + edges[:1]):
                    dx, dz = bx - ax, bz - az
                    for x, z in vertices:
                        t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
                        distance = min(distance, hypot(x - ax - t * dx, z - az - t * dz))
                return distance

            vertices = list(_plan_corners(placement.board))
            nearest = float('inf')
            for part in neighbors:
                other = list(_plan_corners(part))
                nearest = min(nearest, vertex_distance(vertices, other), vertex_distance(other, vertices))
            distances['Nearest'] = nearest
        return tuple(distances.items())

    def solve(self, origin, direction, dimensions, angle, *, hit_id='', hit_point=None, target_id=None,
              offsets=(0, 0, 0, 0), tolerance=45, snap=True):
        template = Component('', '', 'board', *dimensions, 0, 0, 0, angle=angle)
        length, width = projected_size(template.length, template.width, angle)
        if not self.parts:
            point = self.ray_plane(origin, direction, self.floor)
            if point is None:
                return []
            template.x, template.z = point
            template.y = template.thickness / 2
            surface = Surface(self.floor, Bounds.of(template), None, '', 0)
            return [self.evaluate(template, surface, [], [])]
        surfaces = self.surfaces(origin, direction, hit_id, hit_point, target_id, offsets, tolerance)
        if not surfaces:
            point = self.ray_plane(origin, direction, self.floor, hit_point)
            if point is None:
                return []
            template.x, template.z = point
            template.y = self.floor + template.thickness / 2
            surface = Surface(self.floor, Bounds.of(template), None, '', 0)
            return [Placement(template, surface, 'invalid', 'No pallet layer under the cursor.')]

        valid, invalid = [], []
        for surface in surfaces:
            point = self.ray_plane(origin, direction, surface.base, hit_point)
            obstacles = self.obstacles(surface, template.thickness)
            supports = self.supports(surface)
            radius = hypot(length, width) / 2 + tolerance
            nearby = [p for p in obstacles if self.extents[p.id].distance(*point) <= radius]
            contacts = [p for p in supports if self.extents[p.id].distance(*point) <= radius]
            for (x, z), axes in self.candidate_positions(point, template, surface, nearby, contacts,
                                                         tolerance if snap else 0).items():
                board = Component('', '', 'board', *dimensions, x, surface.base + template.thickness / 2,
                                  z, angle=angle)
                placement = self.evaluate(board, surface, nearby, contacts, axes)
                movement = hypot(x - point[0], z - point[1])
                score = movement / max(1, tolerance) + surface.priority * 0.9
                score += 1.3 if placement.status == 'warning' else 0
                score -= 0.15 * len(axes)
                if placement.valid:
                    valid.append((score, placement))
                elif movement <= EPSILON:
                    invalid.append((score, placement))
        ranked = sorted(valid or invalid, key=lambda pair: pair[0])
        unique = {}
        for _, placement in ranked:
            board = placement.board
            key = (round(board.x, 3), round(board.y, 3), round(board.z, 3))
            unique.setdefault(key, placement)
            if len(unique) >= 12:
                break
        candidates = []
        for placement in unique.values():
            board, surface = placement.board, placement.surface
            if placement.valid and surface.layer is None:
                box = Bounds.of(board)
                existing = next((item for item in surfaces if item.layer is not None
                                 and abs(item.base - surface.base) <= EPSILON and item.bounds.overlaps(box)), None)
                if existing is not None:
                    placement = replace(placement, surface=replace(surface, layer=existing.layer))
            candidates.append(placement)
        return candidates

    @staticmethod
    def move_center(parts):
        return (sum(p.x for p in parts) / len(parts), min(vertical_bounds(p)[0] for p in parts),
                sum(p.z for p in parts) / len(parts))

    def move_dependents(self, moving):
        dependents = []
        for part in self.parts:
            base = self.bottoms[part.id]
            if base <= self.floor + EPSILON:
                continue
            if any(any(abs(level - base) <= EPSILON for level in support_heights(p)) and _has_contact(part, p)
                   for p in moving) and not any(any(abs(level - base) <= EPSILON for level in self.support_levels[p.id]) and _has_contact(part, p)
                                                for p in self.parts):
                dependents.append(part)
        return dependents

    def evaluate_move(self, drafts, surface, axes, dependents=(), elevations=None):
        """Validate every member against the stationary scene and already supported group members."""
        elevations = {} if elevations is None else elevations
        supported = []
        contact_ids = set()
        warning = None
        for part in sorted(drafts, key=lambda p: vertical_bounds(p)[0]):
            base = vertical_bounds(part)[0]
            if base < self.floor - EPSILON:
                return 'invalid', 'Position is below the pallet floor.', ()
            local_surface = replace(surface, base=base)
            key = (base, part.thickness)
            if key not in elevations:
                elevations[key] = (self.obstacles(local_surface, part.thickness), self.supports(local_surface))
            obstacles, stationary_supports = elevations[key]
            supports = stationary_supports + [p for p in supported
                        if any(abs(level - base) <= EPSILON for level in support_heights(p))]
            result = self.evaluate(part, local_surface, obstacles, supports, axes, allow_floor_outside=True)
            if not result.valid:
                return result.status, result.reason, ()
            supported.append(part)
            contact_ids.update(identifier for identifier in result.support_ids if identifier in self.by_id)
            if result.status == 'warning' and (warning is None or result.reason == 'Limited support'):
                warning = result.reason
        for part in dependents:
            if not any(any(abs(level - self.bottoms[part.id]) <= EPSILON for level in support_heights(p))
                       and _has_contact(part, p) for p in drafts):
                return 'invalid', 'Movement would leave another object unsupported.', ()
        return (('warning', warning, tuple(sorted(contact_ids))) if warning else
                ('valid', 'Aligned and supported', tuple(sorted(contact_ids))))

    def solve_move(self, moving, origin, direction, rotation, *, hit_id='', hit_point=None,
                   offsets=(0, 0, 0, 0), tolerance=45, snap=True, grab=(0, 0),
                   axis='', distance=0, rotate_only=False, dependents=(), rotation_aligned=False):
        """Reuse surface and magnetic candidates with a rigid group's actual collision shapes."""
        cx, base, cz = self.move_center(moving)
        relative = []
        for original in moving:
            x, z = rotate_xz(original.x - cx, original.z - cz, rotation)
            relative.append(replace(original, x=x, y=original.y - base, z=z,
                                    angle=(original.angle + rotation) % 360))
        extents = {p.id: Bounds.of(p) for p in relative}
        footprint = _footprint(relative, extents)
        proxy_x = (footprint.left + footprint.right) / 2
        proxy_z = (footprint.front + footprint.back) / 2
        height = max(vertical_bounds(p)[1] for p in relative)
        proxy = (relative[0] if len(relative) == 1 and not relative[0].cut_data else
                 Component('', '', 'board', footprint.right - footprint.left, footprint.back - footprint.front,
                           height, proxy_x, height / 2, proxy_z))
        original_bounds = _footprint(moving, {p.id: Bounds.of(p) for p in moving})
        default_bounds = (_footprint(self.parts, self.extents) if self.parts else original_bounds).adjusted(offsets)
        surfaces = self.surfaces(origin, direction, hit_id, hit_point, None, offsets, tolerance) if self.parts else []
        if rotate_only or axis in ('x', 'z'):
            horizontal_bounds = next((s.bounds for s in surfaces if abs(s.base - base) <= EPSILON), default_bounds)
            surfaces = [Surface(base, horizontal_bounds, None, '', 0)]
        elif axis == 'y':
            desired = base + distance
            levels = {self.floor, *self.bottoms.values(), *(height for heights in self.support_levels.values() for height in heights)}
            elevations = [desired]
            if snap:
                elevations.extend(level for level in levels if abs(level - desired) <= tolerance)
            surfaces = [Surface(level, default_bounds, None, '', 0) for level in elevations]
        elif not surfaces:
            surfaces = [Surface(self.floor, default_bounds, None, '', 0)]

        ranked = []
        geometry_by_elevation = {}
        for surface in surfaces:
            point = self.ray_plane(origin, direction, surface.base, hit_point)
            if rotate_only or axis:
                px = cx + (distance if axis == 'x' else 0)
                pz = cz + (distance if axis == 'z' else 0)
            elif point is not None:
                px, pz = point[0] - grab[0], point[1] - grab[1]
            else:
                continue
            nearby = self.obstacles(surface, height)
            contacts = self.supports(surface)
            cursor = (px + proxy_x, pz + proxy_z)
            reach = hypot(footprint.right - footprint.left, footprint.back - footprint.front) + tolerance
            nearby = [p for p in nearby if self.extents[p.id].distance(*cursor) <= reach]
            contacts = [p for p in contacts if self.extents[p.id].distance(*cursor) <= reach]
            positions = self.candidate_positions(cursor, proxy, surface, nearby, contacts,
                                                 tolerance if snap and axis != 'y' and not rotate_only else 0)
            # Restrict the projected candidates to the requested world axis.
            for (x, z), axes in positions.items():
                if ((axis == 'x' and abs(z - cursor[1]) > EPSILON) or
                        (axis == 'z' and abs(x - cursor[0]) > EPSILON)):
                    continue
                if axis == 'y' and abs(surface.base - (base + distance)) > EPSILON:
                    axes = ('y',)
                if rotation_aligned:
                    axes += ('angle',)
                drafts = tuple(replace(p, x=p.x + x - proxy_x, z=p.z + z - proxy_z,
                                       y=p.y + surface.base) for p in relative)
                status, reason, support_ids = self.evaluate_move(drafts, surface, axes, dependents,
                                                                 geometry_by_elevation)
                shape = replace(proxy, x=x, z=z, y=surface.base + height / 2)
                move = hypot(x - cursor[0], z - cursor[1])
                if axis == 'y':
                    move = abs(surface.base - (base + distance))
                score = move / max(1, tolerance) + surface.priority * .9 - .15 * len(axes)
                ranked.append((status == 'invalid', score + (1.3 if status == 'warning' else 0),
                               Placement(shape, surface, status, reason, support_ids, axes, drafts)))
        ranked.sort(key=lambda item: item[:2])
        return [item[2] for item in ranked[:12]]

    def destination_layer(self, original, draft, surface):
        base = vertical_bounds(draft)[0]
        box = Bounds.of(draft)
        layers = [members[0].layer for members, elevation, footprint in self.layers
                  if abs(elevation - base) <= EPSILON and footprint.overlaps(box)]
        same_elevation = abs(vertical_bounds(original)[0] - base) <= EPSILON
        if same_elevation and (original.layer in layers or not layers):
            return original.layer
        if surface.layer in layers:
            return surface.layer
        return layers[0] if layers else ''

    def solve_resize(self, original, handle, distance, *, offsets=(0, 0, 0, 0), tolerance=45,
                     snap=True, dependents=()):
        """Move one local edge and keep the opposite edge and support elevation fixed."""
        axis, sign = RESIZE_HANDLES[handle]
        dimension = ('length', 'width')[axis]
        size = getattr(original, dimension)
        base = vertical_bounds(original)[0]
        reference = self.supports(Surface(base, Bounds.of(original), original.layer, original.layer, 0))
        same_layer = [p for p in self.parts if p.layer == original.layer and abs(self.bottoms[p.id] - base) <= EPSILON]
        if same_layer:
            reference = same_layer + reference
        bounds = (_footprint(reference, self.extents) if reference else Bounds.of(original)).adjusted(offsets)
        surface = Surface(base, bounds, original.layer, original.layer, 0)
        local_range = local_bounds(original.cut_data, dimensions(original))[0 if axis == 0 else 2]
        original_edge = local_range[1 if sign > 0 else 0]
        anchored_edge = local_range[0 if sign > 0 else 1]
        edge = original_edge + distance

        def local(position):
            return rotate_xz(position[0] - original.x, position[1] - original.z, -original.angle)[axis]

        edges = []
        if snap and tolerance > 0:
            for p in self.obstacles(surface, original.thickness) + self.supports(surface):
                perpendicular = 1 - axis
                cross_center = rotate_xz(p.x - original.x, p.z - original.z, -original.angle)[perpendicular]
                projected = projected_size(p.length, p.width, p.angle - original.angle)
                if abs(cross_center) > (projected[perpendicular] + (original.length, original.width)[perpendicular]) / 2 + tolerance:
                    continue
                center = local((p.x, p.z))
                edges.extend((center - projected[axis] / 2, center + projected[axis] / 2))
            if reference or any(offsets):
                direction = rotate_xz(1, 0, original.angle) if axis == 0 else rotate_xz(0, 1, original.angle)
                perpendicular_size = original.width if axis == 0 else original.length
                for world_axis, (center, low, high) in enumerate(((original.x, bounds.left, bounds.right),
                                                                   (original.z, bounds.front, bounds.back))):
                    cosine = direction[world_axis]
                    if abs(cosine) > EPSILON:
                        outward = 1 if sign * cosine > 0 else -1
                        corner_extent = abs(direction[1 - world_axis]) * perpendicular_size / 2
                        boundary = high if outward > 0 else low
                        edges.append((boundary - center - outward * corner_extent) / cosine)
        ranked = []
        for target in self._axis_targets(edge, edges, tolerance if snap else 0):
            displacement = target - original_edge
            new_size = size + sign * displacement
            center_shift = anchored_edge * (1 - max(0.1, new_size) / size)
            dx, dz = rotate_xz(center_shift if axis == 0 else 0, center_shift if axis == 1 else 0, original.angle)
            draft = replace(original, x=original.x + dx, z=original.z + dz,
                            **{dimension: max(0.1, new_size)})
            axes = ()
            if any(abs(target - boundary) <= EPSILON for boundary in edges):
                world_axis = 'x' if (axis + round(original.angle / 90)) % 2 == 0 else 'z'
                axes = ('rotated' if original.angle % 90 else world_axis,)
            if new_size < 0.1:
                status, reason, supports = 'invalid', 'Object dimensions must be positive.', ()
            elif bounds.left >= bounds.right or bounds.front >= bounds.back:
                status, reason, supports = 'invalid', 'Offsets must leave a positive length and width.', ()
            else:
                status, reason, supports = self.evaluate_move((draft,), surface, axes, dependents)
            score = abs(target - edge) / max(1, tolerance) + (1.05 if not axes else 0)
            ranked.append((status == 'invalid', score,
                           Placement(draft, surface, status, reason, supports, axes, (draft,))))
        ranked.sort(key=lambda result: result[:2])
        return [item[2] for item in ranked]
