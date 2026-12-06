import QtQuick
import QtQuick3D
import QtQuick.Controls
import "../components"
import PalletGeometry 1.0

Rectangle {
    id: root
    color: uiTheme.sceneEdge
    radius: uiMetrics.panelRadius
    function caption(text) { let revision=viewerStrings.revision; return viewerStrings.translate(text) }
    property string activeTool: "select"
    property string renderStyle: "Textured"
<<<<<<< HEAD
=======
    property url woodBaseColorSource: assetRoot + "materials/pine/wood_basecolor_realistic.png"
    property var layerPreview: []
    property bool showDimensions: false
    property bool smartPlacementActive: false
    property bool existingMoveActive: false
    onExistingMoveActiveChanged: if (existingMoveActive) fitTimer.stop()
    property var movingObjectIds: []
    readonly property bool placementPreviewActive: smartPlacementActive || existingMoveActive
    readonly property bool directMoveAvailable: !smartPlacementActive && !nailMode && sceneController &&
                                               sceneController.selectedIds.length > 0 &&
                                               ["select", "move", "rotate", "resize"].indexOf(activeTool) >= 0
    onDirectMoveAvailableChanged: if (!directMoveAvailable && existingMoveActive) existingDragEnded(false)
    property var smartPlacement: ({})
    property string smartPlacementHint: ""
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    property string orientation: "ISO"
    property bool cameraGesture: false
    property bool fitOnResize: true
    property string modelSignature: ""
    property var measureA: null
    property var measureB: null
    signal viewerAction(string action)
<<<<<<< HEAD
=======
    signal objectContextMenuRequested(string identifier)
    signal objectSelectionRequested(string identifier, bool toggle)
    signal smartRayRequested(string identifier, vector3d origin, vector3d direction, vector3d hitPoint, bool manual)
    signal smartDropRequested()
    signal smartPointerExited()
    signal existingDragStarted(string axis, vector3d origin, vector3d direction)
    signal existingDragSample(string identifier, vector3d origin, vector3d direction, vector3d hitPoint, real distance, bool manual)
    signal existingDragEnded(bool commit)
    signal existingFineRotate(real degrees)
    signal transformHoverChanged(string handle)

    function raySample(x, y) {
        let hit = view.pick(x, y)
        let data = hit.objectHit ? hit.objectHit.modelData : null
        let origin = camera.scenePosition
        let point = data ? hit.scenePosition : view.mapTo3DScene(Qt.vector3d(x, y, 1))
        return { identifier: data ? data.id : "", origin: origin, direction: point.minus(origin).normalized(), point: point }
    }
    function smartRayAt(x, y, manual) {
        const sample = raySample(x, y)
        root.smartRayRequested(sample.identifier, sample.origin, sample.direction, sample.point, manual)
    }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    Behavior on yaw { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    Behavior on pitch { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    Behavior on distance { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    Behavior on panX { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    Behavior on panY { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    property real panZ: 0
    Behavior on panZ { enabled: !root.cameraGesture; NumberAnimation { duration: 350; easing.type: Easing.InOutCubic } }
    function orient(name) {
        orientation = name
        yaw = name === "Right" ? 90 : name === "ISO" ? -35 : 0
<<<<<<< HEAD
        pitch = name === "Top" ? -90 : name === "ISO" ? -27 : 0
=======
        pitch = name === "Top" ? -90 : name === "Bottom" ? 90 : name === "ISO" ? -27 : 0
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    }
    onRenderStyleChanged: { if (mode !== "Exploded") mode = renderStyle === "Solid" ? "CAD" : "Realistic" }
    onModeChanged: { if (mode === "CAD") renderStyle = "Solid"; else if (mode === "Realistic" && renderStyle === "Solid") renderStyle = "Textured" }
    function fitCamera() {
        let b = palletBounds
        panX = (b.minX+b.maxX)/2; panZ = (b.minZ+b.maxZ)/2
        panY = b.bottom+(b.top-b.bottom)*.1
        let horizontalFov = 2*Math.atan(Math.tan(20*Math.PI/180)*Math.max(.25, width/Math.max(height,1)))
        let limitingFov = Math.min(40*Math.PI/180, horizontalFov)
        let radius = Math.sqrt(Math.pow(b.maxX-b.minX,2)+Math.pow(b.maxZ-b.minZ,2)+Math.pow(b.top-b.bottom,2))/2
        distance = Math.max(400, radius/Math.sin(limitingFov/2)*.93)
    }
<<<<<<< HEAD
    onWidthChanged: if (fitOnResize) fitTimer.restart()
    onHeightChanged: if (fitOnResize) fitTimer.restart()
=======
    onWidthChanged: if (fitOnResize && !existingMoveActive) fitTimer.restart()
    onHeightChanged: if (fitOnResize && !existingMoveActive) fitTimer.restart()
    onLayerPreviewChanged: if (fitOnResize && !cameraGesture) fitTimer.restart()
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    Timer { id: fitTimer; interval: 150; onTriggered: { root.fitCamera(); presentationProbe.scheduleUpdate() } }
    Timer { id: probeTimer; interval: 180; onTriggered: presentationProbe.scheduleUpdate() }
    Connections {
        target: sceneController
        function onPartsChanged() {
            root.measureA=null; root.measureB=null
            let signature = sceneController.parts.map(p => p.id).join(',')
            if (signature !== root.modelSignature) { root.modelSignature=signature;fitTimer.restart() }
            else probeTimer.restart()
        }
    }
    Component.onCompleted: {
        modelSignature = sceneController ? sceneController.parts.map(p => p.id).join(',') : ""
        fitTimer.restart()
    }
    property real yaw: -35
    property real pitch: -27
    property real distance: 2200
    property real panX: 0
    property real panY: 70
    property string mode: "Realistic"
    property bool showGrid: false
    property bool showShadows: true
    property string interaction: "rotate"
    property bool nailMode: false
    property bool showNails: true
<<<<<<< HEAD
    property bool nailPreview: true
    property real nailLength: 50
    property real nailDiameter: 3
    property real nailHead: 6
    property real nailDepth: 50
    property string nailHeadType: "flat"
    property var nailHit: null
    property string nailError: ""
=======
    property real nailVisibilityScale: 1.75
    readonly property real nailMillimetersPerPixel: 2 * distance * Math.tan(20 * Math.PI / 180) / Math.max(1, height)
    property bool nailPreview: true
    property real nailHeadThickness: 1.2
    property var batchNailPreview: ({areas: [], nails: [], layers: []})
    property real nailDiameter: 3
    property real nailHead: 8
    property string nailHeadType: "flat"
    property var nailLayers: []
    property bool nailFromBottom: false
    property var nailPlacement: ({})
    property string nailHint: ""
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    signal cancelNails()
    // Components at the same height belong to the same visible layer.
    property var selectedLayerPart: {
        if (!sceneController || !sceneController.selectedId) return null
        return sceneController.parts.find(p => p.id === sceneController.selectedId && p.visible) || null
    }
    property string editingLayer: ""
    property var editingMemberIds: []
    property string environmentType: "Studio Floor"
    property bool tableVisible: false
    property real platformDiameter: 1600
    property real platformHeight: 65
    property real shadowIntensity: 55
    property real reflectionIntensity: 0.25
    property real lightingIntensity: 1.0
    property var palletBounds: {
        let parts = sceneController ? sceneController.parts.filter(p => p.visible) : []
<<<<<<< HEAD
        if (parts.length === 0) return {minX: -600, maxX: 600, minZ: -400, maxZ: 400, bottom: 0, top: 144}
        let b = {minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity, bottom: Infinity, top: -Infinity}
        for (let p of parts) {
=======
        for (let preview of layerPreview) parts.push(preview)
        if (parts.length === 0) return {minX: -600, maxX: 600, minZ: -400, maxZ: 400, bottom: 0, top: 144}
        let b = {minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity, bottom: Infinity, top: -Infinity}
        for (let p of parts) {
            if (p.cutBounds) {
                b.minX = Math.min(b.minX, p.x + p.cutBounds[0][0]); b.maxX = Math.max(b.maxX, p.x + p.cutBounds[0][1])
                b.minZ = Math.min(b.minZ, p.z + p.cutBounds[2][0]); b.maxZ = Math.max(b.maxZ, p.z + p.cutBounds[2][1])
                b.bottom = Math.min(b.bottom, p.y + p.cutBounds[1][0]); b.top = Math.max(b.top, p.y + p.cutBounds[1][1])
                continue
            }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            const angle = p.angle * Math.PI / 180
            const c = Math.abs(Math.cos(angle)), s = Math.abs(Math.sin(angle))
            const length = c * p.length + s * p.width, width = s * p.length + c * p.width
            b.minX = Math.min(b.minX, p.x - length / 2); b.maxX = Math.max(b.maxX, p.x + length / 2)
            b.minZ = Math.min(b.minZ, p.z - width / 2); b.maxZ = Math.max(b.maxZ, p.z + width / 2)
            b.bottom = Math.min(b.bottom, p.y - p.thickness / 2)
            b.top = Math.max(b.top, p.y + p.thickness / 2)
        }
        return b
    }
    function resetCamera() { orient("ISO"); fitCamera() }
    Canvas {
        id: background
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            let ctx=getContext('2d');ctx.reset()
            const glow = ctx.createRadialGradient(width * .48, height * .34, 0,
                                                  width * .48, height * .34, width * .65)
            glow.addColorStop(0, uiTheme.sceneLight)
            glow.addColorStop(.62, uiTheme.floor)
            glow.addColorStop(1, uiTheme.sceneEdge)
            ctx.fillStyle = glow
            const r = uiMetrics.panelRadius
            ctx.beginPath()
            ctx.moveTo(r, 0)
            ctx.arcTo(width, 0, width, height, r)
            ctx.arcTo(width, height, 0, height, r)
            ctx.arcTo(0, height, 0, 0, r)
            ctx.arcTo(0, 0, width, 0, r)
            ctx.fill()
        }
    }
<<<<<<< HEAD
    readonly property bool showPresentationFloor: environmentType !== "Transparent / No Ground"
=======
    readonly property bool showPresentationFloor: environmentType !== "Transparent / No Ground" &&
                                                  orientation !== "Bottom" && !(nailMode && nailFromBottom)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    readonly property bool showGlassPlatform: tableVisible && showPresentationFloor && mode !== "CAD"
    property real reflectionRadius: Math.sqrt(Math.pow(palletBounds.maxX-palletBounds.minX,2)+Math.pow(palletBounds.maxZ-palletBounds.minZ,2))*.64
    View3D {
        id: view
        objectName: "palletScene"
        anchors.fill: parent
        anchors.margins: 2
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
            temporalAAEnabled: true
            temporalAAStrength: .25
            aoStrength: 35
            aoDistance: 75
            aoSoftness: 70
        }
        Node {
            id: cameraTarget
            position: Qt.vector3d(root.panX, root.panY, root.panZ)
            eulerRotation.y: root.yaw
            Node {
                eulerRotation.x: root.pitch
                PerspectiveCamera { id: camera; z: root.distance; fieldOfView: 40; clipFar: 30000; clipNear: 1 }
            }
        }
        camera: camera
        DirectionalLight {
            eulerRotation: Qt.vector3d(-45, -35, 0)
            brightness: root.lightingIntensity * 1.24
            castsShadow: root.showShadows
            shadowFactor: root.shadowIntensity
            shadowFilter: 8
            shadowMapFar: Math.max(2500, root.reflectionRadius * 5)
            shadowMapQuality: Light.ShadowMapQualityHigh
            ambientColor: "#53575d"
        }
        DirectionalLight {
            eulerRotation: Qt.vector3d(-25, 135, 0)
            brightness: 0.49
            color: "#dceaff"
            castsShadow: false
        }
        ReflectionProbe {
            id: presentationProbe
            visible: root.showPresentationFloor && root.reflectionIntensity > 0
            position: Qt.vector3d((root.palletBounds.minX+root.palletBounds.maxX)/2, root.palletBounds.bottom+20, (root.palletBounds.minZ+root.palletBounds.maxZ)/2)
            quality: ReflectionProbe.High
            refreshMode: ReflectionProbe.FirstFrame
            timeSlicing: ReflectionProbe.IndividualFaces
            boxSize: Qt.vector3d(root.reflectionRadius*3,3000,root.reflectionRadius*3)
            parallaxCorrection: true
        }
        Model {
            objectName: "glass-platform"
            visible: root.showGlassPlatform
            source: "#Cylinder"
            position: Qt.vector3d((root.palletBounds.minX + root.palletBounds.maxX) / 2,
                                  root.palletBounds.bottom - root.platformHeight / 2,
                                  (root.palletBounds.minZ + root.palletBounds.maxZ) / 2)
            scale: Qt.vector3d(root.platformDiameter / 100, root.platformHeight / 100,
                               root.platformDiameter / 100)
            pickable: false
            castsShadows: false
            materials: PrincipledMaterial {
                baseColor: "#bce7f5"
                transmissionFactor: .88
                indexOfRefraction: 1.45
                roughness: .13
                specularAmount: .85
                clearcoatAmount: .8
            }
        }
        readonly property real floorY: root.palletBounds.bottom - (root.showGlassPlatform ? root.platformHeight + 1 : 1)
        readonly property bool reflectPallet: root.showPresentationFloor && !root.showGlassPlatform &&
                                             root.mode === "Realistic" &&
                                             root.renderStyle === "Textured" &&
                                             root.reflectionIntensity > 0 &&
                                             camera.scenePosition.y > floorY
        Model {
            visible: root.showPresentationFloor
            source: "#Rectangle"
            eulerRotation.x: -90
            y: view.floorY
            scale: Qt.vector3d(200, 200, 1)
            castsShadows: false
            receivesShadows: true
            materials: PrincipledMaterial {
                baseColor: uiTheme.floor
                opacity: root.showGlassPlatform ? 1 : .64
                roughness: .9
                specularAmount: .025
            }
        }
        Model {
            visible: root.showPresentationFloor && !root.showGlassPlatform && root.showShadows && root.mode === "Realistic"
            source: "#Rectangle"
            eulerRotation.x: -90
            position: Qt.vector3d((root.palletBounds.minX + root.palletBounds.maxX) / 2,
                                  view.floorY + .3,
                                  (root.palletBounds.minZ + root.palletBounds.maxZ) / 2)
            scale: Qt.vector3d((root.palletBounds.maxX - root.palletBounds.minX) * .009,
                               (root.palletBounds.maxZ - root.palletBounds.minZ) * .009, 1)
            castsShadows: false
            receivesShadows: false
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                opacity: Math.min(1, root.shadowIntensity / 75)
                baseColorMap: Texture {
                    sourceItem: Canvas {
                        width: 128
                        height: 128
                        visible: false
                        onPaint: {
                            const ctx = getContext("2d")
                            const shadow = ctx.createRadialGradient(64, 64, 0, 64, 64, 64)
                            shadow.addColorStop(0, "#aa020911")
                            shadow.addColorStop(.68, "#72020911")
                            shadow.addColorStop(1, "#00020911")
                            ctx.fillStyle = shadow
                            ctx.fillRect(0, 0, width, height)
                        }
                    }
                }
            }
        }
        Repeater3D {
            model: root.environmentType !== "Transparent / No Ground" ? 82 : 0
            delegate: Model {
                required property int index
                source: "#Cube"
                position: Qt.vector3d(index < 41 ? (index - 20) * 150 : 0,
                                      view.floorY + .5,
                                      index < 41 ? 0 : (index - 61) * 150)
                scale: index < 41 ? Qt.vector3d(.012, .004, 60) : Qt.vector3d(60, .004, .012)
                castsShadows: false
                receivesShadows: false
                opacity: root.environmentType === "Technical Grid" ? .58 : .38
                materials: PrincipledMaterial { baseColor: uiTheme.grid; lighting: PrincipledMaterial.NoLighting }
            }
        }
        Repeater3D {
            model: sceneController ? sceneController.parts : []
            delegate: Node {
                id: board
                required property var modelData
                required property int index
                readonly property bool highlighted: root.editingLayer !== ""
                    ? root.editingMemberIds.indexOf(modelData.id) !== -1
                    : sceneController && sceneController.selectedIds.indexOf(modelData.id) !== -1
<<<<<<< HEAD
                visible: modelData.visible
                opacity: board.highlighted || !root.selectedLayerPart || modelData.layer === root.selectedLayerPart.layer ? 1.0 : 0.3
                position: Qt.vector3d(modelData.x, modelData.y + (root.mode === "Exploded" ? modelData.y * 0.8 : 0), modelData.z)
=======
                readonly property bool supporting: Boolean(root.placementPreviewActive && root.smartPlacement.supportIds
                                                          && root.smartPlacement.supportIds.indexOf(modelData.id) !== -1)
                readonly property bool nailingTarget: root.nailMode && root.nailLayers.indexOf(modelData.layer) >= 0
                visible: modelData.visible && (!root.existingMoveActive || !root.smartPlacement.objects ||
                         root.movingObjectIds.indexOf(modelData.id) < 0)
                opacity: root.nailMode ? (board.nailingTarget ? 1 : .35) :
                         board.highlighted || board.supporting || !root.selectedLayerPart ||
                         modelData.layer === root.selectedLayerPart.layer ? 1.0 : 0.3
                position: Qt.vector3d(modelData.x, modelData.y * (root.mode === "Exploded" && !root.placementPreviewActive && !root.nailMode && !root.batchNailPreview.areas.length ? 1.8 : 1), modelData.z)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                eulerRotation.y: -modelData.angle
                Model {
                    property var modelData: board.modelData
                    opacity: root.renderStyle === "Wireframe" ? .025 : 1
                    pickable: true
                geometry: BeveledBoard {
                    id: woodGeometry
                    length: modelData.length
                    width: modelData.width
                    thickness: modelData.thickness
<<<<<<< HEAD
                }
                materials: PrincipledMaterial {
                    baseColor: board.highlighted ? "#83ecf1" : modelData.color ? modelData.color :
=======
                    cutData: modelData.cut_data || ""
                }
                materials: PrincipledMaterial {
                    baseColor: board.supporting ? "#59ffd8" : board.highlighted || board.nailingTarget ? "#83ecf1" : modelData.color ? modelData.color :
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                               (root.mode === "CAD" ? "#dfbd8d" :
                               (index % 3 === 0 ? "#fff5e8" : index % 3 === 1 ? "#f5e9d8" : "#ffffff"))
                    baseColorMap: root.mode === "CAD" || root.renderStyle === "Solid" || modelData.material === "solid" ? null : woodTexture
                    roughness: 0.57
                    metalness: 0
                    specularAmount: 0.3
                    Texture {
                        id: woodTexture
<<<<<<< HEAD
                        source: assetRoot + "materials/pine/wood_basecolor_realistic.png"
=======
                        source: root.woodBaseColorSource
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                        tilingModeHorizontal: Texture.Repeat
                        tilingModeVertical: Texture.Repeat
                        generateMipmaps: true
                        minFilter: Texture.Linear
                        magFilter: Texture.Linear
                        mipFilter: Texture.Linear
                        // Vary the sampled area so adjacent boards do not repeat identically.
                        positionV: (index % 5) * 0.19
                    }
                }
                }
                Model {
                    visible: view.reflectPallet
                    y: 2 * (view.floorY - board.y)
                    scale.y: -1
                    geometry: woodGeometry
                    pickable: false
                    castsShadows: false
                    receivesShadows: false
                    materials: PrincipledMaterial {
                        lighting: PrincipledMaterial.NoLighting
                        cullMode: Material.NoCulling
                        baseColor: "#bd9a75"
                        baseColorMap: woodTexture
                        opacity: Math.min(.22, root.reflectionIntensity * .40) *
                                 (1 - .62 * (modelData.y - root.palletBounds.bottom) /
                                  Math.max(1, root.palletBounds.top - root.palletBounds.bottom))
                    }
                }
                Model {
<<<<<<< HEAD
                    visible: root.renderStyle === "Wireframe" || board.highlighted
                    geometry: WireBoxGeometry {}
                    scale: Qt.vector3d(modelData.length,modelData.thickness,modelData.width)
                    castsShadows: false; receivesShadows: false; pickable: false
                    materials: PrincipledMaterial { baseColor: board.highlighted ? "#70F8FF" : "#76BED7"; lighting: PrincipledMaterial.NoLighting }
=======
                    visible: root.renderStyle === "Wireframe" || board.highlighted || board.supporting || board.nailingTarget
                    geometry: WireBoxGeometry {}
                    scale: Qt.vector3d(modelData.length,modelData.thickness,modelData.width)
                    position: modelData.cutLocalBounds ? Qt.vector3d(
                        (modelData.cutLocalBounds[0][0] + modelData.cutLocalBounds[0][1]) / 2,
                        (modelData.cutLocalBounds[1][0] + modelData.cutLocalBounds[1][1]) / 2,
                        (modelData.cutLocalBounds[2][0] + modelData.cutLocalBounds[2][1]) / 2) : Qt.vector3d(0, 0, 0)
                    castsShadows: false; receivesShadows: false; pickable: false
                    materials: PrincipledMaterial { baseColor: board.supporting ? "#59ffd8" : board.highlighted || board.nailingTarget ? "#70F8FF" : "#76BED7"; lighting: PrincipledMaterial.NoLighting }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                }
            }
        }
        Repeater3D {
<<<<<<< HEAD
            model: root.showNails && sceneController ? sceneController.nails : []
            delegate: Node {
                required property var modelData
                visible: modelData.visible
                position: Qt.vector3d(modelData.x, modelData.y + (root.mode === "Exploded" ? modelData.y * 0.8 : 0), modelData.z)
                eulerRotation: modelData.ny > 0.5 ? Qt.vector3d(0,0,0) : modelData.ny < -0.5 ? Qt.vector3d(180,0,0) : modelData.nx > 0.5 ? Qt.vector3d(0,0,-90) : modelData.nx < -0.5 ? Qt.vector3d(0,0,90) : modelData.nz > 0.5 ? Qt.vector3d(90,0,0) : Qt.vector3d(-90,0,0)
                Model {
                    geometry: NailGeometry {
                        length: modelData.length
                        diameter: modelData.diameter
                        headDiameter: modelData.head_diameter
                        headType: modelData.head_type
                        depth: modelData.depth
                    }
                    castsShadows: true
                    receivesShadows: true
                    materials: PrincipledMaterial {
                        baseColor: "#c7cdd2"
                        metalness: 1.0
                        roughness: 0.23
                    }
                }
            }
        }
        Model {
            visible: root.nailMode && root.nailPreview && root.nailHit !== null
            source: "#Sphere"
            position: root.nailHit ? root.nailHit.scenePosition : Qt.vector3d(0,0,0)
            scale: Qt.vector3d(root.nailHead / 100, root.nailHead / 100, root.nailHead / 100)
            opacity: 0.6
            materials: PrincipledMaterial { baseColor: root.nailError ? "#ff3030" : "#26f768" }
        }
        MouseArea {
=======
            model: root.layerPreview
            delegate: Model {
                required property var modelData
                position: Qt.vector3d(modelData.x, modelData.y * (root.mode === "Exploded" ? 1.8 : 1), modelData.z)
                eulerRotation.y: -modelData.angle
                pickable: false
                opacity: 0.48
                castsShadows: false
                geometry: BeveledBoard {
                    length: modelData.length
                    width: modelData.width
                    thickness: modelData.thickness
                }
                materials: PrincipledMaterial { baseColor: "#83ecf1" }
            }
        }
        Model {
            id: smartBoard
            property var draft: root.smartPlacement.board
            visible: root.smartPlacementActive && !!draft
            position: draft ? Qt.vector3d(draft.x, draft.y, draft.z) : Qt.vector3d(0, 0, 0)
            eulerRotation.y: draft ? -draft.angle : 0
            opacity: 0.60
            castsShadows: false
            receivesShadows: false
            pickable: false
            geometry: BeveledBoard {
                length: smartBoard.draft ? smartBoard.draft.length : 1
                width: smartBoard.draft ? smartBoard.draft.width : 1
                thickness: smartBoard.draft ? smartBoard.draft.thickness : 1
            }
            materials: PrincipledMaterial {
                lighting: PrincipledMaterial.NoLighting
                baseColor: root.smartPlacement.status === "valid" ? "#52f38a" :
                           root.smartPlacement.status === "warning" ? "#ffcd5c" : "#ff5667"
            }
        }
        Repeater3D {
            model: root.movingObjectIds
            delegate: Model {
                id: movedGhost
                required property string modelData
                property var draft: root.smartPlacement.objects ? root.smartPlacement.objects[modelData] : null
                visible: root.existingMoveActive && !!draft
                position: draft ? Qt.vector3d(draft.x, draft.y, draft.z) : Qt.vector3d(0, 0, 0)
                eulerRotation.y: draft ? -draft.angle : 0
                pickable: false
                opacity: 0.60
                castsShadows: false
                receivesShadows: false
                geometry: BeveledBoard {
                    length: movedGhost.draft ? movedGhost.draft.length : 1
                    width: movedGhost.draft ? movedGhost.draft.width : 1
                    thickness: movedGhost.draft ? movedGhost.draft.thickness : 1
                    cutData: movedGhost.draft ? movedGhost.draft.cut_data || "" : ""
                }
                materials: PrincipledMaterial {
                    lighting: PrincipledMaterial.NoLighting
                    baseColor: root.smartPlacement.status === "valid" ? "#52f38a" :
                               root.smartPlacement.status === "warning" ? "#ffcd5c" : "#ff5667"
                }
                Model {
                    pickable: false
                    castsShadows: false
                    receivesShadows: false
                    geometry: WireBoxGeometry {}
                    scale: movedGhost.draft ? Qt.vector3d(movedGhost.draft.length, movedGhost.draft.thickness,
                                                          movedGhost.draft.width) : Qt.vector3d(1, 1, 1)
                    materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: "#94f6ff" }
                }
            }
        }
        RealisticNails {
            millimetersPerPixel: root.nailMillimetersPerPixel
            maximumHeadScale: root.nailVisibilityScale
            nails: root.showNails && sceneController ? sceneController.nails : []
            movingIds: root.existingMoveActive && root.smartPlacement.objects ? root.movingObjectIds : []
            elevationScale: root.mode === "Exploded" && !root.placementPreviewActive &&
                            !root.nailMode && !root.batchNailPreview.areas.length ? 1.8 : 1
        }
        RealisticNails {
            nails: root.batchNailPreview.nails
            millimetersPerPixel: root.nailMillimetersPerPixel
            maximumHeadScale: root.nailVisibilityScale
        }
        Model {
            readonly property var draft: root.nailPlacement
            visible: root.nailMode && root.nailPreview && draft.x !== undefined
            position: visible ? Qt.vector3d(draft.x, draft.y, draft.z) : Qt.vector3d(0, 0, 0)
            eulerRotation.x: root.nailFromBottom ? 180 : 0
            pickable: false
            castsShadows: false
            opacity: root.nailPlacement.error ? .72 : 1
            receivesReflections: false
            geometry: NailGeometry {
                length: root.nailPlacement.length || 1
                diameter: root.nailDiameter
                headDiameter: root.nailHead
                headType: root.nailHeadType
                headThickness: root.nailHeadThickness
                depth: root.nailPlacement.depth || 1
            }
            materials: root.nailPlacement.error ? invalidNail : placementSteel
            GalvanizedSteel { id: placementSteel }
            PrincipledMaterial {
                id: invalidNail
                lighting: PrincipledMaterial.NoLighting
                baseColor: "#ff596d"
            }
        }
        MouseArea {
            id: sceneMouse
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
            hoverEnabled: true
            property real lastX
            property real lastY
            property bool moved: false
            property real startX
            property real startY
            property string dragId: ""
<<<<<<< HEAD
            onPressed: function(mouse) {
                lastX=mouse.x;lastY=mouse.y;startX=mouse.x;startY=mouse.y;moved=false;dragId=""
                root.cameraGesture=true
                if (mouse.button === Qt.LeftButton && !root.nailMode && ["move","rotate","resize"].indexOf(root.activeTool)>=0) {
                    let hit=view.pick(mouse.x,mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData && !(mouse.modifiers & Qt.ShiftModifier)) {
                        dragId=hit.objectHit.modelData.id
                        if (sceneController.selectedIds.indexOf(dragId) < 0) sceneController.select(dragId)
=======
            property bool smartPress: false
            property real smartX: -1
            property real smartY: -1
            property bool smartShift: false
            property bool existingGesture: false
            property bool existingStarted: false
            property string existingHandle: ""
            property var existingStartRay: null
            property var existingAxis: null
            property var existingPivot: null
            property var existingWorldPivot: null
            property real startAngle: 0
            property real startEdgeDistance: NaN
            property string transformHover: ""
            property real existingLastX: NaN
            property real existingLastY: NaN
            property bool existingLastManual: false

            function setTransformHover(value) {
                if (transformHover === value) return
                transformHover = value
                root.transformHoverChanged(value)
            }

            function objectAngle(sample, x, y) {
                if (existingWorldPivot && Math.abs(sample.direction.y) > .05) {
                    const t = (existingWorldPivot.y - sample.origin.y) / sample.direction.y
                    const xz = sample.origin.plus(sample.direction.times(t))
                    if (t > 0) return Math.atan2(xz.z - existingWorldPivot.z, xz.x - existingWorldPivot.x)
                }
                return Math.atan2(y - existingPivot.y, x - existingPivot.x)
            }

            function edgeDistance(sample) {
                if (!existingAxis || !existingAxis.world) return NaN
                const direction = existingAxis.direction
                const cosine = direction.dotProduct(sample.direction)
                const divisor = 1 - cosine * cosine
                if (divisor < .03) return NaN
                const offset = sample.origin.minus(existingAxis.world)
                return (offset.dotProduct(direction) - cosine * offset.dotProduct(sample.direction)) / divisor
            }

            function sampleExisting(mouse) {
                const manual = Boolean(mouse.modifiers & Qt.AltModifier)
                if (mouse.x === existingLastX && mouse.y === existingLastY && manual === existingLastManual) return
                existingLastX = mouse.x; existingLastY = mouse.y; existingLastManual = manual
                const sample = root.raySample(mouse.x, mouse.y)
                let amount = 0
                if (existingAxis) {
                    amount = ((mouse.x - startX) * existingAxis.x + (mouse.y - startY) * existingAxis.y) * existingAxis.units
                    const edge = edgeDistance(sample)
                    if (isFinite(edge) && isFinite(startEdgeDistance)) amount = edge - startEdgeDistance
                }
                else if (existingHandle === "quarter") {
                    const dx = mouse.x - startX, dy = mouse.y - startY
                    amount = 90 * Math.sign(Math.abs(dx) >= Math.abs(dy) ? dx : dy)
                }
                else if (existingHandle === "arc" && existingPivot)
                    amount = (objectAngle(sample, mouse.x, mouse.y) - startAngle) * 180 / Math.PI
                else if (existingPivot && (existingHandle === "rotate" || existingHandle === "fine")) {
                    const a = Math.atan2(startY - existingPivot.y, startX - existingPivot.x)
                    const b = Math.atan2(mouse.y - existingPivot.y, mouse.x - existingPivot.x)
                    amount = (b - a) * 180 / Math.PI
                }
                root.existingDragSample(sample.identifier, sample.origin, sample.direction, sample.point, amount,
                                        manual)
            }

            function updateSmart(mouse) {
                const manual = Boolean(mouse.modifiers & Qt.ShiftModifier)
                if (mouse.x === smartX && mouse.y === smartY && manual === smartShift) return
                smartX = mouse.x; smartY = mouse.y; smartShift = manual
                root.smartRayAt(mouse.x, mouse.y, manual)
            }
            function aimNail(mouse, drop) {
                const ray = root.raySample(mouse.x, mouse.y)
                root.nailPlacement = sceneController.aimPlannedNail(ray.origin, ray.direction, drop)
            }
            Connections {
                target: root
                function onSmartPlacementActiveChanged() { sceneMouse.smartX = -1; sceneMouse.smartY = -1 }
                function onExistingMoveActiveChanged() { sceneMouse.transformHover = "" }
                function onDirectMoveAvailableChanged() {
                    if (!root.directMoveAvailable) sceneMouse.setTransformHover("")
                }
            }
            onPressed: function(mouse) {
                smartPress = root.smartPlacementActive
                if (smartPress) { updateSmart(mouse); return }
                lastX=mouse.x;lastY=mouse.y;startX=mouse.x;startY=mouse.y;moved=false;dragId=""
                existingGesture = false; existingStarted = false
                existingLastX = NaN; existingLastY = NaN
                const transformTool = !root.nailMode && ["move", "rotate", "resize"].indexOf(root.activeTool) >= 0
                if (mouse.button === Qt.LeftButton && (root.directMoveAvailable || transformTool) &&
                        !(mouse.modifiers & Qt.ShiftModifier)) {
                    let handle = gizmo.handleAt(mouse.x, mouse.y)
                    const sample = root.raySample(mouse.x, mouse.y)
                    const selected = sceneController.selectedIds.indexOf(sample.identifier) >= 0
                    const groupResize = root.activeTool === "resize" && sceneController.selectedIds.length > 1
                    if (handle || root.existingMoveActive || (!groupResize && (selected || (transformTool && sample.identifier)))) {
                        if (!handle && !selected && !root.existingMoveActive)
                            root.objectSelectionRequested(sample.identifier, false)
                        if (!handle && root.activeTool === "resize" && !root.existingMoveActive && gizmo.selectedPart)
                            handle = gizmo.nearestResizeHandle(mouse.x, mouse.y)
                        existingGesture = true
                        existingHandle = handle || (root.activeTool === "rotate" && !root.existingMoveActive ? "quarter" : "")
                        existingStartRay = sample
                        existingAxis = handle.indexOf("resize-") === 0 ? gizmo.resizeInfo(handle) :
                                       ["x", "y", "z"].indexOf(handle) >= 0 ? gizmo.axisInfo(handle) : null
                        startEdgeDistance = edgeDistance(sample)
                        existingPivot = gizmo.visible ? gizmo.projectedCenter() : null
                        existingWorldPivot = gizmo.visible ? gizmo.center : null
                        startAngle = existingHandle === "arc" ? objectAngle(sample, mouse.x, mouse.y) : 0
                        if (handle) setTransformHover(gizmo.cursorFor(handle))
                        return
                    }
                }
                root.cameraGesture=true
                if (mouse.button === Qt.LeftButton && !root.nailMode && root.activeTool === "resize") {
                    let hit=view.pick(mouse.x,mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData && !(mouse.modifiers & Qt.ShiftModifier)) {
                        dragId=hit.objectHit.modelData.id
                        if (sceneController.selectedIds.indexOf(dragId) < 0)
                            root.objectSelectionRequested(dragId, false)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                    }
                }
            }
            onReleased: function(mouse) {
<<<<<<< HEAD
                root.cameraGesture=false
                if (dragId && moved) {
                    let dx=mouse.x-startX,dy=mouse.y-startY,scale=root.distance/900,angle=root.yaw*Math.PI/180
                    if(root.activeTool === "move") sceneController.transformSelected("move",(dx*Math.cos(angle)+dy*Math.sin(angle))*scale,(-dx*Math.sin(angle)+dy*Math.cos(angle))*scale)
                    else if(root.activeTool === "rotate" && Math.abs(dx)+Math.abs(dy)>10) sceneController.transformSelected("rotate",1,0)
                    else if(root.activeTool === "resize") sceneController.transformSelected("resize",dx*scale,-dy*scale)
                }
                dragId=""
            }
            onCanceled: { root.cameraGesture=false; dragId="" }
            onPositionChanged: function(mouse) {
                if (root.nailMode && !pressed) {
                    let hit = view.pick(mouse.x, mouse.y)
                    root.nailHit = hit.objectHit && hit.objectHit.modelData && hit.objectHit.modelData.kind ? hit : null
                    if (root.nailHit) {
                        let p = hit.scenePosition; let n = hit.sceneNormal
                        root.nailError = sceneController.validateNail(hit.objectHit.modelData.id, p.x, p.y, p.z, n.x, n.y, n.z, root.nailLength, root.nailDiameter, root.nailHead, root.nailDepth)
                    }
                }
=======
                if (smartPress) {
                    if (root.smartPlacementActive && containsMouse && mouse.button === Qt.LeftButton) {
                        updateSmart(mouse)
                        root.smartDropRequested()
                    }
                    return
                }
                if (existingGesture) {
                    if (root.existingMoveActive) {
                        if (existingStarted && containsMouse) sampleExisting(mouse)
                        root.existingDragEnded(containsMouse)
                    }
                    return
                }
                root.cameraGesture=false
                if (dragId && moved && sceneController.selectedIds.indexOf(dragId) >= 0) {
                    let dx=mouse.x-startX,dy=mouse.y-startY,scale=root.distance/900
                    if(root.activeTool === "resize") sceneController.transformSelected("resize",dx*scale,-dy*scale)
                }
                dragId=""
            }
            onCanceled: {
                root.cameraGesture=false; dragId=""
                if (existingGesture && root.existingMoveActive) root.existingDragEnded(false)
            }
            onPositionChanged: function(mouse) {
                if (root.smartPlacementActive) { updateSmart(mouse); return }
                if (existingGesture && pressed) {
                    if (!existingStarted && Math.abs(mouse.x - startX) + Math.abs(mouse.y - startY) > 3) {
                        existingStarted = true
                        root.existingDragStarted(existingHandle, existingStartRay.origin, existingStartRay.direction)
                    }
                    if (existingStarted && root.existingMoveActive) sampleExisting(mouse)
                    return
                }
                if (root.nailMode && !pressed) {
                    aimNail(mouse, false)
                }
                if (!pressed && root.directMoveAvailable && !root.existingMoveActive) {
                    const handle = gizmo.handleAt(mouse.x, mouse.y)
                    if (handle) setTransformHover(gizmo.cursorFor(handle))
                    else setTransformHover(sceneController.selectedIds.indexOf(root.raySample(mouse.x, mouse.y).identifier) >= 0
                                           ? "move" : "")
                } else if (!pressed && !root.existingMoveActive) setTransformHover("")
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                if (!pressed) return
                let dx = mouse.x - lastX; let dy = mouse.y - lastY
                if (Math.abs(mouse.x-startX)+Math.abs(mouse.y-startY)>3) moved=true
                if (dragId || (root.activeTool === "measure" && pressedButtons & Qt.LeftButton)) {lastX=mouse.x;lastY=mouse.y;return}
                if (pressedButtons & Qt.MiddleButton || root.interaction === "pan") {
                    root.panX -= dx * root.distance / 900; root.panY += dy * root.distance / 900
                } else {
                    root.orientation = ""; root.yaw -= dx * 0.5; root.pitch = Math.max(-89, Math.min(89, root.pitch - dy * 0.5))
                }
                lastX = mouse.x; lastY = mouse.y
            }
            onClicked: function(mouse) {
<<<<<<< HEAD
=======
                if (smartPress || root.smartPlacementActive || existingGesture) return
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                if (mouse.button === Qt.RightButton && root.nailMode) { root.cancelNails(); return }
                if (!moved && mouse.button === Qt.RightButton) {
                    let hit = view.pick(mouse.x, mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData) {
<<<<<<< HEAD
                        sceneController.select(hit.objectHit.modelData.id)
                        root.viewerAction("layer-context-menu")
=======
                        root.objectContextMenuRequested(hit.objectHit.modelData.id)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                    }
                    return
                }
                if (moved || mouse.button !== Qt.LeftButton) return
                if (root.nailMode) {
<<<<<<< HEAD
                    let hit = view.pick(mouse.x, mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData && hit.objectHit.modelData.kind) {
                        let p = hit.scenePosition; let n = hit.sceneNormal
                        sceneController.addNail(hit.objectHit.modelData.id, p.x, p.y, p.z, n.x, n.y, n.z, root.nailLength, root.nailDiameter, root.nailHead, root.nailHeadType, root.nailDepth)
                    }
=======
                    aimNail(mouse, true)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
                    return
                }
                let hit = view.pick(mouse.x, mouse.y)
                if (root.activeTool === "measure") {
                    if(hit.objectHit && hit.objectHit.modelData) {
                        if(!root.measureA || root.measureB) {root.measureA=hit.scenePosition;root.measureB=null}
                        else root.measureB=hit.scenePosition
                    }
                    return
                }
                let id = hit.objectHit && hit.objectHit.modelData ? hit.objectHit.modelData.id : ""
<<<<<<< HEAD
                if (id && (mouse.modifiers & Qt.ShiftModifier)) sceneController.toggleSelection(id)
                else sceneController.select(id)
            }
            onWheel: function(wheel) { root.distance = Math.max(100, Math.min(50000, root.distance * (wheel.angleDelta.y > 0 ? 0.9 : 1.1))) }
=======
                if (id) root.objectSelectionRequested(id, Boolean(mouse.modifiers & Qt.ShiftModifier))
                else sceneController.select("")
            }
            onExited: {
                setTransformHover("")
                if (root.nailMode) root.nailPlacement = ({})
                if (root.smartPlacementActive) {
                    smartX = -1; smartY = -1
                    root.smartPointerExited()
                }
            }
            onWheel: function(wheel) {
                if (root.directMoveAvailable && wheel.modifiers & Qt.ShiftModifier && wheel.angleDelta.y) {
                    root.existingFineRotate(5 * Math.sign(wheel.angleDelta.y) * Math.max(1, Math.round(Math.abs(wheel.angleDelta.y) / 120)))
                    return
                }
                if (root.existingMoveActive) return
                root.distance = Math.max(100, Math.min(50000, root.distance * (wheel.angleDelta.y > 0 ? 0.9 : 1.1)))
                if (root.smartPlacementActive) {
                    smartX = -1
                    updateSmart(wheel)
                }
            }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        }
    }
    DimensionOverlay {
        viewport: view
        scene: root
        controller: sceneController
    }

<<<<<<< HEAD
    Canvas {
        id: measurement
        anchors.fill: parent
        visible: root.activeTool === "measure" && root.measureA !== null
=======
    TransformGizmo {
        id: gizmo
        anchors.fill: view
        viewport: view
        scene: root
        active: root.directMoveAvailable && !root.existingMoveActive
        selectedPart: root.directMoveAvailable && sceneController.selectedIds.length === 1 ? root.selectedLayerPart : null
        center: {
            if (!root.directMoveAvailable) return null
            const ids = sceneController.selectedIds
            const selected = sceneController.parts.filter(part => ids.indexOf(part.id) >= 0)
            if (!selected.length) return null
            let x = 0, y = 0, z = 0
            for (const p of selected) { x += p.x; y += p.y; z += p.z }
            return Qt.vector3d(x / selected.length, y / selected.length * (root.mode === "Exploded" ? 1.8 : 1),
                               z / selected.length)
        }
    }

    Canvas {
        id: smartGuides
        anchors.fill: view
        visible: root.placementPreviewActive
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            const placement = root.smartPlacement
            if (!placement.board || !placement.bounds || placement.bounds.length !== 4) return
            const b = placement.bounds
            const part = placement.board
            const y = part.y + part.thickness / 2 + 1
            function point(x, z) { return view.mapFrom3DScene(Qt.vector3d(x, y, z)) }
            function line(a, b) {
                if (!isFinite(a.x) || !isFinite(a.y) || !isFinite(b.x) || !isFinite(b.y)) return
                const dx = b.x - a.x, dy = b.y - a.y
                const length = Math.sqrt(dx * dx + dy * dy)
                const step = Math.max(12, length / 200)
                for (let start = 0; start < length; start += step) {
                    const end = Math.min(start + step * .6, length)
                    ctx.moveTo(a.x + dx * start / length, a.y + dy * start / length)
                    ctx.lineTo(a.x + dx * end / length, a.y + dy * end / length)
                }
            }
            const corners = [point(b[0], b[2]), point(b[1], b[2]), point(b[1], b[3]), point(b[0], b[3])]
            ctx.beginPath()
            for (let i = 0; i < 4; ++i) line(corners[i], corners[(i + 1) % 4])
            const edge = placement.edgeGuide
            if (edge && edge.length === 4) line(point(edge[0], edge[1]), point(edge[2], edge[3]))
            else if (placement.axes.indexOf("x") >= 0 || placement.axes.indexOf("rotated") >= 0)
                line(point(part.x, b[2]), point(part.x, b[3]))
            if ((!edge || !edge.length) && (placement.axes.indexOf("z") >= 0 || placement.axes.indexOf("rotated") >= 0))
                line(point(b[0], part.z), point(b[1], part.z))
            if (placement.axes.indexOf("angle") >= 0) {
                const angle = part.angle * Math.PI / 180
                const dx = Math.cos(angle) * part.length * .65, dz = Math.sin(angle) * part.length * .65
                line(point(part.x - dx, part.z - dz), point(part.x + dx, part.z + dz))
            }
            ctx.strokeStyle = "rgba(92, 245, 255, 0.28)"; ctx.lineWidth = 5; ctx.stroke()
            ctx.strokeStyle = "#70f8ff"; ctx.lineWidth = 1; ctx.stroke()
        }
        Connections {
            target: root
            function onSmartPlacementChanged() { smartGuides.requestPaint() }
            function onYawChanged() { smartGuides.requestPaint() }
            function onPitchChanged() { smartGuides.requestPaint() }
            function onDistanceChanged() { smartGuides.requestPaint() }
            function onPanXChanged() { smartGuides.requestPaint() }
            function onPanYChanged() { smartGuides.requestPaint() }
            function onPanZChanged() { smartGuides.requestPaint() }
        }
    }

    Canvas {
        id: measurement
        anchors.fill: parent
        visible: !root.placementPreviewActive && root.activeTool === "measure" && root.measureA !== null
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        function redraw(){requestPaint()}
        onPaint: {
            let ctx=getContext('2d');ctx.reset()
            if(!root.measureA) return
            let a=view.mapFrom3DScene(root.measureA)
            ctx.fillStyle='#70F8FF';ctx.beginPath();ctx.arc(a.x,a.y,4,0,Math.PI*2);ctx.fill()
            if(!root.measureB) return
            let b=view.mapFrom3DScene(root.measureB),d=root.measureA.minus(root.measureB).length()
            ctx.strokeStyle='#70F8FF';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke()
            let text=d.toFixed(1)+' mm',x=(a.x+b.x)/2,y=(a.y+b.y)/2
            ctx.font='bold 14px sans-serif';let w=ctx.measureText(text).width+16
            ctx.fillStyle=uiTheme.highlight;ctx.fillRect(x-w/2,y-25,w,23);ctx.fillStyle=uiTheme.text;ctx.textAlign='center';ctx.fillText(text,x,y-9)
        }
        Connections { target: root
            function onMeasureAChanged(){measurement.redraw()} function onMeasureBChanged(){measurement.redraw()}
            function onYawChanged(){measurement.redraw()} function onPitchChanged(){measurement.redraw()}
            function onDistanceChanged(){measurement.redraw()} function onPanXChanged(){measurement.redraw()}
            function onPanYChanged(){measurement.redraw()} function onPanZChanged(){measurement.redraw()}
        }
        onWidthChanged:requestPaint();onHeightChanged:requestPaint()
    }
    Rectangle {
        anchors.fill: parent
        radius: root.radius
        color: "transparent"
        border.color: uiTheme.border
    }
<<<<<<< HEAD
    ViewerChrome { anchors.fill: parent; scene: root }

=======
    Canvas {
        id: nailGuide
        anchors.fill: view
        visible: root.nailMode && root.nailPreview
        onPaint: {
            const ctx = getContext('2d')
            ctx.reset()
            const nail = root.nailPlacement
            if (!visible || nail.x === undefined) return
            const start = view.mapFrom3DScene(Qt.vector3d(nail.x, nail.y, nail.z))
            const end = view.mapFrom3DScene(Qt.vector3d(nail.x, nail.y - nail.ny * nail.depth, nail.z))
            const color = nail.error ? '#ff596d' : '#76f4ab'
            ctx.strokeStyle = color; ctx.lineWidth = 2
            ctx.beginPath(); ctx.moveTo(start.x, start.y); ctx.lineTo(end.x, end.y); ctx.stroke()
            ctx.beginPath(); ctx.arc(start.x, start.y, 5, 0, Math.PI * 2); ctx.stroke()
        }
        onVisibleChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections {
            target: root
            function onNailPlacementChanged() { nailGuide.requestPaint() }
            function onYawChanged() { nailGuide.requestPaint() }
            function onPitchChanged() { nailGuide.requestPaint() }
            function onDistanceChanged() { nailGuide.requestPaint() }
            function onPanXChanged() { nailGuide.requestPaint() }
            function onPanYChanged() { nailGuide.requestPaint() }
            function onPanZChanged() { nailGuide.requestPaint() }
        }
    }
    Canvas {
        id: batchNailGuide
        anchors.fill: view
        visible: root.batchNailPreview.areas.length > 0 || root.batchNailPreview.layers.length > 0
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            function project(x, y, z) {
                return view.mapFrom3DScene(Qt.vector3d(x, y, z))
            }
            for (const area of root.batchNailPreview.areas) {
                ctx.strokeStyle = area.color
                ctx.fillStyle = area.color
                ctx.fillRule = Qt.OddEvenFill
                ctx.setLineDash(area.valid && area.enabled ? [] : [5, 4])
                ctx.lineWidth = 2
                ctx.beginPath()
                for (const outline of area.outlines) {
                    for (let i = 0; i < outline.length; ++i) {
                        const p = project(outline[i][0], area.elevation, outline[i][1])
                        if (i === 0) ctx.moveTo(p.x, p.y)
                        else ctx.lineTo(p.x, p.y)
                    }
                    ctx.closePath()
                }
                ctx.globalAlpha = area.enabled ? 0.24 : 0.10
                ctx.fill()
                ctx.globalAlpha = 1
                ctx.stroke()
            }
            ctx.setLineDash([])
            const zoneColor = root.batchNailPreview.areas.length ? root.batchNailPreview.areas[0].color : "#96c4dd"
            ctx.strokeStyle = zoneColor
            ctx.fillStyle = zoneColor
            ctx.lineWidth = 1.5
            for (const nail of root.batchNailPreview.nails) {
                const start = project(nail.x, nail.y, nail.z)
                const tip = project(nail.x, nail.y - nail.ny * nail.depth, nail.z)
                ctx.setLineDash([4, 3])
                ctx.beginPath()
                ctx.moveTo(start.x, start.y)
                ctx.lineTo(tip.x, tip.y)
                ctx.stroke()
                ctx.setLineDash([])
                ctx.beginPath()
                ctx.arc(start.x, start.y, 4.5, 0, 2 * Math.PI)
                ctx.stroke()
            }
            const labels = root.batchNailPreview.layers.map(layer => ({
                text: layer.label, color: layer.color, point: project(layer.x, layer.y, layer.z)
            })).sort((a, b) => a.point.y - b.point.y)
            let lastY = -5
            ctx.font = "bold 12px sans-serif"
            for (const layer of labels) {
                const p = layer.point
                const x = Math.max(10, Math.min(width - 37, p.x - 51))
                const y = Math.max(lastY + 20, Math.min(height - (labels.length * 20 + 4), p.y))
                lastY = y
                ctx.strokeStyle = layer.color
                ctx.beginPath()
                ctx.moveTo(x + 30, y)
                ctx.lineTo(p.x, p.y)
                ctx.stroke()
                ctx.fillStyle = "#0a2237"
                ctx.fillRect(x, y - 9, 30, 18)
                ctx.strokeRect(x, y - 9, 30, 18)
                ctx.fillStyle = layer.color
                ctx.fillText(layer.text, x + 7, y + 4)
            }
        }
        onVisibleChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        Connections {
            target: root
            function onBatchNailPreviewChanged() { batchNailGuide.requestPaint() }
            function onYawChanged() { batchNailGuide.requestPaint() }
            function onPitchChanged() { batchNailGuide.requestPaint() }
            function onDistanceChanged() { batchNailGuide.requestPaint() }
            function onPanXChanged() { batchNailGuide.requestPaint() }
            function onPanYChanged() { batchNailGuide.requestPaint() }
            function onPanZChanged() { batchNailGuide.requestPaint() }
        }
    }
    Canvas {
        id: palletOriginMarker
        objectName: "palletOriginMarker"
        anchors.fill: view
        visible: sceneController && sceneController.selectedIds.length === 1 && !root.nailMode
        readonly property vector3d origin: sceneController ? sceneController.palletOrigin : Qt.vector3d(0, 0, 0)
        onOriginChanged: requestPaint()
        onVisibleChanged: requestPaint()
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const ctx = getContext("2d")
            ctx.reset()
            if (!visible) return
            const point = view.mapFrom3DScene(origin)
            if (point.z <= 0 || point.x < 0 || point.x > width || point.y < 0 || point.y > height)
                return
            ctx.fillStyle = "#0a2237"
            ctx.strokeStyle = "#86efff"
            ctx.lineWidth = 1.5
            ctx.beginPath()
            ctx.arc(point.x, point.y, 4, 0, Math.PI * 2)
            ctx.fill()
            ctx.stroke()
            ctx.font = "bold 12px sans-serif"
            const label = "0, 0"
            const labelX = point.x > width - 45 ? point.x - 40 : point.x + 8
            const labelY = point.y < 22 ? point.y + 6 : point.y - 21
            ctx.fillRect(labelX, labelY, 33, 17)
            ctx.fillStyle = "#86efff"
            ctx.fillText(label, labelX + 4, labelY + 12)
        }
        Connections {
            target: root
            function onYawChanged() { palletOriginMarker.requestPaint() }
            function onPitchChanged() { palletOriginMarker.requestPaint() }
            function onDistanceChanged() { palletOriginMarker.requestPaint() }
            function onPanXChanged() { palletOriginMarker.requestPaint() }
            function onPanYChanged() { palletOriginMarker.requestPaint() }
            function onPanZChanged() { palletOriginMarker.requestPaint() }
        }
    }
    ViewerChrome { anchors.fill: parent; scene: root }

    Rectangle {
        visible: root.nailMode
        anchors.left: parent.left; anchors.top: parent.top
        anchors.leftMargin: 16; anchors.topMargin: 62
        width: Math.min(330, parent.width - 32)
        height: nailReadout.implicitHeight + 12
        color: uiTheme.background; border.color: uiTheme.bevel; radius: 8
        Text {
            id: nailReadout
            anchors.fill: parent; anchors.margins: 6
            wrapMode: Text.WordWrap
            text: root.nailPlacement.error || root.nailPlacement.readout || root.nailHint
            color: root.nailPlacement.error ? '#ff7182' : uiTheme.text
        }
    }

    Rectangle {
        visible: root.placementPreviewActive
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 14
        width: Math.min(parent.width - 28, 350)
        height: smartReadout.implicitHeight + 16
        radius: 9
        color: uiTheme.background
        border.color: uiTheme.bevel
        Column {
            id: smartReadout
            anchors.left: parent.left
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.margins: 9
            spacing: 3
            Text {
                width: parent.width
                text: root.smartPlacement.reason || root.smartPlacementHint
                color: root.smartPlacement.status === "invalid" ? "#ff7182" :
                       root.smartPlacement.status === "warning" ? "#ffcd5c" : "#83ecf1"
                font.pixelSize: 12
                font.bold: true
                wrapMode: Text.WordWrap
            }
            Repeater {
                model: [(root.showDimensions ? root.smartPlacement.dimensions : root.smartPlacement.rotation) || "",
                        root.smartPlacement.coordinates || "",
                        root.smartPlacement.neighbors || "", root.smartPlacement.boundaryGaps || ""]
                Text {
                    required property string modelData
                    visible: modelData.length > 0
                    width: smartReadout.width
                    text: modelData
                    color: uiTheme.text
                    font.pixelSize: 11
                    wrapMode: Text.WordWrap
                }
            }
        }
    }

>>>>>>> 033156a (Update nail placement settings and improve UI design)
}
