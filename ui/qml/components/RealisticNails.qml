import QtQuick
import QtQuick3D

Node {
    id: layer
    property var nails: []
    property var movingIds: []
    property real elevationScale: 1
    property real millimetersPerPixel: 0
    property real maximumHeadScale: 1

    function group(nails, movingIds) {
        const groups = new Map()
        for (const nail of nails) {
            if (!nail.visible || movingIds.indexOf(nail.parent_id) >= 0) continue
            const key = [nail.length, nail.diameter, nail.head_diameter,
                         nail.head_thickness || 0, nail.head_type, nail.depth].join("|")
            if (!groups.has(key)) groups.set(key, {specification: nail, nails: []})
            groups.get(key).nails.push(nail)
        }
        return Array.from(groups.values())
    }

    GalvanizedSteel { id: steel }
    Repeater3D {
        model: layer.group(layer.nails, layer.movingIds)
        delegate: NailInstanceBatch {
            required property var modelData
            objectName: "nailInstanceBatch"
            nails: modelData.nails
            specification: modelData.specification
            elevationScale: layer.elevationScale
            headScale: Math.min(layer.maximumHeadScale, Math.max(1,
                       Math.ceil(8 * 3.25 * layer.millimetersPerPixel / specification.head_diameter) / 8))
            materials: steel
        }
    }
}
