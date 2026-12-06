"""Approach and retract along the saved insertion axis, including underside nails."""
import numpy as np
from scipy.spatial.transform import Rotation
from src.core.nails import NailSettings, NailingAssembly
from .kinematics import Pose, compose



def validate_saved_nails(parts, nails):
    if not nails:
        return
    assembly = NailingAssembly(parts)
    for index, nail in enumerate(nails, 1):
        if nail['parent_id'] not in assembly.parts:
            raise ValueError(f'Nail {index} has no attached wooden object.')
        normal = np.array([nail['nx'], nail['ny'], nail['nz']], dtype=float)
        if not np.all(np.isfinite(normal)) or np.linalg.norm(normal) < .01:
            raise ValueError(f'Nail {index} has an invalid insertion axis.')
        layers = tuple(nail.get('connected_layers') or ())
        if not layers:
            continue
        settings = NailSettings('top' if normal[1] > 0 else 'bottom', layers, nail['length'],
                                nail['diameter'], nail['head_diameter'], .01, automatic=False)
        try:
            assembly.resolve(nail['parent_id'], nail['x'], nail['y'], nail['z'], nail['ny'],
                             settings, require_visible=False)
        except ValueError as error:
            raise ValueError(f'Nail {index} is no longer valid: {error}') from error

def nail_steps(nails, fixture, datum):
    for index, nail in enumerate(nails, 1):
        normal = np.array([nail['nx'], nail['ny'], nail['nz']], dtype=float)
        normal /= np.linalg.norm(normal)
        axis = -normal
        guide = np.array((0, 0, 1) if abs(axis[2]) < .9 else (0, 1, 0))
        side = np.cross(guide, axis)
        side /= np.linalg.norm(side)
        rotation = Rotation.from_matrix(np.column_stack((axis, side, np.cross(axis, side))))
        underside = normal[1] < -.5
        if underside:
            # Turn the offset nail gun sideways so the forearm clears the underside.
            rotation *= Rotation.from_euler('x', 90, degrees=True)
        entry = np.array((nail['x'], nail['y'] - datum, nail['z']))
        name = f"Nail {index} · {'top' if normal[1] > .5 else 'bottom' if normal[1] < -.5 else 'side'}"
        clearance = 75 if underside else 125
        approach = compose(fixture.frame, Pose(entry + clearance * normal, rotation))
        contact = compose(fixture.frame, Pose(entry, rotation))
        if underside:
            aisle = entry.copy()
            aisle[0] = min(entry[0] - 140, -fixture.size[0] / 2 + 120)
            aisle[1] -= clearance
            transit = aisle.copy()
            transit[1] = max(450, entry[1] + 350)
            lift = aisle.copy()
            lift[1] = transit[1] + 140
            yield f'{name} / turn nail gun upward', compose(fixture.frame, Pose(lift, rotation)), '', nail
            yield f'{name} / underside clearance', compose(fixture.frame, Pose(aisle, rotation)), 'nail-infeed', nail
        yield f'{name} / approach', approach, 'nail-infeed' if underside else '', nail
        yield f'{name} · fire', contact, 'fire', nail
        yield f'{name} · retract', approach, 'nail-retract', nail
        if underside:
            yield f'{name} / exit underside', compose(fixture.frame, Pose(aisle, rotation)), 'nail-infeed', nail
            yield f'{name} / raise nail gun', compose(fixture.frame, Pose(lift, rotation)), 'nail-infeed', nail
