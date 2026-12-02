import assert from "node:assert/strict";
import test from "node:test";
import { escapeHtml, slugifyHeading } from "./markdownUtils.js";

test("slugifyHeading normalizes headings into stable anchors", () => {
    assert.equal(slugifyHeading("Running the Lesson"), "running-the-lesson");
    assert.equal(slugifyHeading("Score Configs & Annotation"), "score-configs--annotation");
    assert.equal(slugifyHeading("<strong>Hello</strong> &amp; Goodbye"), "hello--goodbye");
});

test("escapeHtml escapes dangerous characters for injected HTML attributes", () => {
    assert.equal(
        escapeHtml('<tag attr="x"> & y\'z'),
        "&lt;tag attr=&quot;x&quot;&gt; &amp; y&#39;z",
    );
});
