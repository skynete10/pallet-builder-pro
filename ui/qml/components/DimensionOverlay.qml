import QtQuick

Canvas {
    id: overlay
    required property var viewport
    required property var scene
    required property var controller
    anchors.fill: parent
    visible: controller && controller.selectedId !== ""

    function point(x, y, z) { return viewport.mapFrom3DScene(Qt.vector3d(x, y, z)) }
    function dimension(ctx, a, b, text, offsetX, offsetY) {
        if (!isFinite(a.x) || !isFinite(a.y) || !isFinite(b.x) || !isFinite(b.y)) return
        let start = {x: a.x + offsetX, y: a.y + offsetY}
        let end = {x: b.x + offsetX, y: b.y + offsetY}
        let dx = end.x-start.x, dy = end.y-start.y
        let len = Math.sqrt(dx*dx + dy*dy)
        if (len < 1) return
        let ux = dx/len, uy = dy/len, px = -uy, py = ux
        let extLen = Math.sqrt(offsetX*offsetX + offsetY*offsetY) || 1
        let ex = offsetX/extLen*5, ey = offsetY/extLen*5
        // A dark outline keeps fine drafting lines legible on both wood and blue.
        function lines(color, width) {
            ctx.strokeStyle = color; ctx.lineWidth = width
            ctx.beginPath()
            ctx.moveTo(a.x,a.y); ctx.lineTo(start.x+ex,start.y+ey)
            ctx.moveTo(b.x,b.y); ctx.lineTo(end.x+ex,end.y+ey)
            ctx.moveTo(start.x,start.y); ctx.lineTo(end.x,end.y)
            ctx.stroke()
        }
        lines(uiTheme.panel, 3.5); lines(uiTheme.text, 1.25)
        ctx.fillStyle = uiTheme.text
        for (let i=0; i<2; ++i) {
            let p=i === 0 ? start : end, sign=i === 0 ? 1 : -1
            // Place arrowheads outside very short dimension spans.
            if (len < 28) sign = -sign
            ctx.beginPath(); ctx.moveTo(p.x,p.y)
            ctx.lineTo(p.x+sign*ux*9+px*3.5,p.y+sign*uy*9+py*3.5)
            ctx.lineTo(p.x+sign*ux*9-px*3.5,p.y+sign*uy*9-py*3.5)
            ctx.closePath(); ctx.fill()
        }
        ctx.font = 'bold 14px sans-serif'
        let labelWidth = ctx.measureText(text).width + 14
        let labelX = Math.max(2, Math.min(overlay.width-labelWidth-2, (start.x+end.x)/2-labelWidth/2))
        let labelY = Math.max(2, Math.min(overlay.height-23, (start.y+end.y)/2-28))
        ctx.fillStyle = uiTheme.panel; ctx.strokeStyle = uiTheme.white; ctx.lineWidth = 1
        ctx.beginPath(); ctx.roundedRect(labelX,labelY,labelWidth,22,6,6); ctx.fill(); ctx.stroke()
        ctx.fillStyle = uiTheme.text; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'
        ctx.fillText(text,labelX+labelWidth/2,labelY+11)
    }
    function mm(value) { return Number(value).toLocaleString(Qt.locale(), 'f', value % 1 ? 1 : 0) + ' mm' }
    onPaint: {
        let ctx=getContext('2d'); ctx.reset(); ctx.clearRect(0,0,overlay.width,overlay.height)
        if (!controller || !controller.selectedId) return
        let parts=controller.parts.filter(p => p.visible)
        let selected=parts.find(p => p.id === controller.selectedId)
        if (!selected || !parts.length) return
<<<<<<< HEAD
        let offset=scene.mode === 'Exploded' ? selected.y * 0.8 : 0
        let minY=selected.y-selected.thickness/2+offset
        const angle = selected.angle * Math.PI / 180
        const c = Math.cos(angle), s = Math.sin(angle)
        const length = -selected.length / 2, width = selected.width / 2
        const corner = z => point(selected.x + c * length - s * z, minY,
                                  selected.z + s * length + c * z)
        dimension(ctx,corner(-width),corner(width),mm(selected.width),-35,22)
=======
        if (scene.existingMoveActive && scene.smartPlacement.objects && scene.smartPlacement.objects[selected.id])
            selected = scene.smartPlacement.objects[selected.id]
        let offset=scene.mode === 'Exploded' && !scene.placementPreviewActive ? selected.y * 0.8 : 0
        const bounds = selected.cutLocalBounds || [[-selected.length/2, selected.length/2],
                                                   [-selected.thickness/2, selected.thickness/2],
                                                   [-selected.width/2, selected.width/2]]
        let minY=selected.y+bounds[1][0]+offset
        const angle = selected.angle * Math.PI / 180
        const c = Math.cos(angle), s = Math.sin(angle)
        const corner = (x,z) => point(selected.x + c * x - s * z, minY, selected.z + s * x + c * z)
        if (scene.showDimensions) {
            const [left, right] = bounds[0], [front, back] = bounds[2]
            dimension(ctx,corner(left,front),corner(left,back),mm(selected.width),-35,22)
            dimension(ctx,corner(left,back),corner(right,back),mm(selected.length),22,32)
        }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        ctx.font='bold 13px sans-serif'; ctx.fillStyle=uiTheme.text; ctx.textAlign='left'; ctx.textBaseline='top'
        let layer = selected.name.startsWith('Top board ') ? 'Top deck' :
                    selected.name.startsWith('Bottom board ') ? 'Bottom deck' :
                    selected.kind === 'crossboard' ? 'Crossboards' :
                    selected.kind === 'block' ? 'Support blocks' : 'Component layer'
<<<<<<< HEAD
        ctx.fillText('Layer: ' + layer + '  ·  ' + selected.name,86,scene.width < 780 ? 124 : 80)
=======
        ctx.fillText('Layer: ' + layer + '  ·  ' + selected.name + '  ·  ' + Number(selected.angle).toFixed(1) + '°',
                     86,scene.width < 780 ? 124 : 80)
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    }
    Connections {
        target: controller
        function onSelectedChanged() { overlay.requestPaint() }
        function onPartsChanged() { overlay.requestPaint() }
    }
    Connections {
        target: scene
        function onYawChanged() { overlay.requestPaint() }
        function onPitchChanged() { overlay.requestPaint() }
        function onDistanceChanged() { overlay.requestPaint() }
        function onPanXChanged() { overlay.requestPaint() }
        function onPanYChanged() { overlay.requestPaint() }
        function onPanZChanged() { overlay.requestPaint() }
        function onModeChanged() { overlay.requestPaint() }
<<<<<<< HEAD
=======
        function onShowDimensionsChanged() { overlay.requestPaint() }
        function onSmartPlacementChanged() { overlay.requestPaint() }
        function onExistingMoveActiveChanged() { overlay.requestPaint() }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    }
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onVisibleChanged: requestPaint()
}
