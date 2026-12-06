"""Intersection-based batch placement using the same validated paths as the nail pistol."""

from dataclasses import dataclass, replace
from itertools import product
from math import ceil, hypot, isfinite, sqrt

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QPainterPath, QPainterPathStroker, QTransform

from src.core.nails import EPS, NailSettings, _vertical_intervals, attached_nail, layers_from
from src.geometry.cutting import dimensions
from src.rendering.cut_drawing import cut_paths


@dataclass(frozen=True)
class NailPattern:
    settings: NailSettings
    count: int = 2
    arrangement: str = 'vertical'
    margin: float = 4
    enabled: bool = False
    spacing: float = 0
    triangle_orientation: int = 1
    reverse_triangle: bool = True
    triangle_precedence: int = 0

    @property
    def is_three_nail_triangle(self):
        return self.count == 3 and self.arrangement == 'triangle'


@dataclass(frozen=True)
class NailIntersection:
    names: tuple
    outlines: tuple
    elevation: float
    warning: str = ''
    zone: tuple = ()
    color: str = '#57e0ee'
    nail_count: int = 0
    enabled: bool = True
    triangle_orientation: int = 0
    triangle_mirrored: bool = False
    existing_count: int = 0
    object_ids: tuple = ()
    area_mm2: float = 0
    nail_positions: tuple = ()

    def as_dict(self):
        return dict(outlines=[[list(point) for point in outline] for outline in self.outlines],
                    elevation=self.elevation, valid=not self.warning, color=self.color, enabled=self.enabled,
                    direction=self.zone[0] if self.zone else '', layer_ids=list(self.zone[1]) if self.zone else [],
                    object_ids=list(self.object_ids),
                    area_mm2=self.area_mm2, nail_positions=[list(pt) for pt in self.nail_positions], warning=self.warning)


@dataclass
class NailBatch:
    nails: list
    intersections: list
    zone: tuple = ()


def plan_outline(part):
    if part.cut_data:
        path, _ = cut_paths(part.cut_data, dimensions(part), 'Top')
    else:
        path = QPainterPath()
        path.addRect(QRectF(-part.length / 2, -part.width / 2, part.length, part.width))
    return QTransform().translate(part.x, part.z).rotate(part.angle).map(path)


def _contours(path):
    contours = []
    for ring in path.simplified().toSubpathPolygons():
        area = abs(_ring_area(ring))
        if len(ring) < 4 or area <= EPS:
            continue
        outline = QPainterPath()
        outline.addPolygon(ring)
        outline.closeSubpath()
        contours.append((ring[0], outline, area))
    nesting = [sum(other_area > area and other.contains(point) for _, other, other_area in contours)
               for point, _, area in contours]
    return contours, nesting


def _regions(path):
    """Split separated material regions while retaining holes."""
    contours, nesting = _contours(path)
    for index, (_, outline, _) in enumerate(contours):
        degree = nesting[index]
        if degree % 2:
            continue
        region = outline
        for j, (point, hole, _) in enumerate(contours):
            if nesting[j] == degree + 1 and outline.contains(point):
                region = region.subtracted(hole)
        if _area(region) > EPS:
            yield region


def _usable(region, margin):
    if margin <= EPS:
        return region
    stroker = QPainterPathStroker()
    stroker.setWidth(margin * 2)
    stroker.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return region.subtracted(stroker.createStroke(region)).simplified()


def normalized_pattern(count, arrangement, triangle_orientation=1):
    if count == 3 and arrangement == 'triangle':
        sign = -1 if triangle_orientation == 2 else 1
        return [(0., -.5 * sign), (-.5, .5 * sign), (.5, .5 * sign)]
    if arrangement == 'triangle':
        rows = ceil((sqrt(8 * count + 1) - 1) / 2)
        capacities = list(range(1, rows + 1))
        counts = [1] * rows
        for _ in range(count - rows):
            row = min((i for i in range(rows) if counts[i] < capacities[i]),
                      key=lambda i: (counts[i] / capacities[i], -i))
            counts[row] += 1
        return [(0.0 if size == 1 else (column / (size - 1) - .5) * row / (rows - 1),
                 row / (rows - 1) - .5) for row, size in enumerate(counts) for column in range(size)]
    values = [0.0] if count == 1 else [index / (count - 1) - .5 for index in range(count)]
    return [(value, 0.0) if arrangement == 'horizontal' else (0.0, value) for value in values]


