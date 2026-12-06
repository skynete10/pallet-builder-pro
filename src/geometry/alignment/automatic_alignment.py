"""Conservative footprint alignment for the current axis-aligned pallet model."""
from src.core.layers import grouped_layers, stack_layers
from src.geometry.planar import overlap_plan, projected_size

_EPS = 1e-6


def _span(part, size):
    if not part.angle or size == 'thickness':
        return getattr(part, size)
    return projected_size(part.length, part.width, part.angle)[0 if size == 'length' else 1]


def _overlap(a, b, axis, size):
    a_half, b_half = _span(a, size) / 2, _span(b, size) / 2
    return min(getattr(a, axis) + a_half, getattr(b, axis) + b_half) - max(
        getattr(a, axis) - a_half, getattr(b, axis) - b_half)


def _spread(layer, axis, size, low, high):
    # Coordinate groups represent rows or columns; keeping each group together
    # preserves the orientation of boards and the grid of blocks.
    groups = {}
    for part in layer:
        groups.setdefault(round(getattr(part, axis), 6), []).append(part)
    groups = [groups[key] for key in sorted(groups)]
    widths = [max(_span(p, size) for p in group) for group in groups]
    if len(groups) == 1:
        if abs(widths[0] - (high - low)) > _EPS:
            raise ValueError('A layer cannot reach both deck borders without resizing its components.')
        positions = [(low + high) / 2]
    else:
        gap = (high - low - sum(widths)) / (len(groups) - 1)
        if gap < -_EPS:
            raise ValueError('The components cannot fit within the pallet footprint without resizing.')
        positions = []
        cursor = low
        for width in widths:
            positions.append(cursor + width / 2)
            cursor += width + gap
    for group, position in zip(groups, positions):
        for part in group:
            setattr(part, axis, position)


def layer_footprint(layer):
<<<<<<< HEAD
=======
    if any(p.cut_data for p in layer):
        from src.geometry.cutting import world_bounds

        boxes = [world_bounds(part) for part in layer]
        return tuple((min(box[axis][0] for box in boxes), max(box[axis][1] for box in boxes)) for axis in (0, 2))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    extents = [(p, *projected_size(p.length, p.width, p.angle)) for p in layer]
    return ((min(p.x - length / 2 for p, length, _ in extents),
             max(p.x + length / 2 for p, length, _ in extents)),
            (min(p.z - width / 2 for p, _, width in extents),
             max(p.z + width / 2 for p, _, width in extents)))


def auto_align_layer_objects(layer, footprint, obstacles=()):
    """Spread component bounds to the reference borders, or raise on an invalid fit.

    The scene stores rotations as swapped axis-aligned dimensions. Callers use
    copies so a failed alignment cannot modify the model.
    """
    original = [(p.x, p.z) for p in layer]
    try:
        for (axis, size), (low, high) in zip((('x', 'length'), ('z', 'width')), footprint):
            _spread(layer, axis, size, low, high)
    except ValueError:
        for part, (x, z) in zip(layer, original):
            part.x, part.z = x, z
        # A uniform grid can also represent scattered placements where no two
        # components happened to have exactly the same original centre.
        import math
        first = layer[0]
        if not all(abs(p.length-first.length) < _EPS and abs(p.width-first.width) < _EPS for p in layer):
            raise
        (left, right), (front, back) = footprint
        choices = []
        for rows in range(1, len(layer) + 1):
            cols = math.ceil(len(layer) / rows)
            if ((rows == 1 and abs(right-left-first.length) > _EPS) or
                    (cols == 1 and abs(back-front-first.width) > _EPS) or
                    rows*first.length > right-left+_EPS or cols*first.width > back-front+_EPS):
                continue
            choices.append((rows, cols))
        if not choices:
            raise ValueError('The components cannot fit within the layer borders without overlapping.')
        rows, cols = min(choices, key=lambda pair: abs(pair[0]/pair[1] - (right-left)/(back-front)))
        for index, part in enumerate(sorted(layer, key=lambda p: (p.x, p.z))):
            row, col = divmod(index, cols)
            part.x = (left+right)/2 if rows == 1 else left+part.length/2 + row*(right-left-part.length)/(rows-1)
            part.z = (front+back)/2 if cols == 1 else front+part.width/2 + col*(back-front-part.width)/(cols-1)
    for (axis, size), (low, high) in zip((('x', 'length'), ('z', 'width')), footprint):
        actual = (min(getattr(p, axis) - _span(p, size) / 2 for p in layer),
                  max(getattr(p, axis) + _span(p, size) / 2 for p in layer))
        if any(abs(a - b) > _EPS for a, b in zip(actual, (low, high))):
            raise ValueError('The objects cannot align with the layer borders without resizing.')
    def collides(a, b):
        return _overlap(a, b, 'y', 'thickness') > _EPS and overlap_plan(a, b, _EPS)
    for index, part in enumerate(layer):
        if any(collides(part, other) for other in list(layer[index + 1:]) + list(obstacles)):
            raise ValueError('The objects cannot fit within the layer borders without overlapping.')
    scene = list(layer) + list(obstacles)
    for board in scene:
        if board.support_layer:
            blocks = [p for p in scene if p.layer == board.support_layer and p.kind == 'block']
            if not any(abs(block.y + block.thickness / 2 - (board.y - board.thickness / 2)) < _EPS and
                       all(_overlap(board, block, axis, size) + _EPS >= .25 * min(getattr(board, size), getattr(block, size))
                           for axis, size in (('x', 'length'), ('z', 'width'))) for block in blocks):
                raise ValueError('Border alignment would leave a board without sufficient support.')


