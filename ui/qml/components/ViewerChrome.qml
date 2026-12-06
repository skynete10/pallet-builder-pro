import QtQuick

Item {
    id: chrome
    required property var scene
    readonly property bool compact: height < 325
    property real toolSize: compact ? 28 : height < 430 ? 32 : width < 580 ? 35 : 44
    // Empty areas never capture scene input; only individual controls own MouseAreas.
    Rectangle {
        x: 16; y: 14; width: chrome.width < 580 ? 140 : 174; height: 44; radius: 22
        color: uiTheme.panel; border.color: uiTheme.cyan; border.width: 1
        Rectangle { anchors.fill: parent; anchors.margins: -3; radius: parent.radius+3; color: "transparent"; border.color: uiTheme.cyan; border.width: 3; opacity: .07 }
        Row { anchors.centerIn: parent; spacing: 10
            Image { width: 26; height: 26; source: assetRoot + "icons/viewer/cube.svg"; sourceSize: Qt.size(52,52) }
            Text { text: scene.caption("3D Viewer"); color: uiTheme.text; font.pixelSize: chrome.width < 580 ? 16 : 20; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Row {
        anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 14; spacing: 7
        // On narrow viewports, the title and toolbar occupy separate rows.
        anchors.topMargin: chrome.width < 450 ? 67 : 14
        ViewerTool { objectName: "home"; extent: chrome.toolSize; iconName: "home"; tip: scene.caption("Home / Reset camera"); onClicked: scene.resetCamera() }
        ViewerTool { objectName: "fit"; extent: chrome.toolSize; iconName: "fit"; tip: scene.caption("Fit model to viewport"); onClicked: scene.fitCamera() }
        ViewerTool { objectName: "zoom-in"; extent: chrome.toolSize; iconName: "zoom-in"; tip: scene.caption("Zoom in"); onClicked: scene.distance = Math.max(100, scene.distance*.8) }
        ViewerTool { objectName: "zoom-out"; extent: chrome.toolSize; iconName: "zoom-out"; tip: scene.caption("Zoom out"); onClicked: scene.distance = Math.min(50000, scene.distance/ .8) }
        ViewerTool { objectName: "reset-rotation"; extent: chrome.toolSize; iconName: "reset"; tip: scene.caption("Reset rotation"); onClicked: scene.orient("ISO") }
<<<<<<< HEAD
=======
        ViewerTool {
            objectName: "viewer-dimensions"; extent: chrome.toolSize
            iconSource: assetRoot + "icons/panel/length.svg"
            active: scene.showDimensions
            tip: scene.caption(active ? "Hide dimensions" : "Show dimensions")
            Accessible.checkable: true
            Accessible.checked: active
            onClicked: scene.showDimensions = !scene.showDimensions
        }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    }
    Grid {
        anchors.left: parent.left
        anchors.leftMargin: 16
        y: chrome.compact ? (chrome.width < 450 ? 108 : 67) : (chrome.height - height) / 2
        columns: chrome.compact ? 5 : 1
        spacing: chrome.compact ? 4 : 7
        Repeater {
            model: [ {icon:"select", tool:"select", tip:scene.caption("Select object")},
                     {icon:"move", tool:"move", tip:scene.caption("Move object: drag a selected component")},
                     {icon:"rotate", tool:"rotate", tip:scene.caption("Rotate object: drag for a 90° turn")},
                     {icon:"resize", tool:"resize", tip:scene.caption("Resize object: drag a selected component")},
                     {icon:"measure", tool:"measure", tip:scene.caption("Measure: click two points on the pallet")} ]
            ViewerTool { required property var modelData; objectName: "tool-"+modelData.tool; extent: chrome.toolSize; iconName: modelData.icon; tip: modelData.tip; active: scene.activeTool === modelData.tool
                onClicked: { scene.activeTool = modelData.tool; scene.interaction = "rotate"; if (scene.nailMode) scene.cancelNails() }
            }
        }
    }
    Grid {
        anchors.right: parent.right
        anchors.rightMargin: 16
        columns: chrome.height < 295 ? 4 : 1
        y: columns === 4 ? (chrome.width < 450 ? 108 : 67) : (chrome.height - height) / 2
        spacing: 5
        Repeater { model: ["Front", "Top", "Right", "ISO"]
            ViewerTool { required property string modelData; objectName: "camera-"+modelData; width: chrome.toolSize+12; height: chrome.toolSize+(chrome.height < 430 ? 6 : 14); iconName: "cube-"+modelData.toLowerCase(); label: scene.caption(modelData); active: scene.orientation === modelData
                onClicked: scene.orient(modelData)
            }
        }
    }
    Rectangle {
        anchors.bottom: parent.bottom
        anchors.bottomMargin: chrome.compact ? 9 : 17
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(chrome.compact ? 330 : 400, chrome.width-140)
        height: chrome.compact ? 35 : 44
        radius: height / 2
        color: uiTheme.panel
        border.color: uiTheme.border
        Row { anchors.fill: parent; anchors.margins: 5; spacing: 3
            Repeater { model: [{text:scene.caption("Solid"),value:"Solid",icon:"cube"}, {text:scene.caption("Textured"),value:"Textured",icon:"wood"}, {text:scene.caption("Wireframe"),value:"Wireframe",icon:"wire"}]
                Rectangle {
                    id: segment
                    objectName: "render-"+modelData.value
                    required property var modelData
                    property bool selected: scene.renderStyle === modelData.value
                    width: (parent.width-6)/3; height: parent.height; radius: height/2
                    gradient: Gradient {
                        GradientStop { position: 0; color: segment.selected ? uiTheme.activeTop : uiTheme.highlight }
                        GradientStop { position: 1; color: segment.selected ? uiTheme.activeBottom : uiTheme.panel }
                    }
                    border.color: selected ? uiTheme.cyan : "transparent"; border.width: 1
                    Behavior on color { ColorAnimation { duration: uiMetrics.animationMs } }
                    Rectangle { anchors.fill: parent; anchors.margins: -2; radius: parent.radius+2; color: "transparent"; border.width: 2; border.color: uiTheme.cyan; opacity: segment.selected ? .15 : 0; Behavior on opacity { NumberAnimation { duration: uiMetrics.animationMs } } }
                    Row { anchors.centerIn: parent; spacing: 7
                        Image { width: 21; height: 21; source: assetRoot + "icons/viewer/"+segment.modelData.icon+(segment.selected ? "-active.svg" : ".svg"); visible: chrome.width>550 }
                        Text { text: segment.modelData.text; color: segment.selected ? uiTheme.white : uiTheme.text; font.pixelSize: chrome.width < 550 ? 10 : 13; anchors.verticalCenter: parent.verticalCenter }
                    }
                    MouseArea { id: segmentMouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: scene.renderStyle = segment.modelData.value }
                    activeFocusOnTab: true
                    Keys.onSpacePressed: scene.renderStyle = modelData.value
                    Keys.onReturnPressed: scene.renderStyle = modelData.value
                    Accessible.role: Accessible.RadioButton; Accessible.name: modelData.text; Accessible.checked: selected
                    Accessible.onPressAction: scene.renderStyle = modelData.value
                }
            }
        }
    }
    ViewerTool { objectName: "viewer-fullscreen"; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 16; extent: chrome.toolSize; iconName: "fullscreen"; tip: scene.caption("Toggle full screen"); onClicked: scene.viewerAction("fullscreen") }
    Canvas {
        id: axes; width: 94; height: 94; anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 12
        visible: chrome.height >= 175
        scale: chrome.compact ? .62 : 1
        transformOrigin: Item.BottomLeft
        onPaint: {
            let ctx = getContext('2d'); ctx.reset()
            let yaw = scene.yaw*Math.PI/180, pitch = scene.pitch*Math.PI/180
<<<<<<< HEAD
            // Application Y is vertical; display conventional CAD labels Z-up.
            let vectors = [{x:1,y:0,z:0,label:'X',color:'#FF3030'}, {x:0,y:0,z:1,label:'Y',color:'#008FFF'}, {x:0,y:1,z:0,label:'Z',color:'#16E53C'}]
=======
            // Display the right-handed Z-up basis (world +X, -Z, +Y).
            let vectors = [{x:1,y:0,z:0,label:'X',color:'#FF3030'}, {x:0,y:0,z:-1,label:'Y',color:'#16E53C'}, {x:0,y:1,z:0,label:'Z',color:'#008FFF'}]
>>>>>>> 033156a (Update nail placement settings and improve UI design)
            for (let v of vectors) {
                let x = Math.cos(yaw)*v.x-Math.sin(yaw)*v.z
                let z = Math.sin(yaw)*v.x+Math.cos(yaw)*v.z
                let y = Math.cos(pitch)*v.y+Math.sin(pitch)*z
                let ex=43+x*29, ey=52-y*29
                ctx.strokeStyle=v.color; ctx.fillStyle=v.color; ctx.lineWidth=2
                ctx.beginPath();ctx.moveTo(43,52);ctx.lineTo(ex,ey);ctx.stroke()
                let a=Math.atan2(ey-52,ex-43)
                ctx.beginPath();ctx.moveTo(ex,ey);ctx.lineTo(ex-7*Math.cos(a-.4),ey-7*Math.sin(a-.4));ctx.lineTo(ex-7*Math.cos(a+.4),ey-7*Math.sin(a+.4));ctx.closePath();ctx.fill()
                ctx.font='bold 12px sans-serif';ctx.fillText(v.label,ex+6,ey+1)
            }
        }
        Connections { target: scene; function onYawChanged(){axes.requestPaint()} function onPitchChanged(){axes.requestPaint()} }
    }
}
