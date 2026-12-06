import QtQuick
import QtQuick3D
import "../components"
import PalletGeometry 1.0

Item {
    id: root
    readonly property var scene: simulationState.frame
    property real yaw: -35
    property real pitch: -24
    property real distance: 4050
    property real panX: 0
    property real panY: 0

    function vector(p) { return Qt.vector3d(p[0], p[1], p[2]) }
    function orientation(q) { return Qt.quaternion(q[3], q[0], q[1], q[2]) }
    function aim(a, b) {
        const delta = b.minus(a)
        if (delta.length() < 0.01) return Qt.quaternion(1, 0, 0, 0)
        const direction = delta.normalized()
        if (direction.y < -0.99999) return Qt.quaternion(0, 1, 0, 0)
        const w = Math.sqrt((1 + direction.y) / 2)
        return Qt.quaternion(w, direction.z / (2 * w), 0, -direction.x / (2 * w))
    }

    View3D {
        id: view
        anchors.fill: parent
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: "#09182a"
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }
        Node {
            position: Qt.vector3d(root.panX, 520 + root.panY, 0)
            eulerRotation.y: root.yaw
            Node {
                eulerRotation.x: root.pitch
                PerspectiveCamera { z: root.distance; clipFar: 25000; clipNear: 10 }
            }
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(-51, -32, 0)
            brightness: 1.35
            ambientColor: "#a0b1cc"
            castsShadow: true
        }
        DirectionalLight { eulerRotation: Qt.vector3d(-28, 120, 0); brightness: 0.65; color: "#91beff" }

        PrincipledMaterial { id: steel; baseColor: "#38516b"; metalness: 0.43; roughness: 0.43 }
        PrincipledMaterial { id: orange; baseColor: "#ed631f"; metalness: 0.18; roughness: 0.34 }
        PrincipledMaterial { id: joint; baseColor: "#263847"; metalness: 0.62; roughness: 0.38 }
        PrincipledMaterial { id: fastener; baseColor: "#a3e3eb"; metalness: 0.65; roughness: 0.36 }
        Model {
            source: "#Cube"
            y: -14
            scale: Qt.vector3d(85, 0.26, 85)
            materials: PrincipledMaterial { baseColor: "#15283c"; roughness: .84 }
        }
        Repeater3D {
            model: 29
            delegate: Node {
                required property int index
                Model { source: "#Cube"; x: (index - 14) * 250; scale: Qt.vector3d(.012, .01, 70); materials: steel; castsShadows: false }
                Model { source: "#Cube"; z: (index - 14) * 250; scale: Qt.vector3d(70, .01, .012); materials: steel; castsShadows: false }
            }
        }
        Repeater3D {
            model: simulationState.cell.benches || []
            delegate: Model {
                required property var modelData
                source: "#Cube"
                position: root.vector(modelData.p)
                rotation: root.orientation(modelData.q)
                scale: root.vector(modelData.size).times(0.01)
                materials: steel
            }
        }
        Model {
            visible: simulationState.cell.base !== undefined
            source: "#Cylinder"
            position: visible ? root.vector(simulationState.cell.base).plus(Qt.vector3d(0, 68, 0)) : Qt.vector3d(0, 0, 0)
            scale: Qt.vector3d(3.8, 1.4, 3.8)
            materials: joint
        }
        Repeater3D {
            model: root.scene.links || []
            delegate: Node {
                required property var modelData
                readonly property vector3d first: root.vector(modelData.a)
                readonly property vector3d second: root.vector(modelData.b)
                Model {
                    visible: !modelData.mesh && second.minus(first).length() > 1
                    source: "#Cylinder"
                    position: first.plus(second).times(.5)
                    rotation: root.aim(first, second)
                    scale: Qt.vector3d(modelData.r * .017, second.minus(first).length() / 100, modelData.r * .017)
                    materials: orange
                }
                Model {
                    visible: !modelData.mesh
                    source: "#Sphere"
                    position: second
                    scale: Qt.vector3d(modelData.r * .022, modelData.r * .022, modelData.r * .022)
                    materials: joint
                }
                Model {
                    visible: !!modelData.mesh
                    source: modelData.mesh || "#Cube"
                    position: second
                    rotation: root.orientation(modelData.q)
                    materials: orange
                }
            }
        }
        Model {
            visible: root.scene.tip !== undefined
            readonly property vector3d a: visible ? root.vector(root.scene.flange) : Qt.vector3d(0, 0, 0)
            readonly property vector3d b: visible ? root.vector(root.scene.tip) : Qt.vector3d(0, 0, 0)
            source: root.scene.tool === "gripper" ? "#Cube" : "#Cylinder"
            position: a.plus(b).times(.5)
            rotation: root.aim(a, b)
            scale: Qt.vector3d(.48, b.minus(a).length() / 100, .48)
            materials: fastener
        }
        Repeater3D {
            model: simulationState.assembly.wood || []
            delegate: Model {
                required property var modelData
                position: root.vector(modelData.p)
                rotation: root.orientation(modelData.q)
                geometry: BeveledBoard {
                    length: modelData.length
                    width: modelData.width
                    thickness: modelData.thickness
                    cutData: modelData.cut_data || ""
                }
                materials: PrincipledMaterial { baseColor: modelData.color || "#cda377"; roughness: .65 }
            }
        }
        Model {
            readonly property var payload: root.scene.payload || ({})
            visible: payload.p !== undefined
            position: visible ? root.vector(payload.p) : Qt.vector3d(0, 0, 0)
            rotation: visible ? root.orientation(payload.q) : Qt.quaternion(1, 0, 0, 0)
            geometry: BeveledBoard {
                length: payload.length || 1
                width: payload.width || 1
                thickness: payload.thickness || 1
                cutData: payload.cut_data || ""
            }
            materials: PrincipledMaterial { baseColor: payload.color || "#cda377"; roughness: .65 }
        }
        RealisticNails { nails: simulationState.assembly.fasteners || [] }
    }

    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        property real px
        property real py
        onPressed: event => { px = event.x; py = event.y }
        onPositionChanged: event => {
            if (pressedButtons & Qt.LeftButton) {
                root.yaw -= (event.x - px) * .36
                root.pitch = Math.max(-88, Math.min(80, root.pitch - (event.y - py) * .32))
            } else if (pressedButtons & Qt.MiddleButton) {
                root.panX -= (event.x - px) * root.distance / 700
                root.panY += (event.y - py) * root.distance / 700
            }
            px = event.x
            py = event.y
        }
        onWheel: event => root.distance = Math.max(450, Math.min(11500, root.distance * Math.exp(-event.angleDelta.y / 980)))
    }
    Row {
        anchors { left: parent.left; bottom: parent.bottom; margins: 14 }
        spacing: 16
        Repeater {
            model: simulationState.cell.stationLabels || []
            delegate: Text {
                required property var modelData
                text: modelData.name
                color: "#a4c6de"
            }
        }
    }
}