def adjust_layers(parts):
    if not parts:
        raise ValueError('Add components before adjusting the layers.')
    layers = grouped_layers(parts)
    # The top deck remains fixed and defines the four reference faces.
    deck = layers[-1]
    if not all(p.kind == 'board' for p in deck):
        raise ValueError('The uppermost layer must be a deck of boards to define the pallet borders.')
    footprint = [(min(getattr(p, axis) - getattr(p, size) / 2 for p in deck),
                  max(getattr(p, axis) + getattr(p, size) / 2 for p in deck))
                 for axis, size in (('x', 'length'), ('z', 'width'))]
    for layer in layers[:-1]:
        for (axis, size), (low, high) in zip((('x', 'length'), ('z', 'width')), footprint):
            _spread(layer, axis, size, low, high)
            actual_low = min(getattr(p, axis) - getattr(p, size) / 2 for p in layer)
            actual_high = max(getattr(p, axis) + getattr(p, size) / 2 for p in layer)
            if abs(actual_low - low) > _EPS or abs(actual_high - high) > _EPS:
                raise ValueError('A layer cannot align with both deck borders without resizing its components.')
    stack_layers(layers)
    # Linked decks use a stricter support contact requirement than ordinary layers.
    for board in parts:
        if board.support_layer:
            blocks = [p for p in parts if p.layer == board.support_layer and p.kind == 'block']
            if not any(abs(block.y + block.thickness / 2 - (board.y - board.thickness / 2)) < _EPS and
                       all(_overlap(board, block, axis, size) + _EPS >=
                           .25 * min(getattr(board, size), getattr(block, size))
                           for axis, size in (('x', 'length'), ('z', 'width')))
                       for block in blocks):
                raise ValueError('Exact deck border alignment would leave a board without sufficient support.')
    for layer in layers:
        for i, part in enumerate(layer):
            for other in layer[i + 1:]:
                if all(_overlap(part, other, axis, size) > _EPS for axis, size in
                       (('x', 'length'), ('z', 'width'), ('y', 'thickness'))):
                    raise ValueError('The adjusted components would intersect. Change their dimensions or layout first.')
    for lower, upper in zip(layers, layers[1:]):
        def touching(a, b):
            return (abs(a.y + a.thickness / 2 - (b.y - b.thickness / 2)) < _EPS and
                    all(_overlap(a, b, axis, size) > _EPS for axis, size in
                        (('x', 'length'), ('z', 'width'))))
        if (any(not any(touching(a, b) for b in upper) for a in lower) or
                any(not any(touching(a, b) for a in lower) for b in upper)):
            raise ValueError('The layers cannot be adjusted with the current dimensions while keeping every component connected. Change the layout or dimensions first.')
