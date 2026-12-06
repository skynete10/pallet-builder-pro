"""Independent, dimensioned pallet parts, in millimetres."""

from src.config.paths import PALLET_TEMPLATES_DIR
from dataclasses import dataclass, asdict
from uuid import uuid4


@dataclass
class Component:
    id: str
    name: str
    kind: str
    length: float
    width: float
    thickness: float
    x: float
    y: float
    z: float
    visible: bool = True
    layer: str = ""
    support_layer: str = ""
    support_orientation: float = 0
    material: str = "pine"
    custom_group: str = ""
    reference_layer: str = ""
    angle: float = 0
    color: str = ''
<<<<<<< HEAD

    def as_dict(self):
        return asdict(self)
=======
    cut_data: str = ''

    def as_dict(self):
        data = asdict(self)
        if self.cut_data:
            from src.geometry.cutting import dimensions, local_bounds, rotated_bounds, volume

            sizes = dimensions(self)
            data['cutBounds'] = [list(pair) for pair in rotated_bounds(self.cut_data, sizes, self.angle)]
            data['cutLocalBounds'] = [list(pair) for pair in local_bounds(self.cut_data, sizes)]
            data['volume'] = volume(self.cut_data, sizes)
        return data
>>>>>>> 033156a (Update nail placement settings and improve UI design)


def default_pallet():
    """Load the default four-way pallet from the project template."""
    from pathlib import Path
    from src.core.xml_pallet import load_pallet_xml
    return load_pallet_xml(PALLET_TEMPLATES_DIR / 'four_way.xml')


def custom_pallet(length, width, height, block_count, orientation=0):
    """Build a connected, centred pallet from dimensions in mm.

    Orientation rotates the finished assembly about the vertical axis.
    """
    import math
    if not (300 <= length <= 10000 and 300 <= width <= 10000 and
<<<<<<< HEAD
            80 <= height <= 1000 and 1 <= block_count <= 30 and math.isfinite(orientation)):
=======
            0 < height <= 1000 and 1 <= block_count <= 30 and math.isfinite(orientation)):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        raise ValueError('Dimensions or block count are outside the supported range.')
    orientation %= 360
    # Rectangular factor pairs place blocks symmetrically, including prime counts.
    pairs = [(n, block_count // n) for n in range(1, block_count + 1) if block_count % n == 0]
    rows, cols = min(pairs, key=lambda pair: abs(math.log((length / pair[0]) / (width / pair[1]))))
    deck = min(22.0, height / 6)
    support_height = height - 3 * deck
    block_x = min(145.0, length / (rows * 1.2))
    block_z = min(145.0, width / (cols * 1.2))
    top_width = min(width * 0.18125, width / 5 * 0.92)
    bottom_width = min(block_z, width / cols * 0.95)
    def positions(span, size, count):
        return [0.0] if count == 1 else [-span/2 + size/2 + i*(span-size)/(count-1) for i in range(count)]
    xs = positions(length, block_x, rows)
    zs = positions(width, block_z, cols)
    tops = positions(width, top_width, 5)
    parts = []
    def add(name, kind, l, w, t, x, y, z, layer):
        if orientation == 90:
            x, z, l, w = -z, x, w, l
        parts.append(Component(uuid4().hex, name, kind, l, w, t, x, y, z, layer=layer))
    for i, z in enumerate(tops, 1):
        add(f'Top board {i}', 'board', length, top_width, deck, 0, height-deck/2, z, 'top')
    for i, x in enumerate(xs, 1):
        add(f'Crossboard {i}', 'crossboard', block_x, width, deck, x, height-1.5*deck, 0, 'crossboards')
    for i, (x, z) in enumerate(((x,z) for x in xs for z in zs), 1):
        add(f'Block {i}', 'block', block_x, block_z, support_height, x, deck+support_height/2, z, 'blocks')
    for i, z in enumerate(zs, 1):
        add(f'Bottom board {i}', 'board', length, bottom_width, deck, 0, deck/2, z, 'bottom')
    if orientation not in (0, 90):
        from src.geometry.planar import rotate_parts

        rotate_parts(parts, orientation)
    return parts
