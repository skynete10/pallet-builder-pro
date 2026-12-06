"""Read bottom-left, Z-up pallet templates into the application's Y-up model."""
import math
<<<<<<< HEAD
=======
import json
>>>>>>> 033156a (Update nail placement settings and improve UI design)
from uuid import uuid4
from xml.etree import ElementTree

from src.models.pallet import Component
<<<<<<< HEAD
from src.geometry.planar import projected_size


def save_pallet_xml(path, parts, *, name='Custom pallet'):
=======
from src.geometry.cutting import rotated_bounds
from src.core.nails import Nail, NailSettings
from src.core.nail_patterns import NailPattern


def save_pallet_xml(path, parts, *, name='Custom pallet', nails=(), nail_patterns=()):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    """Write current model geometry in the template's bottom-left, Z-up format."""
    if not parts:
        raise ValueError('There are no pallet components to save.')
    for part in parts:
        values = [part[key] for key in ('length', 'width', 'thickness', 'x', 'y', 'z')]
        if not all(math.isfinite(v) for v in (*values, part.get('angle', 0))) or min(values[:3]) <= 0:
            raise ValueError('Pallet components must have positive, finite dimensions.')
<<<<<<< HEAD
    extents = [dict(part, **dict(zip(('length', 'width'), projected_size(
        part['length'], part['width'], part.get('angle', 0))))) for part in parts]
    bounds = [(min(p[pos] - p[dim]/2 for p in extents),
               max(p[pos] + p[dim]/2 for p in extents))
              for pos, dim in (('x', 'length'), ('z', 'width'), ('y', 'thickness'))]
    number = lambda value: format(value, '.15g')
    root = ElementTree.Element('pallet', name=name, version='1.0', units='mm',
                               verticalAxis='Z', origin='bottom-left')
=======
    extents = {}
    for part in parts:
        local = rotated_bounds(part.get('cut_data', ''), (part['length'], part['thickness'], part['width']),
                               part.get('angle', 0))
        extents[part['id']] = [(part[pos] + local[axis][0], part[pos] + local[axis][1])
                               for pos, axis in (('x', 0), ('z', 2), ('y', 1))]
    bounds = [(min(spans[axis][0] for spans in extents.values()), max(spans[axis][1] for spans in extents.values()))
              for axis in range(3)]
    number = lambda value: format(value, '.15g')
    root = ElementTree.Element('pallet', name=name, version='1.0', units='mm',
                               verticalAxis='Z', origin='bottom-left')
    for axis, (lo, _) in zip(('X', 'Y', 'Z'), bounds):
        root.set(f'sceneMin{axis}', number(lo))
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    ElementTree.SubElement(root, 'dimensions', **{
        key: number(high-low) for key, (low, high) in zip(('length', 'width', 'height'), bounds)})
    layers = ElementTree.SubElement(root, 'layers', order='bottom-to-top')
    grouped = {}
    for part in parts:
        layer = part.get('layer', '')
<<<<<<< HEAD
        if layer not in ('bottom', 'top', 'crossboards', 'blocks', 'stringers'):
            layer = {'block': 'blocks', 'stringer': 'stringers', 'crossboard': 'crossboards'}.get(part['kind'], 'top')
        grouped.setdefault(layer, []).append(part)
    for layer_id, members in sorted(grouped.items(), key=lambda item: min(p['y']-p['thickness']/2 for p in item[1])):
        low = min(p['y']-p['thickness']/2 for p in members)
        high = max(p['y']+p['thickness']/2 for p in members)
