"""Fixture configuration and manufacturing steps from a pallet snapshot."""
from dataclasses import dataclass

from src.core.nails import _vertical_intervals
from src.geometry.cutting import world_bounds
from src.geometry.planar import rotate_xz
from .kinematics import Pose, pose, compose
from .nailing import nail_steps


@dataclass(frozen=True)
class Station:
    name: str
    xyz: tuple
    yaw: float
    size: tuple
    pitch: float = 0
    roll: float = 0

    @property
    def frame(self):
        return pose(self.xyz, (self.pitch, self.yaw, self.roll))


@dataclass(frozen=True)
class Step:
    label: str
    target: object
    tool: str = 'gripper'
    action: str = ''
    part: object = None
    nail: dict | None = None
    linear: bool = False
    grip: tuple = (0, 0, 0)


DEFAULT_STATIONS = (
    Station('Robot base', (-1100, 0, 0), 0, (380, 160, 380)),
    Station('Material storage', (-510, 420, -940), 0, (1300, 90, 620)),
    Station('Assembly fixture', (0, 560, 0), 0, (1550, 110, 1070)),
    Station('Outfeed conveyor', (1400, 490, -650), 0, (1020, 120, 380)),
    Station('Tool rack', (-510, 530, 940), 0, (470, 90, 300)),
)


def part_frame(part, fixture, datum):
    return compose(fixture.frame, pose((part.x, part.y - datum, part.z), (0, -part.angle, 0)))


def ordered_parts(parts, bounds):
    orders = {}
    for p in parts:
        key = p.layer or (round(bounds[p.id][1][0], 3),)
        orders[key] = min(orders.get(key, float('inf')), bounds[p.id][1][0])
    return tuple(sorted(parts, key=lambda p: (orders[p.layer or (round(bounds[p.id][1][0], 3),)], bounds[p.id][1][0])))


def make_sequence(parts, nails, stations):
    _, storage, fixture, _, rack = stations
    parts = tuple(parts)
    if not parts:
        return [], {}
    bounds = {p.id: world_bounds(p) for p in parts}
    datum = min(b[1][0] for b in bounds.values())
    ordered = ordered_parts(parts, bounds)
    placed = {p.id: part_frame(p, fixture, datum) for p in parts}
    steps = []
    for part in ordered:
        drop = placed[part.id]
        grip = grip_point(part, bounds[part.id])
        source = compose(storage.frame, pose((0, part.y - bounds[part.id][1][0], 0)))
        pick_tcp = compose(source, pose(grip, (0, 0, -90)))
        place_tcp = compose(drop, pose(grip, (0, 0, -90)))
        transfer = max(220, fixture.xyz[1] - storage.xyz[1] + 320)
        steps_for_part = (
            ('Approach stock', pick_tcp, 220, '', False), ('Pick', pick_tcp, 0, 'pick', True),
            ('Lift', pick_tcp, 220, '', True),
        )
        if transfer > 650:
            steps_for_part += (('Raise above fixture', pick_tcp, transfer, '', True),)
        steps_for_part += (('Approach fixture', place_tcp, 230, '', False),
                           ('Place', place_tcp, 0, 'place', True), ('Retract', place_tcp, 230, '', True))
        for label, contact, height, action, linear in steps_for_part:
            steps.append(Step(f'{label} / {part.name}', pose_above(contact, height), part=part,
                              action=action, linear=linear, grip=grip))
    if nails:
        steps.append(Step('Exchange gripper for nail gun', compose(rack.frame, pose((0, 130, 0), (0, 0, -90))),
                          tool='nail gun', action='tool'))
        for label, target, action, nail in nail_steps(nails, fixture, datum):
            steps.append(Step(label, target, 'nail gun', action, nail=nail,
                              linear=action in ('fire', 'nail-retract', 'nail-infeed')))
    return steps, placed


def pose_above(target, height):
    return Pose(target.position - target.rotation.apply((height, 0, 0)), target.rotation)


def grip_point(part, bounds):
    if not part.cut_data:
        return (0, part.thickness / 2, 0)
    samples = [(x * part.length, z * part.width)
               for x in (0, -.2, .2, -.4, .4) for z in (0, -.2, .2, -.4, .4)]
    samples.sort(key=lambda point: point[0] ** 2 + point[1] ** 2)
    for x, z in samples:
        test = []
        for dx, dz in ((0, 0), (10, 0), (-10, 0), (0, 10), (0, -10)):
            px, pz = rotate_xz(x + dx, z + dz, part.angle)
            intervals = _vertical_intervals(part, bounds, part.x + px, part.z + pz)
            if not intervals:
                break
            test.append(intervals[-1][1])
        if len(test) == 5 and max(test) - min(test) < .05:
            return (x, test[0] - part.y, z)
    raise ValueError(f'{part.name} has no usable gripper contact on its upper face.')
