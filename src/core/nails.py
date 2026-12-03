"""Nail attachments and placement checks in the pallet's millimetre coordinates."""
from dataclasses import dataclass, asdict
from uuid import uuid4
from src.geometry.planar import rotate_xz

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
    head_diameter: float = 6
    head_type: str = 'flat'
    depth: float = 50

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