=======
        if not layer:
            layer = {'block': 'blocks', 'stringer': 'stringers', 'crossboard': 'crossboards'}.get(part['kind'], 'top')
        grouped.setdefault(layer, []).append(part)
    for layer_id, members in sorted(grouped.items(), key=lambda item: min(extents[p['id']][2][0] for p in item[1])):
        low = min(extents[p['id']][2][0] for p in members)
        high = max(extents[p['id']][2][1] for p in members)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        layer = ElementTree.SubElement(layers, 'layer', id=layer_id,
            type='blocks' if layer_id == 'blocks' else 'stringer' if layer_id == 'stringers' else 'top',
            z=number(low-bounds[2][0]), height=number(high-low))
        for part in members:
            angle = part.get('angle', 0)
<<<<<<< HEAD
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
=======
            attrs = dict(id=part['id'], length=number(part['length']), width=number(part['width']),
                         height=number(part['thickness']), rotation=number(angle), material=part.get('material', 'pine'),
                         kind=part['kind'])
            if part.get('color'):
                attrs['color'] = part['color']
            # XML coordinates locate the minimum corner of the rotated bounds.
            for target, (minimum, _), (origin, _) in zip(('x', 'y', 'z'), extents[part['id']], bounds):
                attrs[target] = number(max(0, minimum - origin))
            obj = ElementTree.SubElement(layer, 'object', **attrs)
            if part.get('cut_data'):
                record = json.loads(part['cut_data'])
                cuts = ElementTree.SubElement(obj, 'cuts', stock=' '.join(map(number, record['stock'])))
                for operation in record['operations']:
                    ElementTree.SubElement(cuts, 'cut').text = json.dumps(operation, separators=(',', ':'))
    if nails:
        nail_data = ElementTree.SubElement(root, 'nails', coordinateSpace='parent-local')
        parents = {part['id'] for part in parts}
        for nail in nails:
            if nail.parent_id not in parents:
                continue
            values = {key: format(getattr(nail, key), '.17g') for key in
                      ('x', 'y', 'z', 'nx', 'ny', 'nz', 'length', 'diameter', 'head_diameter', 'depth')}
            if nail.head_thickness:
                values['head_thickness'] = format(nail.head_thickness, '.17g')
            direction = 'top' if nail.ny > .9 else 'bottom' if nail.ny < -.9 else 'side'
            entry = ElementTree.SubElement(nail_data, 'nail', id=nail.id, parent=nail.parent_id,
                                           direction=direction, headType=nail.head_type, **values)
            for layer in nail.connected_layers:
                ElementTree.SubElement(entry, 'layer', id=layer)
    profiles = [pattern for pattern in nail_patterns if all(layer in grouped for layer in pattern.settings.layer_ids)]
    if profiles:
        container = ElementTree.SubElement(root, 'nailPatterns')
        for pattern in profiles:
            settings = pattern.settings
            item = ElementTree.SubElement(
                container, 'pattern', direction=settings.direction, count=str(pattern.count),
                arrangement=pattern.arrangement, margin=number(pattern.margin), spacing=number(pattern.spacing),
                enabled=str(pattern.enabled).lower(), triangleOrientation=str(pattern.triangle_orientation),
                reverseTriangle=str(pattern.reverse_triangle).lower(), triangleOrder=str(pattern.triangle_precedence),
                length=number(settings.length), diameter=number(settings.diameter), head=number(settings.head),
                headThickness=number(settings.head_thickness), finalDepth=number(settings.final_depth),
                headType=settings.head_type, automatic=str(settings.automatic).lower(),
                preview=str(settings.preview).lower(),
            )
            for layer in settings.layer_ids:
                ElementTree.SubElement(item, 'layer', id=layer)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    ElementTree.indent(root, space='  ')
    ElementTree.ElementTree(root).write(path, encoding='utf-8', xml_declaration=True)


<<<<<<< HEAD
def load_pallet_xml(path):
=======
def load_pallet_xml(path, *, preserve_ids=False, include_nails=False, include_nail_patterns=False):
>>>>>>> 033156a (Update nail placement settings and improve UI design)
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
<<<<<<< HEAD
=======
        scene_x, scene_y, scene_z = (float(root.get(f'sceneMin{axis}', fallback)) if preserve_ids else fallback
                                     for axis, fallback in (('X', -length / 2), ('Y', -width / 2), ('Z', 0)))
        if not all(math.isfinite(v) for v in (scene_x, scene_y, scene_z)):
            raise ValueError('Project coordinates must have a finite origin.')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        layers = root.find('layers')
        if layers is None:
            raise ValueError('Template is missing layers.')
        parts = []
        used_ids = set()
