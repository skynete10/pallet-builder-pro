"""Place independently editable deck boards on actual block contact regions."""

from dataclasses import replace

from src.geometry.planar import overlap_plan, projected_size, rotate_xz

def _intersect_intervals(intervals, minimum, maximum):
    spans = sorted((max(a, minimum), min(b, maximum)) for a, b in intervals if max(a, minimum) <= min(b, maximum))
    merged = []
    for lo, hi in spans:
        if merged and lo <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
        else:
            merged.append((lo, hi))
    return merged


def _first(spans, minimum):
    for lo, hi in spans:
        if hi >= minimum - 1e-7:
            return max(lo, minimum)
    return None


def _last(spans, maximum):
    for lo, hi in reversed(spans):
        if lo <= maximum + 1e-7:
            return min(hi, maximum)
    return None


def align_supported_boards(boards, blocks, orientation):
    """Align boards on block bounds; reject configurations lacking contact or spacing.

    Contact requires at least 25% overlap of the smaller width in both axes.
    Components are axis-aligned in the current model; rotations are represented
    by their swapped length/width and the orientation stored with the layer.
    """
    if not boards or not blocks:
        raise ValueError('This top layer needs a supporting block layer. Add blocks or remove the top layer.')
    if any(part.angle for part in boards + blocks):
        frame = boards[0].angle

        def project(part):
            x, z = rotate_xz(part.x, part.z, -frame)
            length, width = projected_size(part.length, part.width, part.angle - frame)
            return replace(part, x=x, z=z, length=length, width=width, angle=0)

        local_boards = [project(board) for board in boards]
        local_blocks = [project(block) for block in blocks]
        align_supported_boards(local_boards, local_blocks, 0 if frame else orientation)
        positioned = [replace(board, x=x, z=z) for board, (x, z) in zip(
            boards, (rotate_xz(part.x, part.z, frame) for part in local_boards))]
        if any(not any(overlap_plan(board, block) for block in blocks) for board in positioned):
            raise ValueError('A board cannot reach its supporting block group. Check its dimensions and orientation.')
        for board, result in zip(boards, positioned):
            board.x, board.z = result.x, result.z
        return
    along, across = ('x', 'z') if orientation == 0 else ('z', 'x')
    long_size, cross_size = ('length', 'width') if orientation == 0 else ('width', 'length')
    lower = min(getattr(b, across)-getattr(b, cross_size)/2 for b in blocks)
    upper = max(getattr(b, across)+getattr(b, cross_size)/2 for b in blocks)
    center = (min(getattr(b, along)-getattr(b, long_size)/2 for b in blocks) +
              max(getattr(b, along)+getattr(b, long_size)/2 for b in blocks))/2
    boards = sorted(boards, key=lambda p: getattr(p, across))

    # Keep each group tied to its first block so staggered rows cannot merge
    # several neighboring columns through a chain of overlapping projections.
    groups = []
    for block in sorted(blocks, key=lambda p: getattr(p, across)):
        anchor = groups[-1][0] if groups else None
        if anchor is None or abs(getattr(block, across) - getattr(anchor, across)) > (
                min(getattr(block, cross_size), getattr(anchor, cross_size)) / 2 + 1e-7):
            groups.append([])
        groups[-1].append(block)
    centers = [(min(getattr(block, across) - getattr(block, cross_size) / 2 for block in group) +
                max(getattr(block, across) + getattr(block, cross_size) / 2 for block in group)) / 2
               for group in groups]

    def contact_spans(board, supports):
        half = getattr(board, cross_size) / 2
        spans = []
        for block in supports:
            long_overlap = min(center+getattr(board,long_size)/2, getattr(block,along)+getattr(block,long_size)/2) - max(center-getattr(board,long_size)/2, getattr(block,along)-getattr(block,long_size)/2)
            required_long = 0.25 * min(getattr(board,long_size), getattr(block,long_size))
            if long_overlap + 1e-7 < required_long:
                continue
            block_half = getattr(block, cross_size)/2
            contact = 0.25 * min(2*half, 2*block_half)
            spans.append((getattr(block,across)-block_half-half+contact,
                          getattr(block,across)+block_half+half-contact))
        return spans

    if len(boards) == len(groups):
        for i, (board, group, position) in enumerate(zip(boards, groups, centers)):
            if not any(lo - 1e-7 <= position <= hi + 1e-7 for lo, hi in contact_spans(board, group)):
                raise ValueError('A board cannot reach its supporting block group. Check its dimensions and orientation.')
            if i and position - centers[i - 1] + 1e-7 < (
                    getattr(board, cross_size) + getattr(boards[i - 1], cross_size)) / 2:
                raise ValueError('Boards centered on the block groups would overlap. Reduce the board width.')
        for board, position in zip(boards, centers):
            setattr(board, along, center)
            setattr(board, across, position)
        return

    all_spans = []
    for board in boards:
        half = getattr(board, cross_size) / 2
        all_spans.append(_intersect_intervals(contact_spans(board, blocks), lower + half, upper - half))
    left, previous = [], None
    for board, spans in zip(boards, all_spans):
        half = getattr(board, cross_size)/2
        value = _first(spans, lower + half if previous is None else previous + half)
        if value is None:
            raise ValueError(f'Cannot place {len(boards)} boards on these blocks without overlap. Reduce the board count or width, or add support blocks.')
        left.append(value)
        previous = value + half
    right, following = [0] * len(boards), None
    for i in range(len(boards)-1, -1, -1):
        half = getattr(boards[i], cross_size)/2
        value = _last(all_spans[i], upper-half if following is None else following-half)
        if value is None:
            raise ValueError('The boards cannot fit over these blocks. Reduce the board count or width.')
        right[i] = value
        following = value-half
    # Start at the feasible leftmost arrangement, then approach a centred layout
    # while retaining legal intervals and non-overlap with neighbours.
    positions = left[:]
    for i, board in enumerate(boards):
        half = getattr(board, cross_size)/2
        minimum = lower+half if i == 0 else positions[i-1]+getattr(boards[i-1],cross_size)/2+half
        maximum = upper-half if i == len(boards)-1 else right[i+1]-getattr(boards[i+1],cross_size)/2-half
        ideal = (left[i] + right[i]) / 2
        if len(boards) < len(groups):
            target = (min(centers, key=lambda x: abs(x - ideal)) if len(boards) == 1
                      else centers[round(i * (len(groups) - 1) / (len(boards) - 1))])
        else:
            target = min(centers, key=lambda x: abs(x - ideal))
        options = _intersect_intervals(all_spans[i], minimum, maximum)
        if options:
            positions[i] = min((max(lo,min(hi,target)) for lo,hi in options), key=lambda x: abs(x-target))
    # Prefer mirrored placements when support regions and equal board widths permit it.
    midpoint = (lower + upper) / 2
    symmetric_supports = all(abs(a + b - 2 * midpoint) < 1e-7 for a, b in zip(centers, reversed(centers)))
    if (len(boards) > len(groups) and symmetric_supports and
            all(abs(getattr(board, cross_size) - getattr(boards[0], cross_size)) < 1e-7 for board in boards)):
        half = getattr(boards[0], cross_size) / 2
        pairs = len(boards) // 2
        middle_ok = len(boards) % 2 == 0 or any(lo - 1e-7 <= midpoint <= hi + 1e-7 for lo, hi in all_spans[pairs])
        symmetric = []
        if middle_ok:
            for i in range(pairs):
                mirror = [(2*midpoint-hi, 2*midpoint-lo) for lo,hi in all_spans[-1-i]]
                pair_spans = []
                for lo,hi in all_spans[i]:
                    for rlo,rhi in mirror:
                        if max(lo,rlo) <= min(hi,rhi):
                            pair_spans.append((max(lo,rlo), min(hi,rhi)))
                minimum = lower + half if not symmetric else symmetric[-1] + 2*half
                maximum = midpoint - (2*half if len(boards) % 2 else half)
                value = _first(_intersect_intervals(pair_spans, minimum, maximum), minimum)
                if value is None:
                    symmetric = []
                    break
                symmetric.append(value)
            if len(symmetric) == pairs:
                positions = symmetric + ([midpoint] if len(boards) % 2 else []) + [2*midpoint-x for x in reversed(symmetric)]
    for board, position in zip(boards, positions):
        setattr(board, along, center)
        setattr(board, across, position)


def realign_supported_layers(parts):
    """Recalculate linked top layers from their current supporting block bounds."""
    linked = {p.layer for p in parts if p.support_layer}
    for layer_id in linked:
        boards = [p for p in parts if p.layer == layer_id]
        support_id = boards[0].support_layer
        blocks = [p for p in parts if p.layer == support_id and p.kind == 'block']
        if not blocks:
            raise ValueError('This top layer needs a supporting block layer. Add blocks or remove the top layer.')
        support_top = max(block.y + block.thickness / 2 for block in blocks)
        touching_blocks = [block for block in blocks
                           if abs(block.y + block.thickness / 2 - support_top) < 1e-7]
        align_supported_boards(boards, touching_blocks, boards[0].support_orientation)
        for board in boards:
            board.y = support_top + board.thickness/2
