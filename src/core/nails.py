"""Nail attachments and placement checks in the pallet's millimetre coordinates."""
from dataclasses import dataclass, asdict
<<<<<<< HEAD
from uuid import uuid4
from src.geometry.planar import rotate_xz
=======
from functools import lru_cache
from math import hypot, isfinite, sqrt
from uuid import uuid4
from src.geometry.planar import rotate_xz
from src.geometry.cutting import dimensions, rotated_solid, vertical_bounds, world_bounds
>>>>>>> 033156a (Update nail placement settings and improve UI design)

@dataclass
class Nail:
    id: str
    parent_id: str
    x: float
    y: float
    z: float
    nx: float
    ny: float
    nz: float
    length: float = 50
    diameter: float = 3
<<<<<<< HEAD
    head_diameter: float = 6
    head_type: str = 'flat'
    depth: float = 50
=======
    head_diameter: float = 8
    head_type: str = 'flat'
    depth: float = 50
    connected_layers: tuple = ()
    head_thickness: float = 1.2
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    def as_dict(self, parent):
        data = asdict(self)
        x, z = rotate_xz(self.x * parent.length, self.z * parent.width, parent.angle)
        nx, nz = rotate_xz(self.nx, self.nz, parent.angle)
        data.update(x=parent.x + x, y=parent.y + self.y * parent.thickness,
                    z=parent.z + z, nx=nx, nz=nz, visible=parent.visible)
        return data


def validate(parts, nails, parent_id, point, normal, length, diameter, head_diameter, depth, ignore_id=''):
    import math
    p = next((p for p in parts if p.id == parent_id and p.visible), None)
    if not p or not all(math.isfinite(v) for v in (*point, *normal, length, diameter, head_diameter, depth)):
        return 'Select a visible wooden component.'
    if min(length, diameter, head_diameter, depth) <= 0 or depth > length or head_diameter < diameter:
        return 'Check nail dimensions and insertion depth.'
    local_nx, local_nz = rotate_xz(normal[0], normal[2], -p.angle)
    local_normal = (local_nx, normal[1], local_nz)
    axis = max(range(3), key=lambda i: abs(local_normal[i]))
    if abs(local_normal[axis]) < .9:
        return 'Place nails on a flat component face.'
    def local_point(part, world):
        x, z = rotate_xz(world[0] - part.x, world[2] - part.z, -part.angle)
        return x, world[1] - part.y, z

    offset = local_point(p, point)
    sizes = (p.length, p.thickness, p.width)
    if any(abs(offset[i]) > sizes[i]/2 - head_diameter/2 + 1e-4 for i in range(3) if i != axis):
        return 'Too close to a component edge.'
    for nail in nails:
        if nail.id != ignore_id and nail.parent_id == parent_id:
            old = nail.as_dict(p)
            if sum((point[i]-old[k])**2 for i,k in enumerate(('x','y','z'))) < max(diameter, nail.diameter)**2:
                return 'A nail is already at this position.'
    # The entire embedded segment must be inside the union of wooden boxes.
    step = max(0.5, min(diameter / 2, 2))
    for j in range(1, int(depth / step) + 2):
        d = min(depth, j * step)
        q = [point[i] - normal[i] * d for i in range(3)]
        if not any(all(abs(value) <= size/2 + 1e-5 for value, size in
                       zip(local_point(part, q), (part.length, part.thickness, part.width))) for part in parts):
            return 'The nail would protrude outside the wooden assembly.'
    return ''
<<<<<<< HEAD
=======


EPS = 1e-5
LAYER_NAMES = {'top': 'Top deck', 'bottom': 'Bottom deck', 'blocks': 'Support blocks',
               'stringers': 'Stringers', 'crossboards': 'Crossboards'}


@dataclass(frozen=True)
class NailLayer:
    id: str
    number: int
    name: str
    low: float
    high: float
    parts: tuple

    @property
    def thickness(self):
        return self.high - self.low


