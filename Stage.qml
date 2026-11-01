import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs.Commons as Commons
import "KaraokeModel.js" as KaraokeModel

Item {
    id: root
    property var shell: null
    property var service: null
    property var manifest: null
    property bool opened: false
    property var focusedScreen: null
    readonly property alias surface: window
    readonly property alias lyric: currentLyric
    readonly property alias lyricSlot: lyricSlot
    readonly property alias nextLyric: upcomingLyric
    readonly property alias translation: translatedText
    readonly property alias attribution: translationAttribution
    readonly property alias countdown: countdownText
    readonly property alias trace: progressTrace
    readonly property alias card: lyricCard
    readonly property bool singing: root.service && root.service.state === "ready"
        && (root.service.timing === "word" || root.service.timing === "line")
    readonly property bool gap: root.singing && (root.service.projectionState === "interlude"
        || (root.service.projectionState === "before_first"
            && root.service.leadInDuration >= KaraokeModel.interludeThreshold()))
    readonly property bool hasLine: root.singing && root.service.projectionState === "line"
        && !!root.service.currentLine
    readonly property bool hasNext: root.singing && !!root.service.nextLine
    readonly property bool hasCountdown: root.gap && root.service.countdownStep > 0
    readonly property bool lyricWrap: !!currentLyric.line
        && lyricMetrics.advanceWidth(String(currentLyric.line.text || "")) > lyricSlot.width

    function open() {
        var focused = Hyprland.focusedMonitor
        for (var i = 0; i < Quickshell.screens.length; i++) {
            if (focused && Quickshell.screens[i].name === focused.name) {
                root.focusedScreen = Quickshell.screens[i]
                break
            }
        }
        if (!root.focusedScreen) root.focusedScreen = Quickshell.screens[0]
        root.opened = true
    }
    function close() { root.opened = false }

    PanelWindow {
        id: window
        visible: root.opened && root.service && root.service.settingsApplied === true
            && (root.hasLine || root.hasNext || root.hasCountdown)
        screen: root.focusedScreen
        anchors {
            top: root.service && (root.service.stagePosition === "Top right"
                || root.service.stagePosition === "Top left")
            bottom: !root.service || (root.service.stagePosition !== "Top right"
                && root.service.stagePosition !== "Top left")
            left: root.service && (root.service.stagePosition === "Top left"
                || root.service.stagePosition === "Bottom left")
            right: root.service && (root.service.stagePosition === "Top right"
                || root.service.stagePosition === "Bottom right")
        }
        margins { top: 24; bottom: 24; left: 24; right: 24 }
        implicitWidth: root.focusedScreen ? Math.min(480, root.focusedScreen.width * 0.35) : 400
        implicitHeight: lyricCard.implicitHeight
        color: "transparent"
        exclusionMode: ExclusionMode.Normal
        WlrLayershell.namespace: "n501-karaoke-stage"
        WlrLayershell.layer: WlrLayer.Overlay
        WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
        mask: Region {}

        FontMetrics {
            id: lyricMetrics
            font.family: Commons.Style.font.family
            font.pixelSize: Commons.Style.font.body
        }

        Rectangle {
            id: lyricCard
            anchors.fill: parent
            implicitHeight: content.implicitHeight + 32
            radius: 16
            color: Qt.rgba(Commons.Color.background.r, Commons.Color.background.g, Commons.Color.background.b, 0.85)

            Column {
                id: content
                width: parent.width - 32
                anchors.centerIn: parent
                spacing: 8

                Item {
                    id: lyricSlot
                    visible: root.hasLine
                    width: parent.width
                    height: visible ? currentLyric.implicitHeight : 0
                    KaraokeLine {
                        id: currentLyric
                        visible: root.hasLine
                        width: root.lyricWrap ? parent.width
                            : Math.min(parent.width, lyricMetrics.advanceWidth(
                                String(root.service && root.service.currentLine
                                    ? root.service.currentLine.text || "" : "")) + 2)
                        height: implicitHeight
                        anchors.horizontalCenter: parent.horizontalCenter
                        line: root.service ? root.service.currentLine : null
                        position: root.service ? root.service.position : 0
                        wordTiming: root.service ? root.service.timing === "word" : false
                        playing: root.service && root.service.activePlayer
                            ? root.service.activePlayer.isPlaying : true
                        motionEnabled: root.service ? root.service.motionEnabled !== false : true
                        trackKey: root.service ? String(root.service.trackKey || "") : ""
                        segmentEnabled: false
                        wrapEnabled: root.lyricWrap
                        foreground: root.service && root.service.timing === "line"
                            ? Commons.Color.accent : Commons.Color.popups.text
                        accent: Commons.Color.accent
                        fontSize: Commons.Style.font.body
                    }
                    Binding {
                        target: currentLyric.paintedText
                        property: "maximumLineCount"
                        value: 2
                    }
                }
                Text {
                    id: translatedText
                    visible: root.hasLine && root.service.translationsVisible !== false
                        && text !== ""
                    width: parent.width
                    height: implicitHeight
                    textFormat: Text.PlainText
                    text: root.hasLine ? String(root.service.currentLine.translation || "") : ""
                    color: Commons.Color.muted
                    font.family: Commons.Style.font.family
                    font.pixelSize: Commons.Style.font.body
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    maximumLineCount: 2
                    elide: Text.ElideRight
                }
                Text {
                    id: translationAttribution
                    visible: translatedText.visible && root.service
                        && root.service.targetTranslationVisible === true
                    width: parent.width
                    text: root.service && root.service.translationOrigin === "provider"
                        ? root.service.providerLabel(root.service.provider) + " · provider translation"
                        : "DeepL · machine translation"
                    textFormat: Text.PlainText
                    color: Commons.Color.muted
                    font.family: Commons.Style.font.family
                    font.pixelSize: Commons.Style.font.caption
                    horizontalAlignment: Text.AlignHCenter
                }
                KaraokeLine {
                    id: upcomingLyric
                    visible: root.hasNext
                    width: parent.width
                    height: visible ? implicitHeight : 0
                    line: root.hasNext ? root.service.nextLine : null
                    position: line ? line.start : 0
                    motionEnabled: false
                    wordTiming: false
                    segmentEnabled: false
                    wrapEnabled: true
                    foreground: Commons.Color.muted
                    fontSize: Commons.Style.font.body
                }
                Binding {
                    target: upcomingLyric.paintedText
                    property: "maximumLineCount"
                    value: 2
                }
                Item {
                    id: progressTrace
                    visible: root.hasCountdown
                    width: parent.width
                    height: visible ? 8 : 0
                    readonly property real progress: root.service
                        ? root.service.projectionState === "before_first"
                            ? root.service.leadInProgress : root.service.interludeProgress : 0
                    Rectangle {
                        anchors.centerIn: parent
                        width: parent.width * 0.7
                        height: 3
                        radius: 1.5
                        color: Commons.Color.muted
                        opacity: 0.5
                    }
                    Rectangle {
                        x: parent.width * 0.15
                        anchors.verticalCenter: parent.verticalCenter
                        width: parent.width * 0.7 * Math.max(0, Math.min(1, progressTrace.progress))
                        height: 3
                        radius: 1.5
                        color: Commons.Color.accent
                    }
                }
                Text {
                    id: countdownText
                    visible: root.hasCountdown
                    width: parent.width
                    height: implicitHeight
                    horizontalAlignment: Text.AlignHCenter
                    text: root.service ? root.service.countdownStep === 3 ? "● ● ●"
                        : root.service.countdownStep === 2 ? "● ● ○" : "● ○ ○" : ""
                    color: Commons.Color.accent
                    font.family: Commons.Style.font.family
                    font.pixelSize: Commons.Style.font.body
                }
            }
        }
    }
}
