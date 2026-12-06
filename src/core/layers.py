"""Stable layer membership, bounding boxes and vertical stacking in millimetres."""

<<<<<<< HEAD
=======
from src.geometry.cutting import vertical_bounds

>>>>>>> 033156a (Update nail placement settings and improve UI design)

def grouped_layers(parts):
    groups = {}
    for part in parts:
        groups.setdefault(part.layer, []).append(part)
    # Order is derived before a resize so changing thickness cannot reorder layers.
<<<<<<< HEAD
    return sorted(groups.values(), key=lambda group: min(p.y - p.thickness / 2 for p in group))


def bounds(layer):
    return (min(p.y - p.thickness / 2 for p in layer),
            max(p.y + p.thickness / 2 for p in layer))
=======
    return sorted(groups.values(), key=lambda group: min(vertical_bounds(p)[0] for p in group))


def bounds(layer):
    heights = [vertical_bounds(p) for p in layer]
    return min(lo for lo, _ in heights), max(hi for _, hi in heights)
>>>>>>> 033156a (Update nail placement settings and improve UI design)


def stack_layers(layers, anchor=0, anchor_bottom=None):
    if not layers:
        return
    if anchor_bottom is not None:
        offset = anchor_bottom - bounds(layers[anchor])[0]
        for part in layers[anchor]:
            part.y += offset
    # Move whole layers, preserving offsets within each layer.
    for index in range(anchor + 1, len(layers)):
        delta = bounds(layers[index - 1])[1] - bounds(layers[index])[0]
        for part in layers[index]:
            part.y += delta
    for index in range(anchor - 1, -1, -1):
        delta = bounds(layers[index + 1])[0] - bounds(layers[index])[1]
        for part in layers[index]:
            part.y += delta


def preserve_spacing(layer, selected, dimension, old_sizes):
    if dimension not in ('length', 'width') or len(layer) < 2:
        return
    position = 'x' if dimension == 'length' else 'z'
    transverse = 'z' if position == 'x' else 'x'
    rows = {}
    for part in layer:
        rows.setdefault(round(getattr(part, transverse), 6), []).append(part)
    for row in rows.values():
        row.sort(key=lambda p: getattr(p, position))
        if len(row) < 2:
            continue
        gaps = [getattr(b, position) - old_sizes[b.id] / 2 -
                (getattr(a, position) + old_sizes[a.id] / 2) for a, b in zip(row, row[1:])]
        if any(gap < -1e-6 for gap in gaps):
            continue
        anchor = row.index(selected) if selected in row else 0
        for i in range(anchor + 1, len(row)):
            a, b = row[i - 1], row[i]
            setattr(b, position, getattr(a, position) + getattr(a, dimension)/2 + gaps[i-1] + getattr(b, dimension)/2)
        for i in range(anchor - 1, -1, -1):
            a, b = row[i], row[i + 1]
            setattr(a, position, getattr(b, position) - getattr(b, dimension)/2 - gaps[i] - getattr(a, dimension)/2)
