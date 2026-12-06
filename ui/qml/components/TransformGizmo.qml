import QtQuick

Canvas {
    id: gizmo
    objectName: "transformGizmo"
    required property var viewport
    required property var scene
    property var center: null
    property var selectedPart: null
    property bool active: false
    visible: active && center !== null

    function projectedCenter() { return viewport.mapFrom3DScene(center) }

    function objectPoint(x, z) {
        const part = selectedPart
        const angle = part.angle * Math.PI / 180
        const c = Math.cos(angle), s = Math.sin(angle)
        const upper = part.cutLocalBounds ? part.cutLocalBounds[1][1] : part.thickness / 2
        return Qt.vector3d(part.x + x*c - z*s, center.y + upper, part.z + x*s + z*c)
    }

    function partPoint(x, z) { return viewport.mapFrom3DScene(objectPoint(x, z)) }

    function resizeInfo(handle) {
        const part = selectedPart
        const lengthAxis = handle === "resize-left" || handle === "resize-right"
        const sign = handle === "resize-left" || handle === "resize-front" ? -1 : 1
        const xb = part.cutLocalBounds ? part.cutLocalBounds[0] : [-part.length / 2, part.length / 2]
        const zb = part.cutLocalBounds ? part.cutLocalBounds[2] : [-part.width / 2, part.width / 2]
        const i = sign > 0 ? 1 : 0
        const x = lengthAxis ? xb[i] : (xb[0] + xb[1]) / 2
        const z = lengthAxis ? (zb[0] + zb[1]) / 2 : zb[i]
        const world = objectPoint(x, z)
        const next = objectPoint(x + (lengthAxis ? 100 : 0), z + (lengthAxis ? 0 : 100))
        const p = viewport.mapFrom3DScene(world)
        const q = viewport.mapFrom3DScene(next)
        const opposite = partPoint(lengthAxis ? xb[1-i] : x, lengthAxis ? z : zb[1-i])
        let dx = q.x - p.x, dy = q.y - p.y
        let projected = Math.sqrt(dx*dx + dy*dy)
        const units = projected >= 2 ? 100 / projected : Math.max(1, scene.distance / width)
        if (projected < 2) {
            const transverse = partPoint(x + (lengthAxis ? 0 : 100), z + (lengthAxis ? 100 : 0))
            dx = p.y - transverse.y; dy = transverse.x - p.x
            projected = Math.hypot(dx, dy)
            if (projected < 2) {
                dx = lengthAxis ? 1 : 0; dy = lengthAxis ? 0 : 1; projected = 1
            }
        }
        dx /= projected; dy /= projected
        const distance = Math.hypot(p.x - opposite.x, p.y - opposite.y)
        const pad = Math.max(0, (22 - distance) / 2)
        return { px: p.x + sign * pad * dx, py: p.y + sign * pad * dy, x: dx, y: dy, units: units,
                 world: world, direction: next.minus(world).normalized() }
    }

    function rotationPosition() {
        const points = []
        const part = selectedPart
        const xb = part.cutLocalBounds ? part.cutLocalBounds[0] : [-part.length / 2, part.length / 2]
        const zb = part.cutLocalBounds ? part.cutLocalBounds[2] : [-part.width / 2, part.width / 2]
        for (const x of xb)
            for (const z of zb) points.push(partPoint(x, z))
        const right = Math.max(...points.map(p => p.x))
        const left = Math.min(...points.map(p => p.x))
        const top = Math.min(...points.map(p => p.y))
        return {x: Math.max(16, right + 18 < width - 16 ? right + 18 : left - 18),
                y: Math.min(height - 16, Math.max(16, top - 16))}
    }

    function cursorFor(handle) {
        if (["arc", "rotate", "fine"].indexOf(handle) >= 0) return "rotate"
        if (handle.indexOf("resize-") !== 0) return handle ? "axis" : ""
        const v = resizeInfo(handle)
        if (Math.abs(v.y) < .4) return "ew"
        if (Math.abs(v.x) < .4) return "ns"
        return v.x * v.y > 0 ? "nwse" : "nesw"
    }

    function nearestResizeHandle(x, y) {
        let closest = "resize-right", distance = Infinity
        if (!selectedPart) return closest
        for (const edge of ["resize-left", "resize-right", "resize-front", "resize-back"]) {
            const point = resizeInfo(edge)
            const metric = Math.hypot(point.px - x, point.py - y)
            if (metric < distance) { closest = edge; distance = metric }
        }
        return closest
    }

    function axisInfo(axis) {
        const start = projectedCenter()
        // Displayed CAD +Y points along world -Z. Drag distances use world axes.
        const worldSign = axis === "z" ? -1 : 1
        const endpoint = center.plus(axis === "x" ? Qt.vector3d(100, 0, 0) :
                                     axis === "z" ? Qt.vector3d(0, 0, -100) : Qt.vector3d(0, 100, 0))
        const end = viewport.mapFrom3DScene(endpoint)
        let dx = end.x - start.x, dy = end.y - start.y
        let projected = Math.sqrt(dx * dx + dy * dy)
        if (projected < 2) {
            dx = axis === "y" ? -1 : 1
            dy = -1
            projected = Math.sqrt(2)
            return {x: dx / projected, y: dy / projected, units: worldSign * Math.max(1, scene.distance / width)}
        }
        return {x: dx / projected, y: dy / projected, units: worldSign * 100 / projected}
    }

    function handleAt(x, y) {
        if (!visible) return ""
        if (selectedPart) {
            const rotate = rotationPosition()
            if (Math.hypot(x - rotate.x, y - rotate.y) <= 12) return "arc"
            for (const edge of ["resize-left", "resize-right", "resize-front", "resize-back"]) {
                const handle = resizeInfo(edge)
                if (Math.hypot(x - handle.px, y - handle.py) <= 8) return edge
            }
        }
        const center2d = projectedCenter()
        const dx = x - center2d.x, dy = y - center2d.y
        const radius = Math.sqrt(dx * dx + dy * dy)
        if (radius <= 10) return "free"
        let closest = "", best = 9
        for (const axis of ["x", "z", "y"]) {
            const v = axisInfo(axis)
            const along = dx * v.x + dy * v.y
            const across = Math.abs(dx * v.y - dy * v.x)
            if (along > 11 && along <= 68 && across < best) {
                closest = axis
                best = across
            }
        }
        if (closest) return closest
        if (Math.abs(radius - 47) <= 4) return "rotate"
        if (Math.abs(radius - 36) <= 4) return "fine"
        return ""
    }

    onPaint: {
        const ctx = getContext("2d")
        ctx.reset()
        if (!visible) return
        const center2d = projectedCenter()
        if (!isFinite(center2d.x) || !isFinite(center2d.y) || center2d.z < 0) return
        ctx.translate(center2d.x, center2d.y)
        ctx.lineWidth = 1.5
        for (const radius of [36, 47]) {
            ctx.strokeStyle = radius === 36 ? "#6dc8e0" : "#9aebff"
            ctx.beginPath(); ctx.arc(0, 0, radius, 0, Math.PI * 2); ctx.stroke()
        }
        ctx.font = "bold 11px sans-serif"
        ctx.textAlign = "center"
        ctx.textBaseline = "middle"
        for (const style of [["x", "X", "#ff596b"], ["z", "Y", "#55e390"], ["y", "Z", "#58a6ff"]]) {
            const v = axisInfo(style[0])
            ctx.strokeStyle = style[2]; ctx.fillStyle = style[2]; ctx.lineWidth = 2.5
            ctx.beginPath(); ctx.moveTo(10 * v.x, 10 * v.y); ctx.lineTo(55 * v.x, 55 * v.y); ctx.stroke()
            ctx.beginPath(); ctx.moveTo(63 * v.x, 63 * v.y)
            ctx.lineTo(52 * v.x - 5 * v.y, 52 * v.y + 5 * v.x)
            ctx.lineTo(52 * v.x + 5 * v.y, 52 * v.y - 5 * v.x); ctx.closePath(); ctx.fill()
            ctx.fillText(style[1], 72 * v.x, 72 * v.y)
        }
        ctx.fillStyle = "#083449"; ctx.strokeStyle = "#b9f7ff"; ctx.lineWidth = 2
        ctx.beginPath(); ctx.arc(0, 0, 7, 0, Math.PI * 2); ctx.fill(); ctx.stroke()
        ctx.translate(-center2d.x, -center2d.y)
        if (selectedPart) {
            ctx.fillStyle = "#092b42"; ctx.strokeStyle = "#94f6ff"; ctx.lineWidth = 1.5
            for (const edge of ["resize-left", "resize-right", "resize-front", "resize-back"]) {
                const handle = resizeInfo(edge)
                ctx.fillRect(handle.px - 4, handle.py - 4, 8, 8)
                ctx.strokeRect(handle.px - 4, handle.py - 4, 8, 8)
            }
            const rotate = rotationPosition()
            ctx.beginPath(); ctx.arc(rotate.x, rotate.y, 11, 0, Math.PI * 2); ctx.fill(); ctx.stroke()
            ctx.beginPath(); ctx.arc(rotate.x, rotate.y, 5.5, -.9, 4); ctx.stroke()
            ctx.beginPath(); ctx.moveTo(rotate.x - 4, rotate.y - 5)
            ctx.lineTo(rotate.x - 4, rotate.y - 1); ctx.lineTo(rotate.x, rotate.y - 4); ctx.stroke()
        }
    }
    onCenterChanged: requestPaint()
    onSelectedPartChanged: requestPaint()
    onVisibleChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    Connections {
        target: gizmo.scene
        function onYawChanged() { gizmo.requestPaint() }
        function onPitchChanged() { gizmo.requestPaint() }
        function onDistanceChanged() { gizmo.requestPaint() }
        function onPanXChanged() { gizmo.requestPaint() }
        function onPanYChanged() { gizmo.requestPaint() }
        function onPanZChanged() { gizmo.requestPaint() }
    }
}
