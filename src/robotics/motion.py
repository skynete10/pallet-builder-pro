"""Sample Cartesian and joint moves, updating collision geometry after each operation."""
from dataclasses import dataclass, field
import numpy as np
from scipy.spatial.transform import Slerp

from .assembly import make_sequence
from .collision import Obstacle, check_collision
from .kinematics import Kinematics, Pose, compose, pose
from .nailing import validate_saved_nails


@dataclass
class Operation:
    step: object
    samples: list
    duration: float
    warning: str = ''


@dataclass
class Plan:
    operations: list = field(default_factory=list)
    error: str = ''
    targets: int = 0

    @property
    def seconds(self):
        return sum(operation.duration for operation in self.operations)


def equipment(stations):
    for station in stations[1:]:
        x, y, z = station.size
        boxes = [((0, -y / 2, 0), (x, y, z))]
        if station.name == 'Assembly fixture':
            inset = z / 2 - 40
            boxes = [((0, -y / 2, side * inset), (x, y, 80)) for side in (-1, 1)]
            boxes.extend(((end * (x / 2 - 54), -(station.xyz[1] + y) / 2, side * inset),
                          (90, max(1, station.xyz[1] - y), 80))
                         for side in (-1, 1) for end in (-1, 1))
        for center, size in boxes:
            yield Obstacle(station.name, compose(station.frame, pose(center)), np.asarray(size) / 2)


def payload_pose(tool, grip):
    x, y, z = grip
    return compose(tool, pose((y, -x, -z), (0, 0, 90)))


def plan_cycle(model, stations, tools, parts, nails, cancelled=lambda: False, progress=None):
    try:
        validate_saved_nails(parts, nails)
        steps, placed = make_sequence(parts, nails, stations)
    except ValueError as error:
        return Plan(error=str(error))
    plan = Plan(targets=len(steps))
    if progress is not None:
        progress[:] = [0, len(steps)]
    if not steps:
        plan.error = 'The current pallet has no wooden parts.'
        return plan
    kinematics = {name: Kinematics(model, stations[0].frame, tcp) for name, tcp in tools.items()}
    joints = np.deg2rad(model.home)
    obstacles = list(equipment(stations))
    carrying = None
    previous_contact = ''
    for step in steps:
        if cancelled():
            return plan
        robot = kinematics[step.tool]
        _, start = robot.forward(joints)
        warning = ''
        contact = (step.nail['parent_id'] if step.nail else step.part.id if step.part else '')

        def clearance(samples):
            for angles in samples:
                if cancelled():
                    return 'Simulation cancelled'
                frames, tool = robot.forward(angles)
                payload = (payload_pose(tool, carrying[1]), carrying[0]) if carrying else None
                blocked = check_collision(frames, tool, model.radii, obstacles, payload, contact or previous_contact,
                                          tool_size=27 if step.tool == 'nail gun' else 34)
                if blocked:
                    return blocked
            return ''

        try:
            samples = []
            if step.linear:
                distance = np.linalg.norm(step.target.position - start.position)
                slerp = Slerp([0, 1], type(start.rotation).concatenate([start.rotation, step.target.rotation]))
                current = joints
                for t in np.linspace(0, 1, max(4, int(distance / 35) + 2))[1:]:
                    target = Pose(start.position + t * (step.target.position - start.position), slerp(t))
                    updated, note = robot.inverse(target, current)
                    if np.max(np.abs(updated - current)) > .42:
                        raise ValueError('Cartesian move would change robot configuration abruptly.')
                    current = updated
                    warning = note or warning
                    samples.append(current)
                blockage = clearance(samples)
            else:
                blockage = ''
                for target, warning in robot.solutions(step.target, joints, alternatives=True):
                    count = max(5, int(np.max(np.abs(target - joints)) / .045) + 2)
                    candidate = list(np.linspace(joints, target, count)[1:])
                    blocked = clearance(candidate)
                    if not blocked:
                        samples, blockage = candidate, ''
                        break
                    blockage = blockage or blocked
            if blockage:
                raise ValueError(blockage)
            travel = np.max(np.sum(np.abs(np.diff([joints, *samples], axis=0)), axis=0))
            duration = max(.12, travel / 1.25, np.linalg.norm(step.target.position - start.position) / 460)
            duration += {'pick': .35, 'place': .25, 'tool': .8, 'fire': .18}.get(step.action, 0)
            joints = samples[-1]
            plan.operations.append(Operation(step, samples, float(duration), warning))
            if progress is not None:
                progress[0] = len(plan.operations)
            previous_contact = contact if step.action in ('place', 'fire') else ''
            if step.action == 'pick':
                carrying = (step.part, step.grip)
            elif step.action == 'place':
                part = step.part
                obstacles.append(Obstacle(part.name, placed[part.id],
                                          np.array([part.length, part.thickness, part.width]) / 2, part.id, part.cut_data))
                carrying = None
        except ValueError as error:
            plan.error = f'{step.label} · {error}'
            break
    return plan