def nail_layers(parts):
    groups = {}
    for part in parts:
        if part.kind in ('board', 'crossboard', 'block', 'stringer'):
            groups.setdefault(part.layer, []).append(part)
    layers = []
    for key, members in groups.items():
        heights = [vertical_bounds(part) for part in members]
        name = LAYER_NAMES.get(key, 'Custom layer' if key.startswith('custom-') else key or 'Unnamed layer')
        layers.append((key, name, min(a for a, _ in heights), max(b for _, b in heights), tuple(members)))
    layers.sort(key=lambda layer: (-layer[3], -layer[2], layer[0]))
    return tuple(NailLayer(key, index, name, low, high, members)
                 for index, (key, name, low, high, members) in enumerate(layers, 1))


def layers_from(layers, direction):
    """Order layers by the actual surface facing the insertion direction."""
    if direction == 'top':
        return layers
    return tuple(sorted(layers, key=lambda layer: (layer.low, layer.high, layer.id)))


def combinations(layers, direction):
    ordered = layers_from(layers, direction)
    return [ordered[:count] for count in range(2, len(ordered) + 1)]


@dataclass(frozen=True)
class NailSettings:
    direction: str
    layer_ids: tuple
    length: float = 50
    diameter: float = 3
    head: float = 8
    final_depth: float = 8
    automatic: bool = True
    preview: bool = True
    head_type: str = 'flat'
    head_thickness: float = 1.2

    @property
    def normal_y(self):
        return 1 if self.direction == 'top' else -1


class NailLengthError(ValueError):
    def __init__(self, message, recommended):
        super().__init__(message)
        self.recommended = recommended


def attached_nail(part, result, settings):
    x, z = rotate_xz(result['x'] - part.x, result['z'] - part.z, -part.angle)
    return Nail(uuid4().hex, part.id, x / part.length, (result['y'] - part.y) / part.thickness,
                z / part.width, 0, settings.normal_y, 0, result['length'], settings.diameter,
                settings.head, settings.head_type, result['depth'], settings.layer_ids, settings.head_thickness)


@lru_cache(maxsize=36)
def _cut_intersector(data, sizes, angle):
    from OCP.IntCurvesFace import IntCurvesFace_ShapeIntersector

    intersector = IntCurvesFace_ShapeIntersector()
    intersector.Load(rotated_solid(data, sizes, angle).wrapped, EPS)
    return intersector


def _vertical_intervals(part, bounds, x, z):
    (left, right), (bottom, top), (front, back) = bounds
    if not (left - EPS <= x <= right + EPS and front - EPS <= z <= back + EPS):
        return ()
    if not part.cut_data:
        px, pz = rotate_xz(x - part.x, z - part.z, -part.angle)
        return ((bottom, top),) if abs(px) <= part.length / 2 + EPS and abs(pz) <= part.width / 2 + EPS else ()

    from OCP.gp import gp_Dir, gp_Lin, gp_Pnt
    from OCP.TopAbs import TopAbs_IN

    solid = rotated_solid(part.cut_data, dimensions(part), part.angle)
    ray = gp_Lin(gp_Pnt(x - part.x, 0, z - part.z), gp_Dir(0, 1, 0))
    intersector = _cut_intersector(part.cut_data, dimensions(part), part.angle)
    intersector.Perform(ray, bottom - part.y - 1, top - part.y + 1)
    levels = sorted({round(intersector.WParameter(i), 8) for i in range(1, intersector.NbPnt() + 1)})
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier

    classifier = BRepClass3d_SolidClassifier(solid.wrapped)
    intervals = []
    for lo, hi in zip(levels, levels[1:]):
        if hi - lo > EPS:
            classifier.Perform(gp_Pnt(x - part.x, (lo + hi) / 2, z - part.z), EPS)
            if classifier.State() == TopAbs_IN:
                intervals.append((lo + part.y, hi + part.y))
    return tuple(intervals)


def _ray_box(origin, direction, ranges):
    near, far = -float('inf'), float('inf')
    entry_axis, entry_sign = 0, 0
    for axis, (position, speed, (lo, hi)) in enumerate(zip(origin, direction, ranges)):
        if abs(speed) < EPS:
            if not lo <= position <= hi:
                return None
            continue
        a, b = (lo - position) / speed, (hi - position) / speed
        if min(a, b) > near:
            near, entry_axis, entry_sign = min(a, b), axis, -1 if speed > 0 else 1
        far = min(far, max(a, b))
        if near > far:
            return None
    return (near, entry_sign if entry_axis == 1 else 0) if near >= 0 else None


