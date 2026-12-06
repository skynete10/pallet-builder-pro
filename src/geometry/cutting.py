"""Parametric solid cuts in object-local coordinates, backed by Open CASCADE."""

from dataclasses import replace
from functools import lru_cache
import json
from math import cos, hypot, isfinite, radians, sin


FACES = {
    'Top': ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
    'Bottom': ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
    'Front': ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
    'Back': ((-1, 0, 0), (0, 1, 0), (0, 0, -1)),
    'Left': ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
    'Right': ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
}
EPS = 1e-6


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def dimensions(part):
    return part.length, part.thickness, part.width


def extents(bounds):
    return tuple(hi - lo for lo, hi in bounds)


def box_bounds(sizes):
    return tuple((-size / 2, size / 2) for size in sizes)


def shape_bounds(shape):
    from OCP.Bnd import Bnd_Box
    from OCP.BRepBndLib import BRepBndLib

    box = Bnd_Box()
    BRepBndLib.AddOptimal_s(shape.wrapped, box, False, False)
    x0, y0, z0, x1, y1, z1 = box.Get()
    return (x0, x1), (y0, y1), (z0, z1)


def face_bounds(bounds, face):
    result = []
    for vector in FACES[face]:
        axis = next(i for i, value in enumerate(vector) if value)
        low, high = bounds[axis]
        result.append((low, high) if vector[axis] > 0 else (-high, -low))
    return tuple(result)


def _scale(shape, factors):
    if all(abs(value - 1) < 1e-10 for value in factors):
        return shape
    import cadquery as cq

    return shape.transformGeometry(cq.Matrix([[value if row == col else 0 for col in range(4)]
                                               for row, value in enumerate(factors)]))


def _stock(sizes):
    import cadquery as cq

    return cq.Workplane('XY').box(*sizes).val()


def _polygon(points):
    if not 3 <= len(points) <= 256 or any(len(p) != 2 or not all(map(isfinite, p)) for p in points):
        raise ValueError('A cutting polygon needs at least three distinct points.')
    edges = list(zip(points, points[1:] + points[:1]))
    if any(hypot(a[0] - b[0], a[1] - b[1]) <= EPS for a, b in edges):
        raise ValueError('A cutting polygon has a repeated point.')

    def turn(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

    def intersects(a, b, c, d):
        for axis in (0, 1):
            if max(min(a[axis], b[axis]), min(c[axis], d[axis])) > min(max(a[axis], b[axis]), max(c[axis], d[axis])) + EPS:
                return False
        return turn(a, b, c) * turn(a, b, d) <= EPS and turn(c, d, a) * turn(c, d, b) <= EPS

    for index, (a, b) in enumerate(edges):
        for other in range(index + 2, len(edges)):
            if index == 0 and other == len(edges) - 1:
                continue
            if intersects(a, b, *edges[other]):
                raise ValueError('The cutting polygon crosses itself.')
    if abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in edges)) <= EPS:
        raise ValueError('The cutting shape has no area.')
    return points


def outline(spec, bounds):
    """Return the cutter footprint in the drawing plane (circle drawn as a preview polygon)."""
    mode, x, y = spec['mode'], spec['x'], spec['y']
    length, width = spec['length'], spec['width']
    angle = radians(spec['angle'])
    c, s = cos(angle), sin(angle)
    if mode == 'circle':
        r = spec['diameter'] / 2
        return [(x + r * cos(i * 6.283185307179586 / 72), y + r * sin(i * 6.283185307179586 / 72)) for i in range(72)]
    if mode in ('polygon', 'freehand') or mode == 'notch' and spec.get('points'):
        profile = [(a * length, b * width) for a, b in spec['points']]
    elif mode in ('straight', 'angled'):
        (u0, u1), (v0, v1), _ = bounds
        distance = max(hypot(u - x, v - y) for u in (u0, u1) for v in (v0, v1)) + max(width, 1)
        side = spec['side']
        low, high = {'both': (-width / 2, width / 2), 'left': (0, distance),
                     'right': (-distance, 0)}[side]
        profile = [(-distance, low), (distance, low), (distance, high), (-distance, high)]
    elif mode == 'corner':
        profile = [(0, 0), (length * spec['sx'], 0), (0, width * spec['sy'])]
    else:
        profile = [(-length / 2, -width / 2), (length / 2, -width / 2),
                   (length / 2, width / 2), (-length / 2, width / 2)]
    return [(x + a * c - b * s, y + a * s + b * c) for a, b in profile]


