import QtQuick
import QtQuick3D
import PalletGeometry 1.0

Model {
    id: batch
    required property var nails
    required property var specification
    property real elevationScale: 1
    property real headScale: 1
    property list<InstanceListEntry> entries
    readonly property int renderedInstances: entries.length

    function syncEntries() {
        if (!nails) return
        let next = []
        for (let i = 0; i < nails.length; ++i) {
            const nail = nails[i]
            let entry = i < entries.length ? entries[i] : entryFactory.createObject(batch)
            entry.position = Qt.vector3d(nail.x, nail.y * elevationScale, nail.z)
            const length = Math.hypot(nail.nx, nail.ny, nail.nz)
            const nx = nail.nx / length, ny = nail.ny / length, nz = nail.nz / length
            // Preserve orientations of old side nails while accepting other stored normals.
            const pitch = Math.atan2(nz, ny) * 180 / Math.PI
            const roll = -Math.asin(Math.max(-1, Math.min(1, nx))) * 180 / Math.PI
            entry.eulerRotation = Qt.vector3d(pitch, 0, roll)
            next.push(entry)
        }
        for (let i = next.length; i < entries.length; ++i)
            entries[i].destroy()
        entries = next
    }
    onNailsChanged: if (entryFactory) syncEntries()
    onElevationScaleChanged: if (entryFactory) syncEntries()
    Component.onCompleted: syncEntries()

    Component {
        id: entryFactory
        InstanceListEntry {}
    }
    instancing: InstanceList { instances: batch.entries }
    geometry: NailGeometry {
        length: batch.specification.length
        diameter: batch.specification.diameter
        headDiameter: batch.specification.head_diameter
        headScale: batch.headScale
        headThickness: batch.specification.head_thickness || 0
        depth: batch.specification.depth
        headType: batch.specification.head_type
    }
    castsShadows: true
    receivesShadows: true
    receivesReflections: false
}
