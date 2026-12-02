import assert from "node:assert/strict";
import test from "node:test";
import { resolveMarkdownLink } from "./readmeLinks.js";

test("lesson README links to the course README resolve inside the app", () => {
    assert.deepEqual(resolveMarkdownLink("lesson", "../README.md"), { docKey: "root", hash: "" });
    assert.deepEqual(resolveMarkdownLink("lesson", "../README.md#course-map"), { docKey: "root", hash: "#course-map" });
});

test("course README links to the local guide resolve inside the app", () => {
    assert.deepEqual(resolveMarkdownLink("root", "98-evals/content/lesson.md"), { docKey: "lesson", hash: "" });
    assert.deepEqual(resolveMarkdownLink("root", "98-evals/content/lesson.md#operating-the-loop"), {
        docKey: "lesson",
        hash: "#operating-the-loop",
    });
});

test("same-document anchors stay on the current README", () => {
    assert.deepEqual(resolveMarkdownLink("lesson", "#operating-the-loop"), {
        docKey: "lesson",
        hash: "#operating-the-loop",
    });
});

test("external links are left to the browser", () => {
    assert.equal(resolveMarkdownLink("lesson", "https://langfuse.com"), null);
});

test("unknown repo-relative links are not exposed from the standalone app", () => {
    assert.equal(resolveMarkdownLink("lesson", "../00a-platform-setup/"), null);
    assert.equal(resolveMarkdownLink("lesson", "../docs/capstone-prep.md"), null);
});