def _cutter(spec, current_bounds):
    import cadquery as cq

    face = spec['face']
    axes = FACES[face]
    bounds = face_bounds(current_bounds, face)
    low, high = bounds[2]
    thickness = high - low
    depth = thickness if spec['through'] else spec['depth']
    if not all(isfinite(spec[k]) for k in ('x', 'y', 'length', 'width', 'depth', 'angle', 'diameter')):
        raise ValueError('Cutting parameters must be finite numbers.')
    if depth <= EPS or depth > thickness + EPS:
        raise ValueError('Cut depth must be positive and cannot exceed the selected thickness.')
    if min(spec['length'], spec['width'], spec['diameter']) <= EPS:
        raise ValueError('Cut dimensions must be positive.')
    if spec['mode'] not in ('rectangle', 'circle', 'polygon', 'freehand', 'straight', 'angled', 'corner', 'notch'):
        raise ValueError('Unknown cutting tool.')
    margin = max(0.001, thickness * 1e-5)
    plane = cq.Plane(origin=tuple(value * (high + margin) for value in axes[2]), xDir=axes[0], normal=axes[2])
    work = cq.Workplane(plane)
    if spec['mode'] == 'circle':
        work = work.center(spec['x'], spec['y']).circle(spec['diameter'] / 2)
    else:
        work = work.polyline(_polygon(outline(spec, bounds))).close()
    return work.extrude(-(depth + margin * (2 if spec['through'] else 1)), combine=False).val()


def _subtract(raw, operation, *, preview=False):
    from OCP.BRep import BRep_Tool

    factors = operation['scale']
    if len(factors) != 3 or not all(isfinite(value) and value > EPS for value in factors):
        raise ValueError('Invalid cutting geometry scale.')
    scaled_bounds = tuple((lo * scale, hi * scale) for (lo, hi), scale in zip(shape_bounds(raw), factors))
    try:
        cutter = _scale(_cutter(operation, scaled_bounds), tuple(1 / value for value in factors))
        result = raw.cut(cutter).clean()
        solids = result.Solids()
        if not solids or result.Volume() <= EPS or min(extents(shape_bounds(result))) <= EPS:
            raise ValueError('This cut would remove the entire object.')
        if not result.isValid() or any(not BRep_Tool.IsClosed_s(shell.wrapped)
                                       for solid in solids for shell in solid.Shells()):
            raise ValueError('This cut cannot produce a valid closed solid.')
        if any(solid.distance(other) <= EPS for index, solid in enumerate(solids) for other in solids[index + 1:]):
            raise ValueError('This cut would leave pieces touching along a non-manifold seam.')
        if raw.Volume() - result.Volume() <= max(EPS, raw.Volume() * 1e-10):
            raise ValueError('The cutting shape does not remove any material.')
        return result, _scale(raw.intersect(cutter).clean(), factors) if preview else None
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('The cut could not be computed. Check the shape and depth.') from exc


@lru_cache(maxsize=64)
def raw_shape(data):
    record = json.loads(data)
    stock, operations = record['stock'], record['operations']
    if len(stock) != 3 or not all(isfinite(value) and value > EPS for value in stock) or len(operations) > 100:
        raise ValueError('Invalid cut stock dimensions or operation count.')
    result = _stock(stock)
    for operation in operations:
        result, _ = _subtract(result, operation)
    return result