def _pattern_candidates(usable, pattern, spacing):
    points = normalized_pattern(pattern.count, pattern.arrangement, pattern.triangle_orientation)
    box = usable.boundingRect()
    if box.isEmpty():
        return
    if pattern.arrangement in ('horizontal', 'vertical'):
        span = box.width() if pattern.arrangement == 'horizontal' else box.height()
        if span < (pattern.count - 1) * spacing - EPS:
            return
    offsets = [0, -.12, .12, -.24, .24, -.34, .34, -.41, .41, -.46, .46, -.48, .48, -.49, .49]
    positions = sorted(product(offsets, repeat=2), key=lambda xy: (
        xy[1] != 0 if pattern.count > 1 and pattern.arrangement == 'horizontal' else
        xy[0] != 0 if pattern.count > 1 and pattern.arrangement == 'vertical' else False,
        hypot(*xy),
    ))
    factors = (.82, .90, .995, .72, .62, .5, .38, .27, .18, .12) if pattern.count > 1 else (1,)
    for dx, dz in positions:
        for factor in factors:
            candidates = [QPointF(box.center().x() + (x * factor + dx) * box.width(),
                                  box.center().y() + (z * factor + dz) * box.height()) for x, z in points]
            if all(usable.contains(point) for point in candidates) and not any(
                    hypot(a.x() - b.x(), a.y() - b.y()) < spacing - EPS
                    for i, a in enumerate(candidates) for b in candidates[i + 1:]):
                yield candidates


def _nail_matches(nail, part, result, settings):
    if nail.parent_id != part.id or nail.ny != settings.normal_y or nail.connected_layers != settings.layer_ids:
        return False
    world = nail.as_dict(part)
    return (all(abs(world[key] - result[key]) <= .01 for key in ('x', 'y', 'z', 'length'))
            and abs(nail.diameter - settings.diameter) <= .01 and abs(nail.head_diameter - settings.head) <= .01)


def _head_overlaps(result, settings, existing, assembly):
    for nail in existing:
        parent = assembly.parts.get(nail.parent_id)
        if parent is None or nail.ny * settings.normal_y < .9:
            continue
        old = nail.as_dict(parent)
        if abs(old['y'] - result['y']) <= EPS and hypot(old['x'] - result['x'], old['z'] - result['z']) < (
                nail.head_diameter + settings.head) / 2 - EPS:
            return True
    return False


def _place_region(assembly, pattern, members, region, existing, spacings, frame_angle):
    settings = pattern.settings
    if (not isinstance(pattern.count, int) or not 1 <= pattern.count <= 100
            or pattern.arrangement not in ('horizontal', 'vertical', 'triangle')
            or not isfinite(pattern.margin) or pattern.margin < 0
            or not isfinite(pattern.spacing) or pattern.spacing < 0):
        return [], 0, 'Check the nail count, pattern, edge margin and minimum spacing.'
    if pattern.arrangement == 'triangle' and pattern.count < 3:
        return [], 0, 'The Triangle pattern requires at least three nails.'
    parent = members[0]
    frame = QTransform().translate(parent.x, parent.z).rotate(frame_angle)
    local = frame.inverted()[0].map(region)
    # Clearance is measured from the metal rim to the wood edge.
    usable = _usable(local, pattern.margin + settings.head / 2)
    minimum_spacing = max(pattern.spacing, settings.head + settings.diameter / 2)
    required = {part.id for part in members}
    failure = ''
    for points in _pattern_candidates(usable, pattern, minimum_spacing):
        staged = []
        existing_count = 0
        for point in points:
            point = frame.map(point)
            x, z = point.x(), point.y()
            spans = _vertical_intervals(parent, assembly.bounds[parent.id], x, z)
            if not spans:
                failure = 'There is no wood at the selected entry point.'
                break
            entry = spans[-1][1] if settings.normal_y > 0 else spans[0][0]
            try:
                result = assembly.resolve(parent.id, x, entry, z, settings.normal_y, settings, require_visible=False)
            except ValueError as exc:
                failure = str(exc)
                break
            contacts = assembly._shaft_contacts(x, z, entry, entry - settings.normal_y * result['depth'])
            if not required <= contacts:
                failure = 'The shaft misses one of the objects that form this joint.'
                break
            if any(_nail_matches(nail, parent, result, settings) for nail in existing):
                existing_count += 1
                continue
            placed = (*existing, *staged)
            if _head_overlaps(result, settings, placed, assembly):
                failure = 'A nail head overlaps an existing or planned nail.'
                break
            try:
                assembly.check_nail_spacing(result, settings, placed, minimum=minimum_spacing,
                                            existing_minimum=spacings)
            except ValueError as exc:
                failure = str(exc)
                break
            staged.append(attached_nail(parent, result, settings))
        else:
            return staged, existing_count, ''
    return [], 0, failure or 'The requested pattern cannot fit with the nail head size, edge clearance and spacing.'


ZONE_COLORS = {2: '#45ed65', 3: '#28ddf3'}


def zone_color(layer_count):
    return ZONE_COLORS[layer_count]



def _ring_area(ring):
    points = list(ring)
    origin = points[0] if points else QPointF()
    return sum((a.x() - origin.x()) * (b.y() - origin.y()) - (b.x() - origin.x()) * (a.y() - origin.y())
               for a, b in zip(points, points[1:])) / 2


def _area(path):
    # Qt's fill polygons can rewind a hole with the same winding as its shell.
    # Measure explicit contours by nesting parity so voids subtract from area.
    contours, nesting = _contours(path)
    return sum(area if depth % 2 == 0 else -area for (_, _, area), depth in zip(contours, nesting))