def _merge(intervals):
    merged = []
    for low, high in sorted(intervals):
        if merged and low <= merged[-1][1] + EPS:
            merged[-1] = (merged[-1][0], max(high, merged[-1][1]))
        else:
            merged.append((low, high))
    return merged


class NailingAssembly:
    """Measure vertical nail paths through the pieces in a pallet snapshot."""

    def __init__(self, parts):
        self.layers = nail_layers(parts)
        self.parts = {p.id: p for layer in self.layers for p in layer.parts}
        self.bounds = {p.id: world_bounds(p) for p in self.parts.values()}

    def allows(self, settings):
        if settings.direction not in ('top', 'bottom'):
            return False
        ordered = layers_from(self.layers, settings.direction)
        count = len(settings.layer_ids)
        return 2 <= count <= len(ordered) and tuple(layer.id for layer in ordered[:count]) == settings.layer_ids

    def intervals(self, x, z):
        by_part = {p.id: _vertical_intervals(p, self.bounds[p.id], x, z) for p in self.parts.values()}
        by_layer = {layer.id: _merge(interval for p in layer.parts for interval in by_part[p.id])
                    for layer in self.layers}
        return by_part, by_layer

    def pick(self, origin, direction):
        """Return the first visible wooden face along the camera ray."""
        nearest = None
        best = float('inf')
        for part in self.parts.values():
            bounds = self.bounds[part.id]
            broad = _ray_box(origin, direction, bounds) if part.visible else None
            if broad is None or broad[0] > best:
                continue
            px, pz = origin[0] - part.x, origin[2] - part.z
            py = origin[1] - part.y
            dx, dy, dz = direction
            if part.cut_data:
                from OCP.gp import gp_Dir, gp_Lin, gp_Pnt

                ray = gp_Lin(gp_Pnt(px, py, pz), gp_Dir(dx, dy, dz))
                intersector = _cut_intersector(part.cut_data, dimensions(part), part.angle)
                intersector.Perform(ray, 0, best if isfinite(best) else 100000000)
                hits = [intersector.WParameter(i) for i in range(1, intersector.NbPnt() + 1)]
                if not hits:
                    continue
                distance = min(hits)
                x, y, z = (value + speed * distance for value, speed in zip(origin, direction))
                normal_y = 0
                for low, high in _vertical_intervals(part, bounds, x, z):
                    if abs(y - high) < EPS:
                        normal_y = 1
                    elif abs(y - low) < EPS:
                        normal_y = -1
            else:
                px, pz = rotate_xz(px, pz, -part.angle)
                dx, dz = rotate_xz(dx, dz, -part.angle)
                hit = _ray_box((px, py, pz), (dx, dy, dz),
                               tuple((-size / 2, size / 2) for size in dimensions(part)))
                if hit is None:
                    continue
                distance, normal_y = hit
                x, y, z = (value + speed * distance for value, speed in zip(origin, direction))
            if distance < best:
                best = distance
                nearest = part.id, x, y, z, normal_y
        return nearest

    def _limits(self, by_layer, entry, settings):
        sign = settings.normal_y
        depth_limits = {}
        for identifier, intervals in by_layer.items():
            depth_limits[identifier] = sorted((entry - high, entry - low) if sign > 0 else (low - entry, high - entry)
                                              for low, high in intervals)
        path = []
        for identifier in settings.layer_ids:
            spans = depth_limits[identifier]
            if not spans:
                raise ValueError('The nail path misses a selected layer.')
            path.append(spans)
        if abs(path[0][0][0]) > EPS:
            raise ValueError('The selected entry surface is obstructed.')
        for before, after in zip(path, path[1:]):
            if before[-1][1] > after[0][0] + EPS:
                raise ValueError('The selected layers are out of order along this nail path.')
        final_entry, final_exit = path[-1][0]
        minimum = final_entry + settings.final_depth
        maximum = final_exit
        for identifier, spans in depth_limits.items():
            if identifier not in settings.layer_ids:
                for low, high in spans:
                    if high > EPS:
                        if low < 0:
                            raise ValueError('A layer outside the selection obstructs this nail path.')
                        maximum = min(maximum, low)
        if minimum > maximum + EPS:
            raise ValueError('The requested penetration would exceed the final layer.')
        return minimum, maximum

    @staticmethod
    def offsets(radius):
        diagonal = radius / sqrt(2)
        return ((-radius, 0), (radius, 0), (0, -radius), (0, radius),
                (-diagonal, -diagonal), (-diagonal, diagonal), (diagonal, -diagonal), (diagonal, diagonal))

    def resolve(self, parent_id, x, y, z, hit_normal_y, settings, nails=(), *, require_visible=True):
        sign = settings.normal_y
        if not self.allows(settings):
            raise ValueError('The selected layer combination is no longer available.')
        values = (x, y, z, hit_normal_y, settings.length, settings.diameter, settings.head, settings.final_depth)
        if (not all(isfinite(value) for value in values) or min(values[4:]) <= 0
                or settings.head < settings.diameter or settings.head_type not in ('flat', 'round', 'countersunk')):
            raise ValueError('Check nail dimensions and insertion depth.')
        part = self.parts.get(parent_id)
        if (part is None or require_visible and not part.visible or part.layer != settings.layer_ids[0]
                or hit_normal_y * sign < .9):
            raise ValueError('Aim at the exposed face of the starting layer.')
        by_part, by_layer = self.intervals(x, z)
        parent_spans = by_part[part.id]
        if not parent_spans:
            raise ValueError('There is no wood at this point on the starting layer.')
        entry = parent_spans[-1][1] if sign > 0 else parent_spans[0][0]
        if abs(y - entry) > max(2.0, settings.head / 2):
            raise ValueError('Aim at the exposed face of the starting layer.')
        minimum, maximum = self._limits(by_layer, entry, settings)
        for dx, dz in self.offsets(settings.head / 2):
            spans = _vertical_intervals(part, self.bounds[part.id], x + dx, z + dz)
            if not spans or abs((spans[-1][1] if sign > 0 else spans[0][0]) - entry) > EPS:
                raise ValueError('Too close to a component edge.')
        for dx, dz in self.offsets(settings.diameter / 2):
            _, layers = self.intervals(x + dx, z + dz)
            low, high = self._limits(layers, entry, settings)
            minimum, maximum = max(minimum, low), min(maximum, high)
        if minimum > maximum + EPS:
            raise ValueError('The nail shaft does not fit within the final layer.')
        length = min(minimum, maximum) if settings.automatic else settings.length
        if length < minimum - EPS:
            raise NailLengthError('The nail is too short to reach the requested penetration.', minimum)
        if length > maximum + EPS:
            raise NailLengthError('The nail would extend past the selected final layer.', minimum)
        result = dict(x=x, y=entry, z=z, ny=sign, length=length, recommended=minimum, maximum=maximum, depth=length)
        self.check_nail_spacing(result, settings, nails)
        return result

    def check_nail_spacing(self, result, settings, nails, *, minimum=0, existing_minimum=None):
        x, entry, z = result['x'], result['y'], result['z']
        tip = entry - settings.normal_y * result['depth']
        for nail in nails:
            parent = self.parts.get(nail.parent_id)
            if parent is None:
                continue
            previous = nail.as_dict(parent)
            spacing = max(nail.diameter, settings.diameter, minimum, (existing_minimum or {}).get(nail.id, 0))
            low, high = sorted((entry, tip))
            if abs(previous['ny']) >= .9:
                end = previous['y'] - previous['ny'] * nail.depth
                if (min(high, max(previous['y'], end)) > max(low, min(previous['y'], end)) + EPS
                        and hypot(x - previous['x'], z - previous['z']) < spacing):
                    raise ValueError('A nail is already at this position.')
            else:
                dx, dz = -previous['nx'], -previous['nz']
                relative_x, relative_z = x - previous['x'], z - previous['z']
                travel = max(0, min(nail.depth, relative_x * dx + relative_z * dz))
                height_gap = max(low - previous['y'], 0, previous['y'] - high)
                if hypot(relative_x - travel * dx, relative_z - travel * dz, height_gap) < spacing:
                    raise ValueError('A nail is already at this position.')

    def _shaft_contacts(self, x, z, entry, tip):
        lo, hi = sorted((entry, tip))
        return {part.id for part in self.parts.values()
                if any(min(hi, top) - max(lo, bottom) > EPS
                       for bottom, top in _vertical_intervals(part, self.bounds[part.id], x, z))}

>>>>>>> 033156a (Update nail placement settings and improve UI design)