@lru_cache(maxsize=96)
def solid_for(data, sizes):
    if not data:
        return _stock(sizes)
    raw = raw_shape(data)
    return _scale(raw, tuple(a / b for a, b in zip(sizes, extents(shape_bounds(raw)))))


@lru_cache(maxsize=128)
def local_bounds(data, sizes):
    return shape_bounds(solid_for(data, sizes)) if data else box_bounds(sizes)


def preview_cut(part, spec):
    sizes = dimensions(part)
    record = json.loads(part.cut_data) if part.cut_data else {'stock': sizes, 'operations': []}
    if len(record['operations']) >= 100:
        raise ValueError('This object already has the maximum number of cutting operations.')
    raw = raw_shape(part.cut_data) if part.cut_data else _stock(sizes)
    factors = tuple(a / b for a, b in zip(sizes, extents(shape_bounds(raw))))
    operation = dict(spec, scale=factors)
    result, removed = _subtract(raw, operation, preview=True)
    record['operations'].append(operation)
    length, thickness, width = (size * factor for size, factor in zip(extents(shape_bounds(result)), factors))
    return replace(part, length=length, width=width, thickness=thickness,
                   cut_data=json.dumps(record, separators=(',', ':'))), removed


def mesh(shape):
    vertices, faces = shape.tessellate(0.12, 0.16)
    return tuple(vertices[i].toTuple() for face in faces for i in face)


@lru_cache(maxsize=64)
def cut_mesh(data, sizes):
    return mesh(solid_for(data, sizes))


@lru_cache(maxsize=128)
def volume(data, sizes):
    return solid_for(data, sizes).Volume() if data else sizes[0] * sizes[1] * sizes[2]


@lru_cache(maxsize=64)
def rotated_solid(data, sizes, angle):
    solid = solid_for(data, sizes)
    return solid.rotate((0, 0, 0), (0, 1, 0), -angle) if angle else solid


@lru_cache(maxsize=128)
def rotated_bounds(data, sizes, angle):
    if data:
        return shape_bounds(rotated_solid(data, sizes, angle))
    from src.geometry.planar import projected_size

    length, width = projected_size(sizes[0], sizes[2], angle)
    return box_bounds((length, sizes[1], width))


def world_bounds(part):
    return tuple((lo + center, hi + center) for (lo, hi), center in
                 zip(rotated_bounds(part.cut_data, dimensions(part), part.angle), (part.x, part.y, part.z)))


def vertical_bounds(part):
    if not part.cut_data:
        return part.y - part.thickness / 2, part.y + part.thickness / 2
    low, high = local_bounds(part.cut_data, dimensions(part))[1]
    return part.y + low, part.y + high


@lru_cache(maxsize=64)
def plan_features(data, sizes, angle):
    from src.geometry.planar import rotate_xz

    return tuple({rotate_xz(x, z, angle) for x, _, z in cut_mesh(data, sizes)})


@lru_cache(maxsize=64)
def horizontal_faces(data, sizes):
    points = cut_mesh(data, sizes)
    heights = set()
    for i in range(0, len(points), 3):
        a, b, c = points[i:i + 3]
        if max(abs(a[1] - b[1]), abs(a[1] - c[1])) <= EPS:
            normal_y = (b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])
            if normal_y > EPS:
                heights.add(round(a[1], 8))
    return tuple(heights)


def support_heights(part):
    if not part.cut_data:
        return (vertical_bounds(part)[1],)
    return tuple(part.y + level for level in horizontal_faces(part.cut_data, dimensions(part)))


def _world_solid(part, dy=0):
    return rotated_solid(part.cut_data, dimensions(part), part.angle).translate((part.x, part.y + dy, part.z))


def collision(a, b):
    return _world_solid(a).intersect(_world_solid(b)).Volume() > EPS


def contact_area(upper, lower):
    distance = min(0.002, upper.thickness / 20, lower.thickness / 20)
    return max(0, _world_solid(upper, -distance).intersect(_world_solid(lower)).Volume() / distance)
