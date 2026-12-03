import QtQuick

Item {
    id: surface
    property bool active: false
    property bool pressed: false
    property bool hovered: false
    property real radius: 12
    Rectangle {
        x: -1; y: 3; width: parent.width+2; height: parent.height+1
        radius: surface.radius+1; color: uiTheme.shadow; opacity: surface.pressed ? .08 : .25
        Behavior on opacity { NumberAnimation { duration: uiMetrics.animationMs } }
    }
    Rectangle {
        anchors.fill: parent; radius: surface.radius
        border.width: 1; border.color: surface.active ? uiTheme.cyan : uiTheme.border
        gradient: Gradient {
            GradientStop { position: 0; color: surface.active ? uiTheme.activeTop : surface.pressed ? uiTheme.buttonBottom : uiTheme.buttonTop; Behavior on color { ColorAnimation { duration: uiMetrics.animationMs } } }
            GradientStop { position: .45; color: surface.active ? uiTheme.blue : uiTheme.input }
            GradientStop { position: 1; color: surface.active ? uiTheme.activeBottom : uiTheme.buttonBottom }
        }
    }
    Rectangle {
        anchors.fill: parent; anchors.margins: 1.5; radius: surface.radius-1
        color: "transparent"; border.width: 1
        border.color: surface.active ? uiTheme.cyan : uiTheme.bevel; opacity: .27
    }
    Rectangle {
        anchors.fill: parent; radius: surface.radius
        color: uiTheme.white; opacity: surface.hovered ? .13 : 0
        Behavior on opacity { NumberAnimation { duration: uiMetrics.animationMs } }
    }
}
