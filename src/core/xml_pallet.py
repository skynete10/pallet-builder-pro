"""Read bottom-left, Z-up pallet templates into the application's Y-up model."""
import math
from uuid import uuid4
from xml.etree import ElementTree

from src.models.pallet import Component
from src.geometry.planar import projected_size


def save_pallet_xml(path, parts, *, name='Custom pallet'):
    """Write current model geometry in the template's bottom-left, Z-up format."""
    if not parts:
        raise ValueError('There are no pallet components to save.')
    for part in parts:
        values = [part[key] for key in ('length', 'width', 'thickness', 'x', 'y', 'z')]
        if not all(math.isfinite(v) for v in (*values, part.get('angle', 0))) or min(values[:3]) <= 0:
            raise ValueError('Pallet components must have positive, finite dimensions.')
    extents = [dict(part, **dict(zip(('length', 'width'), projected_size(
        part['length'], part['width'], part.get('angle', 0))))) for part in parts]
    bounds = [(min(p[pos] - p[dim]/2 for p in extents),
               max(p[pos] + p[dim]/2 for p in extents))
              for pos, dim in (('x', 'length'), ('z', 'width'), ('y', 'thickness'))]
    number = lambda value: format(value, '.15g')
    root = ElementTree.Element('pallet', name=name, version='1.0', units='mm',
                               verticalAxis='Z', origin='bottom-left')
    ElementTree.SubElement(root, 'dimensions', **{
        key: number(high-low) for key, (low, high) in zip(('length', 'width', 'height'), bounds)})
    layers = ElementTree.SubElement(root, 'layers', order='bottom-to-top')
    grouped = {}
    for part in parts:
        layer = part.get('layer', '')
        if layer not in ('bottom', 'top', 'crossboards', 'blocks', 'stringers'):
            layer = {'block': 'blocks', 'stringer': 'stringers', 'crossboard': 'crossboards'}.get(part['kind'], 'top')
        grouped.setdefault(layer, []).append(part)
    for layer_id, members in sorted(grouped.items(), key=lambda item: min(p['y']-p['thickness']/2 for p in item[1])):
        low = min(p['y']-p['thickness']/2 for p in members)
        high = max(p['y']+p['thickness']/2 for p in members)
        layer = ElementTree.SubElement(layers, 'layer', id=layer_id,
            type='blocks' if layer_id == 'blocks' else 'stringer' if layer_id == 'stringers' else 'top',
            z=number(low-bounds[2][0]), height=number(high-low))
        for part in members:
            angle = part.get('angle', 0)
            plan_length, plan_width = projected_size(part['length'], part['width'], angle)
            attrs = dict(id=part['id'], length=number(part['length']), width=number(part['width']),
                         height=number(part['thickness']), rotation=number(angle), material=part.get('material', 'pine'))
            if part.get('color'):
                attrs['color'] = part['color']
            # XML coordinates locate the minimum corner of the rotated bounds.
            for target, pos, span, (origin, _) in zip(('x', 'y', 'z'), ('x', 'z', 'y'),
                                                     (plan_length, plan_width, part['thickness']), bounds):
                attrs[target] = number(max(0, part[pos] - span / 2 - origin))
            ElementTree.SubElement(layer, 'object', **attrs)
    ElementTree.indent(root, space='  ')
    ElementTree.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


def load_pallet_xml(path):
    try:
        root = ElementTree.parse(path).getroot()
        if (root.tag != 'pallet' or root.get('units') != 'mm' or
                root.get('verticalAxis') != 'Z' or root.get('origin') != 'bottom-left'):
            raise ValueError('Expected a millimetre, Z-up, bottom-left pallet template.')
        dimensions = root.find('dimensions')
        if dimensions is None:
            raise ValueError('Template is missing dimensions.')
        length, width, height = (float(dimensions.attrib[name]) for name in ('length', 'width', 'height'))
        if not all(math.isfinite(v) and v > 0 for v in (length, width, height)):
            raise ValueError('Template dimensions must be positive finite values.')
        layers = root.find('layers')
        if layers is None:
            raise ValueError('Template is missing layers.')
        parts = []
        used_ids = set()
        for layer in layers.findall('layer'):
            layer_id = layer.attrib['id']
            layer_type = layer.attrib['type']
            if layer_id not in ('bottom', 'top', 'crossboards', 'blocks', 'stringers'):
                raise ValueError(f'Unsupported layer: {layer_id}')
            for obj in layer.findall('object'):
                source_id = obj.attrib['id']
                if source_id in used_ids:
                    raise ValueError(f'Duplicate object ID: {source_id}')
                used_ids.add(source_id)
                l, w, h = (float(obj.attrib[key]) for key in ('length', 'width', 'height'))
                x, y, z = (float(obj.attrib[key]) for key in ('x', 'y', 'z'))
                rotation = float(obj.get('rotation', '0'))
                if not all(math.isfinite(v) for v in (l, w, h, x, y, z, rotation)) or min(l, w, h) <= 0:
                    raise ValueError(f'Invalid geometry for object {source_id}.')
                angle = rotation % 360
                plan_length, plan_width = projected_size(l, w, angle)
                if x < 0 or y < 0 or z < 0 or x+plan_length > length+1e-6 or y+plan_width > width+1e-6 or z+h > height+1e-6:
                    raise ValueError(f'Object {source_id} extends outside the declared pallet dimensions.')
                if layer_id == 'bottom':
                    kind, label = 'board', 'Bottom board '
                elif layer_id == 'top':
                    kind, label = 'board', 'Top board '
                elif layer_id == 'crossboards':
                    kind, label = 'crossboard', 'Crossboard '
                elif layer_id == 'stringers':
                    kind, label = 'stringer', 'Stringer '
                elif layer_type == 'blocks':
                    kind, label = 'block', 'Block '
                else:
                    raise ValueError(f'Unsupported layer type: {layer_type}')
                number = sum(part.layer == layer_id for part in parts) + 1
                parts.append(Component(uuid4().hex, f'{label}{number}', kind, l, w, h,
                                       x+plan_length/2-length/2, z+h/2, y+plan_width/2-width/2,
                                       layer=layer_id, material=obj.get('material', 'pine'), angle=angle,
                                       color=obj.get('color', '')))
        if not parts:
            raise ValueError('The pallet template contains no objects.')
        return parts
    except (OSError, ElementTree.ParseError, KeyError, ValueError) as exc:
        raise ValueError(f'Cannot load pallet template {path}: {exc}') from exc
