#!/usr/bin/python3
"""Generate HanziScript.js from lyrics_core/lyrics/hanzi_fold.py.

The plugin owns a single-character Simplified/Traditional table derived from
OpenCC.  QML needs the same table for the live "Lyrics script" display
setting, but the QML engine cannot import Python.  This script copies the four
positionally aligned strings into a small JavaScript module so both sides stay
in sync.

Run from the plugin root:

    python3 tools/generate_hanzi_script.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PLUGIN_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PLUGIN_DIR))

from lyrics_core.lyrics import hanzi_fold  # noqa: E402


def js_string(value: str) -> str:
    """JSON string literal is also a valid JavaScript string literal."""
    return json.dumps(value, ensure_ascii=False).replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


TEMPLATE = r'''.pragma library

// Generated from lyrics_core/lyrics/hanzi_fold.py. Do not edit by hand.
// Single-character Simplified <-> Traditional table derived from OpenCC
// TSCharacters/STCharacters (Apache-2.0, https://github.com/BYVoid/OpenCC).
// Conversion is best-effort: one-to-many Simplified forms keep their first
// Traditional candidate. Detection and conversion never touch the network.

var T2S_FROM = __T2S_FROM__
var T2S_TO = __T2S_TO__
var S2T_FROM = __S2T_FROM__
var S2T_TO = __S2T_TO__

// Qt's QJSEngine implements Array.from(string) over UTF-16 code units rather
// than code points, which misaligns the astral characters in these tables.
// Split surrogate pairs ourselves so both engines see the same code points.
function splitCodePoints(text) {
    var points = []
    var index = 0
    var length = text.length
    while (index < length) {
        var unit = text.charCodeAt(index)
        if (unit >= 0xd800 && unit <= 0xdbff && index + 1 < length) {
            var next = text.charCodeAt(index + 1)
            if (next >= 0xdc00 && next <= 0xdfff) {
                points.push(text.charAt(index) + text.charAt(index + 1))
                index += 2
                continue
            }
        }
        points.push(text.charAt(index))
        index += 1
    }
    return points
}

function buildMap(from, to) {
    var keys = splitCodePoints(from)
    var values = splitCodePoints(to)
    var map = {}
    var count = Math.min(keys.length, values.length)
    for (var i = 0; i < count; i++) map[keys[i]] = values[i]
    return map
}

var _t2s = buildMap(T2S_FROM, T2S_TO)
var _s2t = buildMap(S2T_FROM, S2T_TO)

var NON_CHINESE = /[\u3040-\u30ff\u31f0-\u31ff\u1100-\u11ff\u3130-\u318f\uac00-\ud7af]/

function has(map, key) {
    return Object.prototype.hasOwnProperty.call(map, key)
}

function normalizeTarget(value) {
    var text = String(value === undefined || value === null ? "" : value).toLowerCase()
    if (text === "traditional" || text === "zh-hant" || text === "hant"
            || text === "繁體" || text === "繁体") return "traditional"
    if (text === "simplified" || text === "zh-hans" || text === "hans"
            || text === "簡體" || text === "简体") return "simplified"
    return "auto"
}

// Count code points that exist only in one direction of the table. A source
// that is already Traditional, or is not Chinese at all, produces no
// Simplified signal and is therefore left untouched.
function detectScript(text) {
    var value = typeof text === "string" ? text : String(text === undefined || text === null ? "" : text)
    if (value === "" || NON_CHINESE.test(value)) return "other"
    var chars = splitCodePoints(value)
    var simplified = 0
    var traditional = 0
    for (var i = 0; i < chars.length; i++) {
        var c = chars[i]
        var inS = has(_s2t, c)
        var inT = has(_t2s, c)
        if (inS && !inT) simplified++
        else if (inT && !inS) traditional++
    }
    if (simplified === 0 && traditional === 0) return "other"
    if (simplified > traditional) return "simplified"
    if (traditional > simplified) return "traditional"
    return "ambiguous"
}

function mapText(text, map) {
    var chars = splitCodePoints(text)
    var output = ""
    for (var i = 0; i < chars.length; i++) {
        var c = chars[i]
        output += has(map, c) ? map[c] : c
    }
    return output
}

function toTraditional(text) {
    var value = typeof text === "string" ? text : String(text === undefined || text === null ? "" : text)
    return mapText(value, _s2t)
}

function toSimplified(text) {
    var value = typeof text === "string" ? text : String(text === undefined || text === null ? "" : text)
    return mapText(value, _t2s)
}

function lineSample(line) {
    if (!line || typeof line !== "object") return ""
    if (typeof line.text === "string" && line.text !== "") return line.text
    if (!Array.isArray(line.words)) return ""
    var sample = ""
    for (var i = 0; i < line.words.length; i++) {
        var word = line.words[i]
        if (word && typeof word.text === "string") sample += word.text
    }
    return sample
}

function convertText(text, target) {
    var mode = normalizeTarget(target)
    var value = typeof text === "string" ? text : String(text === undefined || text === null ? "" : text)
    if (mode === "auto" || value === "") return value
    var detected = detectScript(value)
    if (mode === "traditional" && detected === "simplified") return mapText(value, _s2t)
    if (mode === "simplified" && detected === "traditional") return mapText(value, _t2s)
    return value
}

// Decide at line level so line.text and every word share one map and still
// concatenate to the same string, keeping word offsets and fill contracts.
function convertLine(line, target) {
    var mode = normalizeTarget(target)
    if (mode === "auto" || !line || typeof line !== "object") return line
    var detected = detectScript(lineSample(line))
    var map = mode === "traditional" && detected === "simplified" ? _s2t
        : mode === "simplified" && detected === "traditional" ? _t2s : null
    if (map === null) return line
    var changed = false
    var text = typeof line.text === "string" ? line.text : ""
    var newText = mapText(text, map)
    if (newText !== text) changed = true
    var newWords = null
    if (Array.isArray(line.words)) {
        newWords = new Array(line.words.length)
        for (var i = 0; i < line.words.length; i++) {
            var word = line.words[i]
            if (!word || typeof word.text !== "string") {
                newWords[i] = word
                continue
            }
            var wordText = mapText(word.text, map)
            if (wordText !== word.text) {
                newWords[i] = Object.assign({}, word, {text: wordText})
                changed = true
            } else newWords[i] = word
        }
    }
    if (!changed) return line
    var copy = Object.assign({}, line, {text: newText})
    if (newWords !== null) copy.words = newWords
    return copy
}

// Returns the input array unchanged when nothing needs converting, so the
// QML binding keeps a stable identity for its cache.
function convertLines(lines, target) {
    var mode = normalizeTarget(target)
    if (mode === "auto" || !Array.isArray(lines) || lines.length === 0) return lines
    var output = null
    for (var i = 0; i < lines.length; i++) {
        var converted = convertLine(lines[i], mode)
        if (converted !== lines[i]) {
            if (output === null) output = lines.slice()
            output[i] = converted
        }
    }
    return output === null ? lines : output
}

if (typeof module !== "undefined" && module.exports) {
    module.exports = {
        detectScript: detectScript,
        normalizeTarget: normalizeTarget,
        toTraditional: toTraditional,
        toSimplified: toSimplified,
        convertText: convertText,
        convertLine: convertLine,
        convertLines: convertLines
    }
}
'''


def main() -> int:
    pairs = {
        "__T2S_FROM__": hanzi_fold._TRADITIONAL,
        "__T2S_TO__": hanzi_fold._SIMPLIFIED,
        "__S2T_FROM__": hanzi_fold._SIMPLIFIED_KEYS,
        "__S2T_TO__": hanzi_fold._TRADITIONAL_VALUES,
    }
    for name, value in pairs.items():
        if not all(len(char) == 1 for char in value):
            raise SystemExit(f"{name} contains a multi-code-point entry")
    body = TEMPLATE
    for name, value in pairs.items():
        body = body.replace(name, js_string(value))
    output = PLUGIN_DIR / "HanziScript.js"
    output.write_text(body, encoding="utf-8")
    print(f"wrote {output} ({output.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
