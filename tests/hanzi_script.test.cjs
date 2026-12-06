// Regression coverage for the live "Lyrics script" transform.
// Run from the plugin root: node tests/hanzi_script.test.cjs
"use strict";

const fs = require("fs");
const path = require("path");
const vm = require("vm");
const assert = require("assert");

const source = fs.readFileSync(path.join(__dirname, "..", "HanziScript.js"), "utf8")
    .replace(/^\.pragma library\s*/, "");
const sandbox = { module: { exports: {} }, exports: {}, Object, Array, String, Math, RegExp };
vm.runInNewContext(source, sandbox);
const H = sandbox.module.exports;

function test(name, body) {
    try {
        body();
        console.log("ok - " + name);
    } catch (error) {
        console.error("not ok - " + name);
        throw error;
    }
}

test("detects Simplified and Traditional sources", () => {
    assert.strictEqual(H.detectScript("我们明天见"), "simplified");
    assert.strictEqual(H.detectScript("我們明天見"), "traditional");
    assert.strictEqual(H.detectScript("hello world"), "other");
    assert.strictEqual(H.detectScript("こんにちは世界"), "other");
    assert.strictEqual(H.detectScript("안녕 世界"), "other");
});

test("converts only Simplified text to Traditional", () => {
    assert.strictEqual(H.convertText("我们明天见", "Traditional"), "我們明天見");
    assert.strictEqual(H.convertText("我們明天見", "Traditional"), "我們明天見");
    assert.strictEqual(H.convertText("hello", "Traditional"), "hello");
    assert.strictEqual(H.convertText("こんにちは", "Traditional"), "こんにちは");
});

test("converts only Traditional text to Simplified", () => {
    assert.strictEqual(H.convertText("我們明天見", "Simplified"), "我们明天见");
    assert.strictEqual(H.convertText("我们明天见", "Simplified"), "我们明天见");
    assert.strictEqual(H.convertText("hello", "Simplified"), "hello");
});

test("Auto leaves the text untouched", () => {
    assert.strictEqual(H.convertText("我们明天见", "Auto"), "我们明天见");
    assert.strictEqual(H.convertLines([{ text: "我们" }], "Auto")[0].text, "我们");
});

test("line text and every word stay consistent", () => {
    const line = {
        start: 1,
        end: 2,
        text: "我们明天见",
        words: [
            { start: 1, end: 1.5, text: "我们" },
            { start: 1.5, end: 2, text: "明天见" }
        ]
    };
    const converted = H.convertLine(line, "Traditional");
    assert.notStrictEqual(converted, line);
    assert.strictEqual(converted.text, "我們明天見");
    assert.strictEqual(converted.start, 1);
    assert.strictEqual(converted.end, 2);
    assert.strictEqual(converted.words.map((word) => word.text).join(""), converted.text);
    assert.strictEqual(line.text, "我们明天见", "the source document is not mutated");
});

test("convertLines keeps the array identity when nothing changes", () => {
    const lines = [{ start: 0, end: 1, text: "hello" }];
    assert.strictEqual(H.convertLines(lines, "Traditional"), lines);
    assert.strictEqual(H.convertLines([], "Traditional").length, 0);
});

test("normalizeTarget accepts BCP 47 and menu values", () => {
    assert.strictEqual(H.normalizeTarget("Traditional"), "traditional");
    assert.strictEqual(H.normalizeTarget("zh-Hant"), "traditional");
    assert.strictEqual(H.normalizeTarget("Simplified"), "simplified");
    assert.strictEqual(H.normalizeTarget("zh-Hans"), "simplified");
    assert.strictEqual(H.normalizeTarget(" Auto "), "auto");
});

console.log("hanzi_script: all assertions passed");
