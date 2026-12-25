import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.Greetd
import "file:///usr/share/omarchy/default/splash/ui"

// Omarchy's login screen (its greeter.qml), which also offers Platelet: the names of both in the bottom-left
// corner, and F2 or a click to choose. It draws with Omarchy's own files, so it looks as the rest of it does.
// Omarchy comes first every time, so after a Platelet that doesn't start, the password alone is the way back.
ShellRoot {
  id: root

  readonly property var sessions: [
    { name: "Omarchy", command: ["/usr/share/omarchy/default/splash/login-session"] },
    { name: "Platelet", command: ["/usr/bin/platelet", "login"] }
  ]
  property int chosen: 0

  // What Splash.qml asks of the shell that it is in.
  property string phase: "password"
  property real progress: 0
  readonly property var colors: theme.colors
  readonly property Password password: Password { editable: root.phase === "password" }
  readonly property Layouts layouts: Layouts {
    layout: Quickshell.env("OMARCHY_SPLASH_XKBLAYOUT") ?? ""
    variant: Quickshell.env("OMARCHY_SPLASH_XKBVARIANT") ?? ""
    onIndexChanged: {
      switchLayout.command = ["hyprctl", "switchxkblayout", "all", String(index)]
      switchLayout.running = true
    }
  }

  function dismiss() { password.clear() }

  function showPointer() { pointerOn.running = true }

  function submit() {
    if (phase !== "password") return
    pending = password.take()
    phase = "progress"
    fakeProgress.restart()
    Greetd.createSession(Quickshell.env("OMARCHY_GREETER_USER") ?? "")
  }

  // The password, until PAM asks for it.
  property string pending: ""

  function refuse() {
    pending = ""
    password.failed = true
    phase = "password"
    fakeProgress.stop()
    progress = 0
  }

  Connections {
    target: Greetd

    function onAuthMessage(message, error, responseRequired, echoResponse) {
      if (!responseRequired) return
      // PAM asks for the password once. There is no field here for anything that it asks after that.
      if (root.pending === "") {
        Greetd.cancelSession()
        root.refuse()
        return
      }
      Greetd.respond(root.pending)
      root.pending = ""
    }

    function onReadyToLaunch() { Greetd.launch(root.sessions[root.chosen].command, [], true) }

    function onAuthFailure(message) { root.refuse() }

    function onError(error) {
      console.warn("greetd:", error)
      root.refuse()
    }
  }

  Process { id: switchLayout }

  Process {
    id: pointerOn
    command: ["hyprctl", "eval", "hl.config({ cursor = { invisible = false } })"]
  }

  SplashColors {
    id: theme
    path: "/var/lib/omarchy/login/colors"
  }

  NumberAnimation {
    id: fakeProgress
    target: root
    property: "progress"
    from: 0
    to: 0.7
    duration: 15000
    easing.type: Easing.OutQuad
  }

  Variants {
    model: Quickshell.screens

    Splash {
      required property var modelData
      screen: modelData
      shell: root

      Shortcut {
        sequence: "F2"
        enabled: root.phase === "password"
        onActivated: root.chosen = (root.chosen + 1) % root.sessions.length
      }

      Row {
        anchors.left: parent.left
        anchors.bottom: parent.bottom
        anchors.margins: 32
        spacing: 24
        visible: root.phase === "password"

        Repeater {
          model: root.sessions

          Text {
            required property var modelData
            required property int index
            readonly property bool chosen: index === root.chosen

            text: modelData.name
            font.family: "Noto Sans Mono"
            font.pixelSize: 16
            color: chosen ? root.colors.foreground : Qt.alpha(root.colors.foreground, 0.45)

            Rectangle {
              anchors.top: parent.bottom
              anchors.topMargin: 4
              width: parent.width
              height: 2
              color: root.colors.accent
              visible: parent.chosen
            }

            MouseArea {
              anchors.fill: parent
              anchors.margins: -8
              onClicked: root.chosen = parent.index
            }
          }
        }

        Text {
          text: "F2"
          font.family: "Noto Sans Mono"
          font.pixelSize: 16
          color: Qt.alpha(root.colors.foreground, 0.45)
        }
      }
    }
  }
}
