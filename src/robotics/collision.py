"""Conservative collision checks for sampled robot and payload trajectories."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from src.geometry.cutting import solid_for
import numpy as np


@dataclass(frozen=True)
class Obstacle:
    name: str
    pose: object
    half_size: np.ndarray
    part_id: str = ''
    cut_data: str = ''

    def hits(self, points, radius):
        local = self.pose.rotation.inv().apply(points - self.pose.position)
        delta = np.maximum(np.abs(local) - self.half_size, 0)
        nearby = np.sum(delta * delta, axis=-1) < radius * radius
        if not self.cut_data or not np.any(nearby):
            return np.any(nearby)
        shape = solid_for(self.cut_data, tuple(self.half_size * 2))
        return any(_solid_within(shape, point, radius) for point in local[nearby])

    def penetrated(self, points):
        local = self.pose.rotation.inv().apply(points - self.pose.position)
        inside = np.all(np.abs(local) < self.half_size - 1, axis=-1)
        if not self.cut_data or not np.any(inside):
            return np.any(inside)
        shape = solid_for(self.cut_data, tuple(self.half_size * 2))
        return any(_solid_within(shape, point, 0) for point in local[inside])


def _solid_within(shape, point, radius):
    from cadquery import Vector, Vertex

    vector = Vector(*point)
    return shape.isInside(vector, 1e-5) or (radius > 0 and shape.distance(Vertex.makeVertex(*point)) < radius)


@lru_cache(maxsize=100)
def payload_points(sizes, cut_data):
    axes = [np.linspace(-size / 2, size / 2, max(3, int(size / 40) + 2)) for size in sizes]
    points = np.asarray(list(product(*axes)))
    if cut_data:
        # Include cut-face mesh vertices even when the stock grid misses thin remaining material.
        from src.geometry.cutting import cut_mesh

        shape = solid_for(cut_data, sizes)
        points = np.array([*(p for p in points if _solid_within(shape, p, 0)), *cut_mesh(cut_data, sizes)])
    return points


def check_collision(frames, tool, radii, obstacles, carrying=None, contact_id='', tool_size=34):
    origins = np.array([frame.position for frame in frames] + [tool.position])
    links = []
    for index, (start, end) in enumerate(zip(origins, origins[1:])):
        radius = radii[index] if index < len(radii) else tool_size
        if np.linalg.norm(end - start) < .1:
            links.append((index, np.array([start]), radius))
            continue
        count = max(3, int(np.linalg.norm(end - start) / max(8, radius * .5)) + 1)
        last = .75 if index == len(radii) else 1
        points = start + np.linspace(.05, last, count)[:, None] * (end - start)
        links.append((index, points, radius))
        if index and min(points[:, 1]) < radius:
            return 'Robot or tool intersects the floor'
        for obstacle in obstacles:
            if index == len(radii) and contact_id and obstacle.part_id == contact_id:
                continue
            if obstacle.hits(points, radius):
                return f'{"Tool" if index == len(radii) else f"Robot link {index + 1}"} intersects {obstacle.name}'
    for i, a, ar in links:
        for j, b, br in links:
            if j - i < 3 or np.linalg.norm(origins[j] - origins[i + 1]) < ar + br:
                continue
            if np.any(np.sum((a[:, None] - b[None, :]) ** 2, axis=-1) < (ar + br) ** 2):
                return f'Robot self-collision between links {i + 1} and {j + 1}'
    if carrying:
        transform, part = carrying
        # Sample the whole footprint, including interior edges where fixtures can enter the payload.
        local = payload_points((part.length, part.thickness, part.width), part.cut_data)
        sampled = transform.position + transform.rotation.apply(local)
        if min(sampled[:, 1]) < -.1:
            return 'Workpiece intersects the floor'
        for obstacle in obstacles:
            if obstacle.penetrated(sampled):
                return f'Workpiece intersects {obstacle.name}'
    return ''
