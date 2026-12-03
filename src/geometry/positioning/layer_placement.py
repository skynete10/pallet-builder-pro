"""Place generated components within the free space of an existing layer.

Scene coordinates use Y for elevation; X and Z are the horizontal plane.
Component dimensions already include the model's 90-degree rotations.
"""
from math import ceil

from src.core.layers import bounds
from src.geometry.planar import overlap_plan, projected_size, rotate_xz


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


def place_in_layer(parts, layer, scene, *, footprint=None):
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
            raise ValueError('The generated objects are taller than the selected layer. Adjust Panel height and try again.')
        part.y = (low_y + high_y) / 2
        length, width = projected_size(part.length, part.width, part.angle)
        left, right = min_x + length / 2, max_x - length / 2
        front, back = min_z + width / 2, max_z - width / 2
        if right < left - epsilon or back < front - epsilon:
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
        best = None
        for x in sorted(xs):
            for z in sorted(zs):
                part.x, part.z = x, z
                if any(intersects(part, other) for other in obstacles):
                    continue
                # Prefer positions far from existing and already placed objects.
                score = min((((x - p.x) / max_x_span) ** 2 + ((z - p.z) / max_z_span) ** 2
                             for p in obstacles), default=0)
                if best is None or score > best[0]:
                    best = (score, x, z)
        if best is None:
            raise ValueError('Not enough free space in the selected layer for all generated objects. Reduce the count or object dimensions.')
        _, part.x, part.z = best
        occupied.append(part)