<<<<<<< HEAD
        for layer in layers.findall('layer'):
            layer_id = layer.attrib['id']
            layer_type = layer.attrib['type']
            if layer_id not in ('bottom', 'top', 'crossboards', 'blocks', 'stringers'):
                raise ValueError(f'Unsupported layer: {layer_id}')
=======
        parent_ids = {}
        for layer in layers.findall('layer'):
            layer_id = layer.attrib['id']
            layer_type = layer.attrib['type']
            if not layer_id:
                raise ValueError('A layer ID is required.')
>>>>>>> 033156a (Update nail placement settings and improve UI design)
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
<<<<<<< HEAD
                plan_length, plan_width = projected_size(l, w, angle)
                if x < 0 or y < 0 or z < 0 or x+plan_length > length+1e-6 or y+plan_width > width+1e-6 or z+h > height+1e-6:
                    raise ValueError(f'Object {source_id} extends outside the declared pallet dimensions.')
                if layer_id == 'bottom':
=======
                cuts = obj.find('cuts')
                data = '' if cuts is None else json.dumps(dict(
                    stock=[float(value) for value in cuts.attrib['stock'].split()],
                    operations=[json.loads(entry.text or '') for entry in cuts.findall('cut')]), separators=(',', ':'))
                local_x, local_y, local_z = rotated_bounds(data, (l, h, w), angle)
                spans = [(coordinate, hi - lo, limit) for coordinate, (lo, hi), limit in
                         zip((x, y, z), (local_x, local_z, local_y), (length, width, height))]
                if any(coordinate < 0 or coordinate + span > limit + 1e-6 for coordinate, span, limit in spans):
                    raise ValueError(f'Object {source_id} extends outside the declared pallet dimensions.')
                kind = obj.get('kind')
                if kind is not None:
                    labels = {'board': {'bottom': 'Bottom board ', 'top': 'Top board '}.get(layer_id, 'Board '),
                              'crossboard': 'Crossboard ', 'block': 'Block ', 'stringer': 'Stringer '}
                    if kind not in labels:
                        raise ValueError(f'Unsupported object kind: {kind}')
                    label = labels[kind]
                elif layer_id == 'bottom':
>>>>>>> 033156a (Update nail placement settings and improve UI design)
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
<<<<<<< HEAD
                parts.append(Component(uuid4().hex, f'{label}{number}', kind, l, w, h,
                                       x+plan_length/2-length/2, z+h/2, y+plan_width/2-width/2,
                                       layer=layer_id, material=obj.get('material', 'pine'), angle=angle,
                                       color=obj.get('color', '')))
        if not parts:
            raise ValueError('The pallet template contains no objects.')
        return parts
    except (OSError, ElementTree.ParseError, KeyError, ValueError) as exc:
        raise ValueError(f'Cannot load pallet template {path}: {exc}') from exc
=======
                parts.append(Component(source_id if preserve_ids else uuid4().hex, f'{label}{number}', kind, l, w, h,
                                       x-local_x[0]+scene_x, z-local_y[0]+scene_z, y-local_z[0]+scene_y,
                                       layer=layer_id, material=obj.get('material', 'pine'), angle=angle,
                                       color=obj.get('color', ''), cut_data=data))
                parent_ids[source_id] = parts[-1].id
        if not parts:
            raise ValueError('The pallet template contains no objects.')
        if include_nails or include_nail_patterns:
            payload = [parts]
            if include_nails:
                payload.append(_load_nails(root.find('nails'), parent_ids))
            if include_nail_patterns:
                payload.append(_load_nail_patterns(root.find('nailPatterns'), {part.layer for part in parts}))
            return tuple(payload)
        return parts
    except (OSError, ElementTree.ParseError, KeyError, TypeError, ValueError) as exc:
        raise ValueError(f'Cannot load pallet template {path}: {exc}') from exc