def _shared_area(first, second):
    return _area(first.intersected(second)) if first.boundingRect().intersects(second.boundingRect()) else 0


def classify_joints(assembly, direction, outlines):
    """Project physical joints, retaining the ordered IDs of the parts in each zone."""
    ordered = layers_from(assembly.layers, direction)[:3]
    zones = {2: [], 3: []}
    if len(ordered) < 2:
        return zones
    for entry in ordered[0].parts:
        entry_path = outlines[entry.id]
        for second in ordered[1].parts:
            second_path = outlines[second.id]
            if not entry_path.boundingRect().intersects(second_path.boundingRect()):
                continue
            pair = entry_path.intersected(second_path)
            if pair.isEmpty():
                continue
            triples = QPainterPath()
            if len(ordered) == 3:
                for third in ordered[2].parts:
                    third_path = outlines[third.id]
                    if not pair.boundingRect().intersects(third_path.boundingRect()):
                        continue
                    triple = pair.intersected(third_path)
                    if triple.isEmpty():
                        continue
                    triples = triples.united(triple)
                    zones[3].extend(((entry, second, third), region) for region in _regions(triple))
            shallow = pair.subtracted(triples) if not triples.isEmpty() else pair
            zones[2].extend(((entry, second), region) for region in _regions(shallow))
    return zones


def plan_nail_batch(assembly, patterns, existing=(), *, include_disabled=False):
    result = NailBatch([], [])
    patterns = tuple(patterns)
    configured = {(p.settings.direction, p.settings.layer_ids): p.spacing for p in patterns
                  if isfinite(p.spacing) and p.spacing >= 0}
    spacings = {nail.id: configured.get(('top' if nail.ny > 0 else 'bottom', nail.connected_layers), 0)
                for nail in existing}
    outlines, classified = {}, {}
    work = []
    for pattern in patterns:
        settings = pattern.settings
        depth = len(settings.layer_ids)
        if depth not in ZONE_COLORS or not (pattern.enabled or include_disabled) or not assembly.allows(settings):
            continue
        direction = settings.direction
        if direction not in classified:
            for layer in layers_from(assembly.layers, direction)[:3]:
                for part in layer.parts:
                    if part.id not in outlines:
                        outlines[part.id] = plan_outline(part)
            classified[direction] = classify_joints(assembly, direction, outlines)
        work.extend((pattern, members, region) for members, region in classified[direction][depth])

    def reference_rank(pattern):
        precedence = pattern.triangle_precedence if pattern.is_three_nail_triangle and pattern.reverse_triangle else 0
        return precedence, pattern.settings.direction == 'top'

    references = [(p, members[0], region) for p, members, region in work
                  if p.enabled and p.is_three_nail_triangle and p.reverse_triangle]
    work.sort(key=lambda task: reference_rank(task[0]), reverse=True)
    for pattern, members, region in work:
        settings, parent = pattern.settings, members[0]
        angle = parent.angle
        mirrored = False
        if pattern.is_three_nail_triangle and pattern.reverse_triangle:
            matches = []
            for other, reference, footprint_path in references:
                if other.settings.direction == settings.direction or reference_rank(other) <= reference_rank(pattern):
                    continue
                area = _shared_area(region, footprint_path)
                if area > EPS:
                    center = footprint_path.boundingRect().center()
                    priority = (area, reference_rank(other), len(other.settings.layer_ids),
                                center.x(), center.y(), reference.angle, other.triangle_orientation)
                    matches.append((priority, other, reference))
            if matches:
                _, other, reference = max(matches, key=lambda match: match[0])
                pattern = replace(pattern, triangle_orientation=3 - other.triangle_orientation)
                angle = reference.angle
                mirrored = True

        placed, existing_count, warning = [], 0, ''
        if pattern.enabled:
            placed, existing_count, warning = _place_region(assembly, pattern, members, region,
                                            (*existing, *result.nails), spacings, angle)
        outlines_data = tuple(tuple((p.x(), p.y()) for p in polygon) for polygon in region.toSubpathPolygons())
        elevation = assembly.bounds[parent.id][1][1 if settings.normal_y > 0 else 0]
        zone = (settings.direction, settings.layer_ids)
        orientation = pattern.triangle_orientation if pattern.is_three_nail_triangle else 0
        world_nails = (nail.as_dict(parent) for nail in placed)
        positions = tuple((nail['x'], nail['y'], nail['z']) for nail in world_nails)
        result.intersections.append(NailIntersection(
            tuple(part.name for part in members), outlines_data, elevation, warning, zone,
            zone_color(len(settings.layer_ids)), len(placed), pattern.enabled, orientation, mirrored,
            existing_count, tuple(part.id for part in members), _area(region), positions,
        ))
        result.nails.extend(placed)
        spacings.update((nail.id, max(pattern.spacing, settings.head + settings.diameter / 2)) for nail in placed)
    return result
