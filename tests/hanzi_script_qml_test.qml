// Qt QML regression coverage for the generated HanziScript.js module.
//
// Qt's QJSEngine splits strings into UTF-16 code units, unlike Node's
// Array.from().  The table contains astral CJK characters, so this test runs
// under the same engine the plugin uses and catches any misalignment.
//
// Run from the plugin root:
//   QT_ASSUME_STDERR_HAS_CONSOLE=1 QT_QPA_PLATFORM=offscreen \
//       qml6 tests/hanzi_script_qml_test.qml
import QtQuick
import "../HanziScript.js" as H

Window {
    width: 10
    height: 10
    visible: true

    Component.onCompleted: {
        var failures = []
        function eq(actual, expected, label) {
            if (actual !== expected) failures.push(label + ": " + actual + " != " + expected)
        }

        eq(H.detectScript("我们明天见"), "simplified", "detect simplified")
        eq(H.detectScript("我們明天見"), "traditional", "detect traditional")
        eq(H.detectScript("こんにちは世界"), "other", "detect Japanese")
        eq(H.detectScript("안녕 世界"), "other", "detect Korean")
        eq(H.detectScript("hello world"), "other", "detect non-Chinese")

        eq(H.convertText("我们明天见", "Traditional"), "我們明天見", "Simplified to Traditional")
        eq(H.convertText("我們明天見", "Traditional"), "我們明天見", "Traditional stays Traditional")
        eq(H.convertText("我們明天見", "Simplified"), "我们明天见", "Traditional to Simplified")
        eq(H.convertText("我们明天见", "Simplified"), "我们明天见", "Simplified stays Simplified")
        eq(H.convertText("hello 我们", "Traditional"), "hello 我們", "mixed text keeps English")

        var line = {
            start: 1,
            end: 2,
            text: "我们明天见",
            words: [
                {start: 1, end: 1.5, text: "我们"},
                {start: 1.5, end: 2, text: "明天见"}
            ]
        }
        var converted = H.convertLine(line, "Traditional")
        eq(converted.text, "我們明天見", "line text")
        eq(converted.start, 1, "line start preserved")
        eq(converted.end, 2, "line end preserved")
        eq(converted.words.map(function(word) { return word.text }).join("|"),
            "我們|明天見", "word text")
        eq(line.text, "我们明天见", "source line is not mutated")
        eq(H.convertLines([line], "Auto")[0], line, "Auto keeps identity")

        // Astral characters surround known pairs in the source tables. If the
        // engine splits them by UTF-16 unit, these mappings shift and fail.
        eq(H.toTraditional("㓆㛟们"), "𠗣𡞵們", "astral table alignment")
        eq(H.toSimplified("㗲㜢們"), "𠵾𡞱们", "astral reverse alignment")

        if (failures.length) {
            console.log("hanzi_script QML: FAIL\n" + failures.join("\n"))
            Qt.exit(1)
        } else {
            console.log("hanzi_script QML: all assertions passed")
            Qt.exit(0)
        }
    }
}