def _load_nails(container, parent_ids):
    if container is None:
        return []
    if container.get('coordinateSpace') != 'parent-local':
        raise ValueError('Unsupported nail coordinate space.')
    nails, identifiers = [], set()
    for entry in container.findall('nail'):
        identifier = entry.attrib['id']
        if not identifier or identifier in identifiers or entry.attrib['parent'] not in parent_ids:
            raise ValueError('Invalid nail identifier or parent component.')
        identifiers.add(identifier)
        scalars = {key: float(entry.attrib[key]) for key in
                   ('x', 'y', 'z', 'nx', 'ny', 'nz', 'length', 'diameter', 'head_diameter', 'depth')}
        scalars['head_thickness'] = float(entry.get('head_thickness', 0))
        head_type = entry.attrib['headType']
        if (not all(math.isfinite(value) for value in scalars.values())
                or not 0 < scalars['depth'] <= scalars['length']
                or not 0 < scalars['diameter'] <= scalars['head_diameter']
                or scalars['head_thickness'] < 0
                or head_type not in ('flat', 'round', 'countersunk')
                or math.hypot(scalars['nx'], scalars['ny'], scalars['nz']) <= 1e-8):
            raise ValueError('Invalid nail dimensions or direction.')
        nails.append(Nail(identifier, parent_ids[entry.attrib['parent']], head_type=head_type,
                          connected_layers=tuple(layer.attrib['id'] for layer in entry.findall('layer')), **scalars))
    return nails


def _load_nail_patterns(container, layer_ids):
    if container is None:
        return {}
    result = {}

    def flag(item, name, default=True):
        value = item.get(name, str(default).lower())
        if value not in ('true', 'false'):
            raise ValueError(f'Invalid nail pattern flag: {name}.')
        return value == 'true'

    for item in container.findall('pattern'):
        direction = item.attrib['direction']
        zones = tuple(layer.attrib['id'] for layer in item.findall('layer'))
        key = direction, zones
        count = int(item.attrib['count'])
        orientation = int(item.get('triangleOrientation', '1'))
        precedence = int(item.get('triangleOrder', '0'))
        arrangement = item.attrib['arrangement']
        values = {name: float(item.attrib[name]) for name in
                  ('length', 'diameter', 'head', 'finalDepth', 'margin', 'spacing')}
        thickness = float(item.get('headThickness', 0))
        head_type = item.get('headType', 'flat')
        if (key in result or direction not in ('top', 'bottom') or len(zones) not in (2, 3)
                or len(set(zones)) != len(zones) or not set(zones) <= layer_ids or not 1 <= count <= 100
                or precedence < 0 or orientation not in (1, 2) or arrangement not in ('horizontal', 'vertical', 'triangle')
                or not all(math.isfinite(v) for v in (*values.values(), thickness))
                or any(values[k] <= 0 for k in ('length', 'diameter', 'head', 'finalDepth'))
                or min(thickness, values['margin'], values['spacing']) < 0
                or head_type not in ('flat', 'round', 'countersunk')):
            raise ValueError('Invalid nail pattern settings.')
        settings = NailSettings(direction, zones, values['length'], values['diameter'], values['head'],
                                values['finalDepth'], flag(item, 'automatic'), flag(item, 'preview'),
                                head_type, thickness)
        result[key] = NailPattern(settings, count, arrangement, values['margin'], flag(item, 'enabled', False),
                                  values['spacing'], orientation, flag(item, 'reverseTriangle'), precedence)
    return result
>>>>>>> 033156a (Update nail placement settings and improve UI design)
