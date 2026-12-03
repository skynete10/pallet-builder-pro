import QtQuick
import QtQuick3D
import QtQuick.Controls
import PalletGeometry 1.0

Rectangle {
    id: root
    color: uiTheme.sceneEdge
    radius: uiMetrics.panelRadius
    function caption(text) { let revision=viewerStrings.revision; return viewerStrings.translate(text) }
    property string activeTool: "select"
    property string renderStyle: "Textured"
    property string orientation: "ISO"
    property bool cameraGesture: false
    property bool fitOnResize: true
    property string modelSignature: ""
    property var measureA: null
    property var measureB: null
    signal viewerAction(string action)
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
        pitch = name === "Top" ? -90 : name === "ISO" ? -27 : 0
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
    onWidthChanged: if (fitOnResize) fitTimer.restart()
    onHeightChanged: if (fitOnResize) fitTimer.restart()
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
    property bool nailPreview: true
    property real nailLength: 50
    property real nailDiameter: 3
    property real nailHead: 6
    property real nailDepth: 50
    property string nailHeadType: "flat"
    property var nailHit: null
    property string nailError: ""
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
        if (parts.length === 0) return {minX: -600, maxX: 600, minZ: -400, maxZ: 400, bottom: 0, top: 144}
        let b = {minX: Infinity, maxX: -Infinity, minZ: Infinity, maxZ: -Infinity, bottom: Infinity, top: -Infinity}
        for (let p of parts) {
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
    readonly property bool showPresentationFloor: environmentType !== "Transparent / No Ground"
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
                visible: modelData.visible
                opacity: board.highlighted || !root.selectedLayerPart || modelData.layer === root.selectedLayerPart.layer ? 1.0 : 0.3
                position: Qt.vector3d(modelData.x, modelData.y + (root.mode === "Exploded" ? modelData.y * 0.8 : 0), modelData.z)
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
                }
                materials: PrincipledMaterial {
                    baseColor: board.highlighted ? "#83ecf1" : modelData.color ? modelData.color :
                               (root.mode === "CAD" ? "#dfbd8d" :
                               (index % 3 === 0 ? "#fff5e8" : index % 3 === 1 ? "#f5e9d8" : "#ffffff"))
                    baseColorMap: root.mode === "CAD" || root.renderStyle === "Solid" || modelData.material === "solid" ? null : woodTexture
                    roughness: 0.57
                    metalness: 0
                    specularAmount: 0.3
                    Texture {
                        id: woodTexture
                        source: "../assets/materials/pine/wood_basecolor_realistic.png"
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
                    visible: root.renderStyle === "Wireframe" || board.highlighted
                    geometry: WireBoxGeometry {}
                    scale: Qt.vector3d(modelData.length,modelData.thickness,modelData.width)
                    castsShadows: false; receivesShadows: false; pickable: false
                    materials: PrincipledMaterial { baseColor: board.highlighted ? "#70F8FF" : "#76BED7"; lighting: PrincipledMaterial.NoLighting }
                }
            }
        }
        Repeater3D {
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
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
            hoverEnabled: true
            property real lastX
            property real lastY
            property bool moved: false
            property real startX
            property real startY
            property string dragId: ""
            onPressed: function(mouse) {
                lastX=mouse.x;lastY=mouse.y;startX=mouse.x;startY=mouse.y;moved=false;dragId=""
                root.cameraGesture=true
                if (mouse.button === Qt.LeftButton && !root.nailMode && ["move","rotate","resize"].indexOf(root.activeTool)>=0) {
                    let hit=view.pick(mouse.x,mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData && !(mouse.modifiers & Qt.ShiftModifier)) {
                        dragId=hit.objectHit.modelData.id
                        if (sceneController.selectedIds.indexOf(dragId) < 0) sceneController.select(dragId)
                    }
                }
            }
            onReleased: function(mouse) {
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
                if (mouse.button === Qt.RightButton && root.nailMode) { root.cancelNails(); return }
                if (!moved && mouse.button === Qt.RightButton) {
                    let hit = view.pick(mouse.x, mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData) {
                        sceneController.select(hit.objectHit.modelData.id)
                        root.viewerAction("layer-context-menu")
                    }
                    return
                }
                if (moved || mouse.button !== Qt.LeftButton) return
                if (root.nailMode) {
                    let hit = view.pick(mouse.x, mouse.y)
                    if (hit.objectHit && hit.objectHit.modelData && hit.objectHit.modelData.kind) {
                        let p = hit.scenePosition; let n = hit.sceneNormal
                        sceneController.addNail(hit.objectHit.modelData.id, p.x, p.y, p.z, n.x, n.y, n.z, root.nailLength, root.nailDiameter, root.nailHead, root.nailHeadType, root.nailDepth)
                    }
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
                if (id && (mouse.modifiers & Qt.ShiftModifier)) sceneController.toggleSelection(id)
                else sceneController.select(id)
            }
            onWheel: function(wheel) { root.distance = Math.max(100, Math.min(50000, root.distance * (wheel.angleDelta.y > 0 ? 0.9 : 1.1))) }
        }
    }
    DimensionOverlay {
        viewport: view
        scene: root
        controller: sceneController
    }

    Canvas {
        id: measurement
        anchors.fill: parent
        visible: root.activeTool === "measure" && root.measureA !== null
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
    ViewerChrome { anchors.fill: parent; scene: root }

}
