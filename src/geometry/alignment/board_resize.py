"""Geometry-aware resizing of an individual board and its deck."""
from dataclasses import replace

from src.geometry.planar import overlap_plan, projected_size, rotate_xz

_EPS = 1e-6


def _touches(a, b):
    return (abs(abs(a.y - b.y) - (a.thickness + b.thickness) / 2) < _EPS
            and overlap_plan(a, b, _EPS))


def resize_board(parts, selected, updates, selected_ids=None, updates_by_id=None):
    """Return positioned copies, or reject a resize that breaks the layout."""
    layer = [p for p in parts if p.layer == selected.layer and abs(p.y - selected.y) < _EPS]
    others = [p for p in parts if p not in layer]
    # Use the board's orientation as a common frame. This keeps the two axes of
    # a rotated deck independent while computing bounds from actual rectangles.
    angle = selected.angle
    def project(p):
        x, z = rotate_xz(p.x, p.z, -angle)
        length, width = projected_size(p.length, p.width, p.angle - angle)
        return replace(p, x=x, z=z, length=length, width=width, angle=0)
    old = [project(p) for p in layer]
    selected_ids = set(selected_ids or (selected.id,))
    changed = [replace(p, **(updates_by_id.get(p.id, {}) if updates_by_id is not None else updates))
               if p.id in selected_ids else replace(p) for p in layer]
    new = [project(p) for p in changed]
    touching = [p for p in others if any(_touches(p, board) for board in layer)]
    below = [p for p in touching if p.y < selected.y]
    above = [p for p in touching if p.y > selected.y]
    reference = below or above
    # Only the nearest supporting elevation defines the border.
    if reference:
        nearest = min(abs(p.y - selected.y) for p in reference)
        reference = [p for p in reference if abs(abs(p.y - selected.y) - nearest) < _EPS]
        reference_layers = {p.layer for p in reference}
        reference = [project(p) for p in others if p.layer in reference_layers
                     and abs(abs(p.y - selected.y) - nearest) < _EPS]

    for axis, size in (('x', 'length'), ('z', 'width')):
        low = lambda p: getattr(p, axis) - getattr(p, size) / 2
        high = lambda p: getattr(p, axis) + getattr(p, size) / 2
        old_low, old_high = min(map(low, old)), max(map(high, old))
        ref_low = min(map(low, reference)) if reference else old_low
        ref_high = max(map(high, reference)) if reference else old_high
        left_aligned = abs(old_low - ref_low) < _EPS
        right_aligned = abs(old_high - ref_high) < _EPS
        # Redistribute a row only when both of its outside edges were aligned.
        groups = {}
        for before, after in zip(old, new):
            groups.setdefault(round(getattr(before, axis), 6), []).append(after)
        groups = [groups[k] for k in sorted(groups)]
<<<<<<< HEAD
        if len(groups) > 1 and left_aligned and right_aligned:
            widths = [max(getattr(p, size) for p in group) for group in groups]
            gap = (ref_high - ref_low - sum(widths)) / (len(groups) - 1)
            if gap < -_EPS:
                raise ValueError('The boards cannot fit between the supporting layer borders without overlapping.')
=======
        widths = [max(getattr(p, size) for p in group) for group in groups]
        fits_between_edges = sum(widths) <= ref_high - ref_low + _EPS
        if len(groups) > 1 and left_aligned and right_aligned and fits_between_edges:
            gap = max(0, ref_high - ref_low - sum(widths)) / (len(groups) - 1)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            cursor = ref_low
            for group, width in zip(groups, widths):
                for p in group:
                    setattr(p, axis, cursor + width / 2)
<<<<<<< HEAD
                cursor += width + max(0, gap)
        else:
            # Retain the edge the selected board occupied before the edit.
            for previous, current in zip(old, new):
                if previous.id not in selected_ids:
                    continue
                if left_aligned and abs(low(previous) - ref_low) < _EPS:
                    setattr(current, axis, ref_low + getattr(current, size) / 2)
                elif right_aligned and abs(high(previous) - ref_high) < _EPS:
                    setattr(current, axis, ref_high - getattr(current, size) / 2)
        if reference:
            if any(low(p) < ref_low - _EPS or high(p) > ref_high + _EPS for p in new):
                raise ValueError('The resized board would overhang the supporting layer.')
=======
                cursor += width + gap
        else:
            # Let edge boards grow outward when the row exceeds its old span.
            for previous, current in zip(old, new):
                if previous.id not in selected_ids:
                    continue
                half = getattr(current, size) / 2
                growing = getattr(current, size) > getattr(previous, size) + _EPS
                if growing and not fits_between_edges and len(groups) > 1:
                    if left_aligned and abs(low(previous) - ref_low) < _EPS:
                        setattr(current, axis, high(previous) - half)
                    elif right_aligned and abs(high(previous) - ref_high) < _EPS:
                        setattr(current, axis, low(previous) + half)
                    continue
                if left_aligned and abs(low(previous) - ref_low) < _EPS:
                    setattr(current, axis, ref_low + half)
                elif right_aligned and abs(high(previous) - ref_high) < _EPS:
                    setattr(current, axis, ref_high - half)
>>>>>>> 033156a (Update nail placement settings and improve UI design)

    for p, local in zip(changed, new):
        p.x, p.z = rotate_xz(local.x, local.z, angle)
    for i, board in enumerate(changed):
        for other in changed[i + 1:] + others:
            if (abs(board.y - other.y) < (board.thickness + other.thickness) / 2 - _EPS
                    and overlap_plan(board, other, _EPS)):
                raise ValueError('The resized boards would overlap another component.')
    # Do not disconnect a board (or a board supported by this layer) that was
    # previously touching another layer.
    for before, after in zip(layer, changed):
        previous = [p for p in others if _touches(before, p)]
        if previous and not any(_touches(after, p) for p in previous):
            raise ValueError('The resized board would lose contact with its supporting layer.')
    for other in others:
        previous = [p for p in layer if _touches(other, p)]
        if previous and not any(_touches(other, p) for p in changed):
            raise ValueError('The resize would leave an adjacent component unsupported.')
    return changed
