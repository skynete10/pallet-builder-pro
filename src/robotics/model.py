"""Local six-axis robot descriptions with optional licensed link meshes."""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class RobotModel:
    name: str
    offsets: tuple
    axes: tuple
    limits: tuple
    radii: tuple
    meshes: tuple = (None,) * 6
    home: tuple = (0, 75, -120, 0, 45, 0)


DEFAULT = RobotModel(
    'Generic six-axis industrial robot',
    ((0, 380, 0), (120, 240, 0), (1050, 0, 0), (960, 0, 0), (0, 0, 0), (135, 0, 0)),
    ((0, 1, 0), (0, 0, 1), (0, 0, 1), (1, 0, 0), (0, 0, 1), (1, 0, 0)),
    ((-175, 175), (-125, 130), (-165, 150), (-300, 300), (-210, 210), (-360, 360)),
    (135, 108, 83, 62, 54, 35),
)


def load_model(filename):
    """Load a user-supplied mm/Y-up JSON description, with optional Qt Quick 3D .mesh per joint."""
    path = Path(filename)
    data = json.loads(path.read_text(encoding='utf-8-sig'))
    if not str(data.get('license', '')).strip():
        raise ValueError('Include the model license or permission reference in the license field.')
    arrays = {key: np.asarray(data[key], dtype=float) for key in ('offsets', 'axes', 'limits', 'radii', 'home')}
    shapes = {'offsets': (6, 3), 'axes': (6, 3), 'limits': (6, 2), 'radii': (6,), 'home': (6,)}
    if any(arrays[key].shape != shape or not np.isfinite(arrays[key]).all() for key, shape in shapes.items()):
        raise ValueError('The model must define six finite joint offsets, axes, limits, radii and home angles.')
    norms = np.linalg.norm(arrays['axes'], axis=1)
    lower, upper = arrays['limits'].T
    if (min(norms) < 1e-8 or min(arrays['radii']) <= 0 or np.any(lower >= upper)
            or np.any(arrays['home'] < lower) or np.any(arrays['home'] > upper)):
        raise ValueError('Check joint axes, limits, home angles and positive link radii.')
    meshes = tuple((path.parent / value).resolve() if value else None for value in data.get('meshes', [None] * 6))
    if len(meshes) != 6 or any(mesh and (mesh.suffix.lower() != '.mesh' or not mesh.is_file()) for mesh in meshes):
        raise ValueError('Provide six mesh entries, each null or an existing Qt Quick 3D .mesh file.')
    return RobotModel(str(data.get('name') or path.stem), arrays['offsets'], arrays['axes'] / norms[:, None],
                      arrays['limits'], arrays['radii'], meshes, arrays['home'])

