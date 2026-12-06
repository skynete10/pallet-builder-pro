"""Place generated components within the free space of an existing layer.

Scene coordinates use Y for elevation; X and Z are the horizontal plane.
Component dimensions already include the model's 90-degree rotations.
"""
<<<<<<< HEAD
from math import ceil
=======
from math import ceil, isclose, isfinite
>>>>>>> 033156a (Update nail placement settings and improve UI design)

from src.core.layers import bounds
from src.geometry.planar import overlap_plan, projected_size, rotate_xz


<<<<<<< HEAD
=======
class LayerSpaceError(ValueError):
    """The requested objects cannot fit into the current layer."""


def boundary_layout(dimensions, angle, count, footprint, offsets, distribution, gaps, supports):
    """Return component centers within adjusted world X/Z boundaries."""
    left, right, front, back = offsets
    side_offsets = ((left, right), (front, back))
    (xmin, xmax), (zmin, zmax) = footprint
    limits = ((xmin - left, xmax + right), (zmin - front, zmax + back))
    if any(not isfinite(lo) or not isfinite(hi) or lo >= hi for lo, hi in limits):
        raise ValueError('Offsets must leave a positive length and width.')
    sizes = projected_size(*dimensions, angle)
    direction = rotate_xz(1, 0, angle)
    across = 0 if abs(direction[1]) > abs(direction[0]) else 1
    along = 1 - across
    lo, hi = limits[across]
    size = sizes[across]
    available = hi - lo - size * count
    if available < -1e-6:
        raise ValueError('The objects do not fit within the adjusted boundaries.')
    if distribution == 'gaps':
        if len(gaps) != count - 1 or any(not isfinite(gap) or gap < 0 for gap in gaps):
            raise ValueError('Enter a nonnegative gap between each pair of objects.')
        if count > 1 and not isclose(sum(gaps), available, rel_tol=0, abs_tol=0.0005):
            raise ValueError('Object widths and custom gaps must exactly span the adjusted boundaries.')

    def single_center(axis):
        lo, hi = limits[axis]
        near, far = side_offsets[axis]
        if near and not far:
            return lo + sizes[axis] / 2
        if far and not near:
            return hi - sizes[axis] / 2
        return (lo + hi) / 2

    if count == 1:
        centers = [single_center(across)]
    else:
        centers = [lo + size / 2]
        anchors = sorted((p.x, p.z)[across] for p in supports)
        for index in range(1, count - 1):
            if distribution == 'gaps':
                center = centers[-1] + size + gaps[index - 1]
            else:
                center = lo + size / 2 + index * (hi - lo - size) / (count - 1)
                if distribution == 'supports' and anchors:
                    lower = centers[-1] + size
                    upper = hi - size / 2 - (count - 1 - index) * size
                    feasible = [value for value in anchors if lower <= value <= upper]
                    center = min(feasible, key=lambda value: abs(value - center)) if feasible else center
                    center = max(lower, min(upper, center))
            centers.append(center)
        centers.append(hi - size / 2)
    along_positions = [single_center(along)] * count
    if any(side_offsets[along]):
        start, end = limits[along]
        travel = end - start - sizes[along]
        if travel < -1e-6:
            raise ValueError('The objects do not fit within the adjusted boundaries.')
        if count > 1:
            # Different end positions can reach both transverse boundaries without resizing.
            along_positions = [start + sizes[along] / 2 + index * max(0, travel) / (count - 1)
                               for index in range(count)]
    return [(center, position) if across == 0 else (position, center)
            for center, position in zip(centers, along_positions)]


