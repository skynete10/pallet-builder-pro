import QtQuick
import QtQuick3D
import PalletGeometry 1.0

Rectangle {
    id: root
    color: "#071c30"
    border.color: "#24547a"
    radius: 9
    property var part: ({})
    property var removed: []
    property real yaw: -35
    property real pitch: -28
    property real distance: 800
    property vector3d target: Qt.vector3d(0, 0, 0)
    property vector3d pan: Qt.vector3d(0, 0, 0)
    property url woodTexture
    property bool drawMode: false
    property vector3d planeX: Qt.vector3d(1, 0, 0)
    property vector3d planeY: Qt.vector3d(0, 0, -1)
    property vector3d planeNormal: Qt.vector3d(0, 1, 0)
    property real planeHeight: 0
    signal sketch(string phase, real x, real y, bool manual)

    function orient(face) {
        yaw = {"Front": 0, "Back": 180, "Right": 90, "Left": -90, "Top": 0, "Bottom": 0, "ISO": -35}[face]
        pitch = face === "Top" ? -90 : face === "Bottom" ? 90 : face === "ISO" ? -28 : 0
        pan = Qt.vector3d(0, 0, 0)
    }

    View3D {
        id: viewport
        anchors.fill: parent
        anchors.margins: 2
        environment: SceneEnvironment { backgroundMode: SceneEnvironment.Transparent; antialiasingMode: SceneEnvironment.MSAA }
        Node {
            position: root.target.plus(root.pan)
            eulerRotation.y: root.yaw
            Node {
                eulerRotation.x: root.pitch
                PerspectiveCamera { id: camera; z: root.distance; fieldOfView: 38; clipFar: 100000 }
            }
        }
        camera: camera
        DirectionalLight { eulerRotation: Qt.vector3d(-42, -32, 0); brightness: 1.35; ambientColor: "#838b95" }
        DirectionalLight { eulerRotation: Qt.vector3d(40, 145, 0); brightness: .55 }
        Model {
            visible: !!root.part.id
            geometry: BeveledBoard {
                length: root.part.length || 1
                width: root.part.width || 1
                thickness: root.part.thickness || 1
                cutData: root.part.cut_data || ""
            }
            materials: PrincipledMaterial {
                baseColor: root.part.color || "#f4d4a8"
                baseColorMap: root.part.material === "solid" ? null : grain
                roughness: .65
                Texture { id: grain; source: root.woodTexture; tilingModeHorizontal: Texture.Repeat; tilingModeVertical: Texture.Repeat }
            }
        }
        Model {
            visible: root.removed.length > 0
            opacity: .46
            geometry: BeveledBoard { meshData: root.removed }
            materials: PrincipledMaterial { baseColor: "#ff4059"; lighting: PrincipledMaterial.NoLighting }
        }
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
            hoverEnabled: root.drawMode
            cursorShape: root.drawMode && (!pressed || drawing) ? Qt.CrossCursor : pressed ? Qt.ClosedHandCursor : Qt.OpenHandCursor
            property real lastX
            property real lastY
            property bool drawing: false
            function sendSketch(phase, mouse) {
                const origin = camera.scenePosition
                const ray = viewport.mapTo3DScene(Qt.vector3d(mouse.x, mouse.y, 1)).minus(origin).normalized()
                const denominator = ray.dotProduct(root.planeNormal)
                if (Math.abs(denominator) < .05) return
                const distance = (root.planeHeight - origin.dotProduct(root.planeNormal)) / denominator
                if (distance <= 0) return
                const hit = origin.plus(ray.times(distance))
                root.sketch(phase, hit.dotProduct(root.planeX), hit.dotProduct(root.planeY),
                            Boolean(mouse.modifiers & Qt.AltModifier))
            }
            onPressed: function(mouse) {
                lastX = mouse.x; lastY = mouse.y
                drawing = root.drawMode && mouse.button === Qt.LeftButton && !(mouse.modifiers & Qt.ShiftModifier)
                if (drawing) sendSketch("press", mouse)
            }
            onPositionChanged: function(mouse) {
                if (drawing || (!pressed && root.drawMode)) { sendSketch("move", mouse); return }
                if (!pressed) return
                const dx = mouse.x - lastX, dy = mouse.y - lastY
                if (pressedButtons & (Qt.MiddleButton | Qt.RightButton)) {
                    const factor = root.distance / Math.max(250, height)
                    const angle = root.yaw * Math.PI / 180
                    root.pan = root.pan.plus(Qt.vector3d(-dx * Math.cos(angle) * factor, dy * factor,
                                                       dx * Math.sin(angle) * factor))
                } else {
                    root.yaw -= dx * .5
                    root.pitch = Math.max(-90, Math.min(90, root.pitch - dy * .5))
                }
                lastX = mouse.x; lastY = mouse.y
            }
            onReleased: function(mouse) {
                if (drawing) sendSketch("release", mouse)
                drawing = false
            }
            onDoubleClicked: function(mouse) {
                if (root.drawMode && mouse.button === Qt.LeftButton) sendSketch("double", mouse)
            }
            onCanceled: { drawing = false }
            onWheel: function(wheel) { root.distance = Math.max(5, Math.min(70000, root.distance * (wheel.angleDelta.y > 0 ? .85 : 1.18))) }
        }
    }
}
