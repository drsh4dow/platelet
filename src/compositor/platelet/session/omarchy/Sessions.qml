import QtQuick

// The names of both desktops in the bottom-left corner of Omarchy's login screen, and F2 or a click to choose.
// `shell` is Omarchy's greeter.qml, with the `chosen` that our `quickshell` gives it.
Row {
  id: sessions

  required property var shell

  anchors.left: parent.left
  anchors.bottom: parent.bottom
  anchors.margins: 32
  spacing: 24
  visible: shell.phase === "password"

  Shortcut {
    sequence: "F2"
    enabled: sessions.visible
    onActivated: sessions.shell.chosen = 1 - sessions.shell.chosen
  }

  component Label: Text {
    property bool bright: false

    font.family: "Noto Sans Mono"
    font.pixelSize: 16
    color: bright ? sessions.shell.colors.foreground : Qt.alpha(sessions.shell.colors.foreground, 0.45)
  }

  Repeater {
    model: ["Omarchy", "Platelet"]

    Label {
      required property string modelData
      required property int index

      text: modelData
      bright: index === sessions.shell.chosen

      Rectangle {
        anchors.top: parent.bottom
        anchors.topMargin: 4
        width: parent.width
        height: 2
        color: sessions.shell.colors.accent
        visible: parent.bright
      }

      MouseArea {
        anchors.fill: parent
        anchors.margins: -8
        onClicked: sessions.shell.chosen = parent.index
      }
    }
  }

  Label { text: "F2" }
}