def place_above_layer(parts, footprint, elevation):
    """Center a non-overlapping grid over the reference layer."""
    (left, right), (front, back) = footprint
    span_x, span_z = right - left, back - front
    length, width = projected_size(parts[0].length, parts[0].width, parts[0].angle)
    grids = [(ceil(len(parts) / columns), columns) for columns in range(1, len(parts) + 1)]
    rows, columns = min(grids, key=lambda grid: (
        max(1, grid[0] * length / span_x) * max(1, grid[1] * width / span_z),
        abs(grid[0] * length / span_x - grid[1] * width / span_z),
    ))
    step_x = max(length, (span_x - length) / (rows - 1)) if rows > 1 else 0
    step_z = max(width, (span_z - width) / (columns - 1)) if columns > 1 else 0
    for start in range(0, len(parts), columns):
        row = parts[start:start + columns]
        for col, part in enumerate(row):
            part.x = (left + right) / 2 + (start // columns - (rows - 1) / 2) * step_x
            part.z = (front + back) / 2 + (col - (len(row) - 1) / 2) * step_z
            part.y = elevation + part.thickness / 2


>>>>>>> 033156a (Update nail placement settings and improve UI design)
def place_blocks_on_boards(blocks, boards, count):
    """Distribute the same number of blocks along each reference board."""
    placed = []
    for row, board in enumerate(boards):
        along_x = board.length >= board.width
        group = blocks[row * count:(row + 1) * count]
        index = 0 if along_x else 1
        block_span = max(projected_size(block.length, block.width, block.angle - board.angle)[index]
                         for block in group)
        travel = (board.length if along_x else board.width) - block_span
        if count > 1 and travel + 1e-7 < (count - 1) * block_span:
            raise ValueError('The requested blocks do not fit along each board. Reduce their size or count.')
        for index, block in enumerate(group):
            offset = 0 if count == 1 else travel * (index / (count - 1) - .5)
            x, z = rotate_xz(offset if along_x else 0, 0 if along_x else offset, board.angle)
            block.x, block.z = board.x + x, board.z + z
            if any(overlap_plan(block, other) for other in placed):
                raise ValueError('Blocks on neighboring boards overlap. Reduce their size or count.')
            placed.append(block)


def distribute_layer_members(parts, selected, footprint):
    """Fit the new count inside the existing borders without resizing objects."""
    (left, right), (front, back) = footprint
    if selected.kind == 'block':
        length = max(part.length for part in parts)
        width = max(part.width for part in parts)
        capacity_x = (right - left + 1e-7) / length
        capacity_z = (back - front + 1e-7) / width
        choices = [(rows, ceil(len(parts) / rows)) for rows in range(1, len(parts) + 1)
                   if rows <= capacity_x and ceil(len(parts) / rows) <= capacity_z]
        if not choices:
            raise ValueError('The requested count does not fit within the layer. Reduce the count.')
        rows, columns = min(choices, key=lambda grid: abs(grid[0] / capacity_x - grid[1] / capacity_z))
        for index, part in enumerate(parts):
            row, column = divmod(index, columns)
            part.x = (left + right) / 2 if rows == 1 else left + length / 2 + row * (right - left - length) / (rows - 1)
            part.z = (front + back) / 2 if columns == 1 else front + width / 2 + column * (back - front - width) / (columns - 1)
        return

    along_x = selected.length >= selected.width
    cross_axis, dimension, low, high = ('z', 'width', front, back) if along_x else ('x', 'length', left, right)
    ordered = sorted(parts, key=lambda part: getattr(part, cross_axis))
    free_space = high - low - sum(getattr(part, dimension) for part in ordered)
    if free_space < -1e-7:
        raise ValueError('The requested count does not fit within the layer. Reduce the count.')
    gap = max(0, free_space) / (len(ordered) - 1) if len(ordered) > 1 else 0
    cursor = low if len(ordered) > 1 else low + free_space / 2
    for part in ordered:
        size = getattr(part, dimension)
        setattr(part, cross_axis, cursor + size / 2)
        cursor += size + gap


def seed_parallel_boards(parts, layer, footprint):
    """Stage full-span boards for redistribution across the selected layer."""
    if len(layer) < 2:
        return False
    along_x = parts[0].length >= parts[0].width
    axis, dimension = ('x', 'length') if along_x else ('z', 'width')
    cross_axis = 'z' if along_x else 'x'
    low, high = footprint[0 if along_x else 1]
    center = (low + high) / 2
    if any(part.kind not in ('board', 'crossboard') or
           abs(getattr(part, dimension) - (high - low)) > 1e-6 for part in layer + parts):
        return False
    bottom, top = bounds(layer)
    if any(part.thickness > top - bottom + 1e-7 for part in parts):
        return False
    last = max(getattr(part, cross_axis) for part in layer)
    for index, part in enumerate(parts, 1):
        setattr(part, axis, center)
        setattr(part, cross_axis, last + index)
        part.y = (bottom + top) / 2
    return True


<<<<<<< HEAD
def place_in_layer(parts, layer, scene, *, footprint=None):
=======
def place_in_layer(parts, layer, scene, *, footprint=None, supporting_plane=None, supports=()):
    options = dict(footprint=footprint, supporting_plane=supporting_plane, supports=supports)
    if _try_place_in_layer(parts, layer, scene, spread=True, **options):
        return
    # Spacing objects apart can leave gaps too small for the rest of the batch.
    if supporting_plane is not None:
        if len(parts) == 1 or not _try_place_in_layer(parts, layer, scene, spread=False, **options):
            raise LayerSpaceError('Not enough supported space in the current layer. Reduce the object count or dimensions.')
    else:
        raise ValueError('Not enough free space in the selected layer for all generated objects. Reduce the count or object dimensions.')


def _try_place_in_layer(parts, layer, scene, *, footprint, supporting_plane, supports, spread):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    from src.geometry.alignment.automatic_alignment import layer_footprint

    low_y, high_y = bounds(layer)
    (min_x, max_x), (min_z, max_z) = footprint or layer_footprint(scene)
    epsilon = 1e-7
    max_x_span = max(max_x - min_x, epsilon)
    max_z_span = max(max_z - min_z, epsilon)

    def intersects(a, b):
        return (abs(a.y - b.y) < (a.thickness + b.thickness) / 2 - epsilon and overlap_plan(a, b))

    # Include hidden components and other layers that extend into this layer.
    occupied = list(scene)
    for part in sorted(parts, key=lambda p: p.length * p.width, reverse=True):
        if part.thickness > high_y - low_y + epsilon:
<<<<<<< HEAD
            raise ValueError('The generated objects are taller than the selected layer. Adjust Panel height and try again.')
        part.y = (low_y + high_y) / 2
=======
            if supporting_plane is not None:
                raise LayerSpaceError('Object height exceeds the current layer height.')
            raise ValueError('The generated objects are taller than the selected layer. Adjust Panel height and try again.')
        part.y = ((low_y + high_y) / 2 if supporting_plane is None
                  else supporting_plane + part.thickness / 2)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        length, width = projected_size(part.length, part.width, part.angle)
        left, right = min_x + length / 2, max_x - length / 2
        front, back = min_z + width / 2, max_z - width / 2
        if right < left - epsilon or back < front - epsilon:
<<<<<<< HEAD
=======
            if supporting_plane is not None:
                return False
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            raise ValueError('The generated objects do not fit within the pallet boundaries.')
        obstacles = [p for p in occupied if abs(p.y - part.y) < (p.thickness + part.thickness) / 2 - epsilon]
        # Obstacle edges identify exact fits; evenly spaced candidates allow a
        # spread-out arrangement when free regions are wider than an object.
        xs = {left + (right - left) * i / 30 for i in range(31)}
        zs = {front + (back - front) * i / 30 for i in range(31)}
        for obstacle in obstacles:
            obstacle_length, obstacle_width = projected_size(obstacle.length, obstacle.width, obstacle.angle)
            for x in (obstacle.x - (obstacle_length + length) / 2,
                      obstacle.x + (obstacle_length + length) / 2):
                if left - epsilon <= x <= right + epsilon:
                    xs.add(max(left, min(right, x)))
            for z in (obstacle.z - (obstacle_width + width) / 2,
                      obstacle.z + (obstacle_width + width) / 2):
                if front - epsilon <= z <= back + epsilon:
                    zs.add(max(front, min(back, z)))
<<<<<<< HEAD
=======
        for support in supports:
            xs.add(max(left, min(right, support.x)))
            zs.add(max(front, min(back, support.z)))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        best = None
        for x in sorted(xs):
            for z in sorted(zs):
                part.x, part.z = x, z
                if any(intersects(part, other) for other in obstacles):
                    continue
<<<<<<< HEAD
                # Prefer positions far from existing and already placed objects.
                score = min((((x - p.x) / max_x_span) ** 2 + ((z - p.z) / max_z_span) ** 2
                             for p in obstacles), default=0)
                if best is None or score > best[0]:
                    best = (score, x, z)
        if best is None:
            raise ValueError('Not enough free space in the selected layer for all generated objects. Reduce the count or object dimensions.')
        _, part.x, part.z = best
        occupied.append(part)
=======
                if supports and not any(overlap_plan(part, support) for support in supports):
                    continue
                # Prefer positions far from existing and already placed objects.
                score = min((((x - p.x) / max_x_span) ** 2 + ((z - p.z) / max_z_span) ** 2
                             for p in obstacles), default=0) if spread else 0
                if best is None or score > best[0]:
                    best = (score, x, z)
                if not spread:
                    break
            if best is not None and not spread:
                break
        if best is None:
            return False
        _, part.x, part.z = best
        occupied.append(part)
    return True
>>>>>>> 033156a (Update nail placement settings and improve UI design)
