import QtQuick
import QtQuick.Controls

Rectangle {
    id: button
    property string iconName: "cube"
<<<<<<< HEAD
=======
    property url iconSource: assetRoot + "icons/viewer/" + iconName + (active ? "-active.svg" : ".svg")
>>>>>>> 033156a (Update nail placement settings and improve UI design)
    property string label: ""
    property string tip: label
    property bool active: false
    property bool dropdown: false
    property int extent: 44
    signal clicked()
    width: label ? 58 : extent
    height: label ? 62 : extent
    radius: 13
    color: "transparent"
    border.width: 1
    border.color: active || activeFocus || mouse.containsMouse ? uiTheme.cyan : uiTheme.border
    Behavior on border.color { ColorAnimation { duration: uiMetrics.animationMs } }
    Rectangle {
        anchors.fill: parent; anchors.margins: -3; radius: parent.radius+3
        color: "transparent"; border.width: 3; border.color: uiTheme.cyan
        opacity: button.active ? 0.12 : mouse.containsMouse ? 0.07 : 0
        Behavior on opacity { NumberAnimation { duration: uiMetrics.animationMs } }
    }
    RaisedSurface {
        anchors.fill: parent; anchors.margins: 1
        radius: parent.radius-1; active: button.active
        pressed: mouse.pressed; hovered: mouse.containsMouse
    }
    Column {
        anchors.centerIn: parent; spacing: 3
<<<<<<< HEAD
        Image { anchors.horizontalCenter: parent.horizontalCenter; width: button.label ? (button.height < 50 ? 20 : 25) : Math.min(27,button.extent-8); height: width; source: assetRoot + "icons/viewer/"+button.iconName+(button.active ? "-active.svg" : ".svg"); sourceSize.width: width*Screen.devicePixelRatio; sourceSize.height: height*Screen.devicePixelRatio }
=======
        Image { anchors.horizontalCenter: parent.horizontalCenter; width: button.label ? (button.height < 50 ? 20 : 25) : Math.min(27,button.extent-8); height: width; source: button.iconSource; sourceSize.width: width*Screen.devicePixelRatio; sourceSize.height: height*Screen.devicePixelRatio }
>>>>>>> 033156a (Update nail placement settings and improve UI design)
        Text { anchors.horizontalCenter: parent.horizontalCenter; visible: button.label !== ""; text: button.label; color: button.active ? uiTheme.white : uiTheme.text; font.pixelSize: button.height < 50 ? 10 : 12 }
    }
    MouseArea { id: mouse; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: button.clicked() }
    Image {
        visible: button.dropdown; width: 10; height: 10
        anchors.right: parent.right; anchors.rightMargin: 5; anchors.verticalCenter: parent.verticalCenter
        source: assetRoot + "icons/viewer/chevron.svg"
    }
    ToolTip {
        id: tooltip
        visible: mouse.containsMouse && button.tip !== ""
        text: button.tip; delay: 550
        contentItem: Text { text: tooltip.text; color: uiTheme.text; font.pixelSize: 12 }
        background: Rectangle { color: uiTheme.highlight; border.color: uiTheme.border; radius: 7 }
    }
    Keys.onSpacePressed: clicked()
    Keys.onReturnPressed: clicked()
    activeFocusOnTab: true
    Accessible.role: Accessible.Button
    Accessible.name: tip
    Accessible.onPressAction: clicked()
}
