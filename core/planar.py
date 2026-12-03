"""Plan geometry in the application's X/Z plane."""

from math import cos, radians, sin


def rotate_xz(x, z, angle):
    if not angle:
        return x, z
    c, s = cos(radians(angle)), sin(radians(angle))
    return c * x - s * z, s * x + c * z


def projected_size(length, width, angle):
    c, s = map(abs, rotate_xz(1, 0, angle))
    return c * length + s * width, s * length + c * width


def overlap_plan(a, b, minimum=1e-7):
    """Test oriented rectangles on the axes of both objects."""
    if not (a.angle or b.angle):
        return ((a.length + b.length) / 2 - abs(a.x - b.x) > minimum and
                (a.width + b.width) / 2 - abs(a.z - b.z) > minimum)
    for frame, other in ((a, b), (b, a)):
        x, z = rotate_xz(other.x - frame.x, other.z - frame.z, -frame.angle)
        length, width = projected_size(other.length, other.width, other.angle - frame.angle)
        if ((frame.length + length) / 2 - abs(x) <= minimum or
                (frame.width + width) / 2 - abs(z) <= minimum):
            return False
    return True


def rotate_parts(parts, angle, center_x=0, center_z=0):
    for part in parts:
        x, z = rotate_xz(part.x - center_x, part.z - center_z, angle)
        part.x, part.z = x + center_x, z + center_z
        part.angle = (part.angle + angle) % 360
