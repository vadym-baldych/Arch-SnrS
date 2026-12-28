// Ember: SDDM login screen (Qt 6).
// Your desktop wallpaper, with one frosted-glass panel in the middle.
// The wallpaper is kept in sync automatically (ember-login-wallpaper).
// Test without logging out:
//   sddm-greeter-qt6 --test-mode --theme /usr/share/sddm/themes/ember
import QtQuick
import QtQuick.Effects

Rectangle {
    id: root
    width: 1920
    height: 1080

    // ---------- palette (theme.conf can override) ----------
    readonly property color cBg:     config.bgColor || "#140f0d"
    readonly property color cText:   config.textColor || "#e8d5c4"
    readonly property color cDim:    config.dimColor || "#a89080"
    readonly property color cAccent: config.accentColor || "#f2a477"
    readonly property color cError:  config.errorColor || "#c2452d"
    // Light themes: dark text needs a more solid panel over a dark wallpaper
    readonly property bool lightTheme: cBg.hslLightness > 0.5
    readonly property color cLine:   Qt.rgba(cAccent.r, cAccent.g, cAccent.b, 0.18)
    readonly property string fontName: config.font || "JetBrainsMono Nerd Font"
    readonly property bool hasWallpaper: wallpaper.status === Image.Ready

    color: cBg

    // ---------- users & sessions (Repeater exposes every entry by index) ----------
    property int userIndex: userModel.lastIndex >= 0 ? userModel.lastIndex : 0
    property int sessionIndex: sessionModel.lastIndex >= 0 ? sessionModel.lastIndex : 0

    Item {
        visible: false
        Repeater {
            id: users
            model: userModel
            delegate: Item {
                property string uName: model.name
                property string rName: model.realName
            }
        }
        Repeater {
            id: sessions
            model: sessionModel
            delegate: Item {
                property string sName: model.name
            }
        }
    }

    readonly property var currentUser: users.count > 0 ? users.itemAt(userIndex) : null
    readonly property string userName: currentUser ? currentUser.uName : ""
    readonly property string displayName: currentUser ? (currentUser.rName || currentUser.uName) : ""
    readonly property string sessionName: sessions.count > 0 && sessions.itemAt(sessionIndex)
                                          ? sessions.itemAt(sessionIndex).sName : ""

    Component.onCompleted: {
        // First boot: prefer the uwsm-managed Hyprland session (autostart uses uwsm).
        if (sessionModel.lastIndex < 0) {
            for (var i = 0; i < sessions.count; i++) {
                if (sessions.itemAt(i).sName.toLowerCase().indexOf("uwsm") !== -1) {
                    sessionIndex = i
                    break
                }
            }
        }
        password.forceActiveFocus()
    }

    function login() {
        errorText.opacity = 0
        sddm.login(userName, password.text, sessionIndex)
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            password.text = ""
            errorText.opacity = 1
            shake.restart()
            password.forceActiveFocus()
        }
    }

    property date now: new Date()
    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.now = new Date()
    }

    // ---------- shared pieces ----------
    // Inline components only use `config` (a global context property), not
    // ids from this file, so they work regardless of id scoping.
    component Label: Text {
        color: config.textColor || "#e8d5c4"
        font.family: config.font || "JetBrainsMono Nerd Font"
        font.pixelSize: 13
        font.weight: Font.DemiBold
    }

    component IconButton: Label {
        id: btn
        signal clicked()
        font.pixelSize: 15
        color: area.containsMouse ? (config.accentColor || "#f2a477") : (config.dimColor || "#a89080")
        MouseArea {
            id: area
            anchors.fill: parent
            anchors.margins: -6
            hoverEnabled: true
            cursorShape: Qt.PointingHandCursor
            onClicked: btn.clicked()
        }
    }

    // ---------- wallpaper (same image as the desktop) ----------
    Image {
        id: wallpaper
        anchors.fill: parent
        source: config.background || "wallpaper/current"
        fillMode: Image.PreserveAspectCrop
        cache: false
    }

    // ---------- the frosted-glass panel ----------
    Item {
        id: panel
        width: 380
        height: content.implicitHeight + 64
        anchors.centerIn: parent

        // Blur exactly the part of the wallpaper behind the panel.
        ShaderEffectSource {
            id: behind
            anchors.fill: parent
            sourceItem: wallpaper
            sourceRect: Qt.rect(panel.x, panel.y, panel.width, panel.height)
            visible: false
        }
        Rectangle {
            id: panelShape
            anchors.fill: parent
            radius: 20
            visible: false
            layer.enabled: true
        }
        MultiEffect {
            anchors.fill: parent
            source: behind
            visible: root.hasWallpaper
            blurEnabled: true
            blur: Number(config.blur || 1.0)
            blurMax: 64
            maskEnabled: true
            maskSource: panelShape
        }
        // Warm tint + hairline border (more solid when there is no wallpaper)
        Rectangle {
            anchors.fill: parent
            radius: 20
            color: Qt.rgba(root.cBg.r, root.cBg.g, root.cBg.b, !root.hasWallpaper ? 0.9 : root.lightTheme ? 0.8 : 0.42)
            border.width: 1
            border.color: root.cLine
        }

        Column {
            id: content
            anchors.centerIn: parent
            width: parent.width - 64
            spacing: 6

            property real shakeX: 0
            transform: Translate { x: content.shakeX }
            SequentialAnimation {
                id: shake
                loops: 2
                NumberAnimation { target: content; property: "shakeX"; to: 10; duration: 45 }
                NumberAnimation { target: content; property: "shakeX"; to: -10; duration: 90 }
                NumberAnimation { target: content; property: "shakeX"; to: 0; duration: 45 }
            }

            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatTime(root.now, "HH:mm")
                color: root.cAccent
                font.pixelSize: 64
                font.weight: Font.ExtraBold
            }
            Label {
                anchors.horizontalCenter: parent.horizontalCenter
                text: Qt.formatDate(root.now, "dddd, d MMMM")
                font.pixelSize: 15
                font.weight: Font.Normal
            }

            Item { width: 1; height: 22 }

            // User (arrows only when there is more than one account)
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 14
                IconButton {
                    text: "‹"
                    visible: users.count > 1
                    onClicked: root.userIndex = (root.userIndex - 1 + users.count) % users.count
                }
                Label { text: root.displayName; font.pixelSize: 16 }
                IconButton {
                    text: "›"
                    visible: users.count > 1
                    onClicked: root.userIndex = (root.userIndex + 1) % users.count
                }
            }

            Item { width: 1; height: 6 }

            // Password
            Rectangle {
                width: parent.width
                height: 46
                radius: 12
                color: Qt.rgba(root.cBg.r, root.cBg.g, root.cBg.b, 0.55)
                border.width: 1
                border.color: password.activeFocus
                              ? Qt.rgba(root.cAccent.r, root.cAccent.g, root.cAccent.b, 0.55)
                              : root.cLine

                TextInput {
                    id: password
                    anchors.fill: parent
                    anchors.leftMargin: 16
                    anchors.rightMargin: 42
                    verticalAlignment: TextInput.AlignVCenter
                    echoMode: TextInput.Password
                    passwordCharacter: "•"
                    color: root.cText
                    selectionColor: root.cAccent
                    selectedTextColor: root.cBg
                    font.family: root.fontName
                    font.pixelSize: 15
                    clip: true
                    Keys.onReturnPressed: root.login()
                    Keys.onEnterPressed: root.login()
                }
                Label {
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.left: parent.left
                    anchors.leftMargin: 16
                    visible: password.text.length === 0
                    text: "Password..."
                    color: root.cDim
                    font.italic: true
                    font.weight: Font.Normal
                    font.pixelSize: 14
                }
                IconButton {
                    anchors.verticalCenter: parent.verticalCenter
                    anchors.right: parent.right
                    anchors.rightMargin: 14
                    text: "→"
                    color: password.text.length ? root.cAccent : root.cDim
                    onClicked: root.login()
                }
            }

            Label {
                id: errorText
                anchors.horizontalCenter: parent.horizontalCenter
                text: keyboard.capsLock ? "Wrong password (Caps Lock is on)" : "Wrong password"
                color: root.cError
                opacity: 0
                Behavior on opacity { NumberAnimation { duration: 150 } }
            }

            Item { width: 1; height: 4 }

            // Session (left) and power (right), quiet, at the bottom of the panel
            Item {
                width: parent.width
                height: 20
                Row {
                    anchors.left: parent.left
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 8
                    visible: sessions.count > 0
                    Label { text: "\uf108"; color: root.cDim }  // session
                    IconButton {
                        text: root.sessionName
                        font.pixelSize: 12
                        onClicked: root.sessionIndex = (root.sessionIndex + 1) % sessions.count
                    }
                }
                Row {
                    anchors.right: parent.right
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 16
                    IconButton { text: "󰒲"; visible: sddm.canSuspend; onClicked: sddm.suspend() }
                    IconButton { text: "\uf021"; visible: sddm.canReboot; onClicked: sddm.reboot() }
                    IconButton { text: "⏻"; visible: sddm.canPowerOff; onClicked: sddm.powerOff() }
                }
            }
        }
    }
}
