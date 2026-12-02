import assert from "node:assert/strict";
import test from "node:test";
import { resolveMarkdownLink } from "./readmeLinks.js";

test("lesson README links to the course README resolve inside the app", () => {
    assert.deepEqual(resolveMarkdownLink("lesson", "../README.md"), { docKey: "root", hash: "" });
    assert.deepEqual(resolveMarkdownLink("lesson", "../README.md#course-map"), { docKey: "root", hash: "#course-map" });
});

test("course README links back to lesson 16 resolve inside the app", () => {
    assert.deepEqual(resolveMarkdownLink("root", "16-user-feedback-loop/README.md"), { docKey: "lesson", hash: "" });
    assert.deepEqual(resolveMarkdownLink("root", "16-user-feedback-loop/README.md#running-the-lesson"), {
        docKey: "lesson",
        hash: "#running-the-lesson",
    });
});

test("same-document anchors stay on the current README", () => {
    assert.deepEqual(resolveMarkdownLink("lesson", "#running-the-lesson"), {
        docKey: "lesson",
        hash: "#running-the-lesson",
    });
});

test("external links are left to the browser", () => {
    assert.equal(resolveMarkdownLink("lesson", "https://langfuse.com"), null);
});

test("unknown repo-relative README links resolve to their GitHub destinations", () => {
    assert.deepEqual(resolveMarkdownLink("lesson", "../00a-platform-setup/"), {
        url: "https://github.com/IcodeNet/langfuse-101/blob/main/00a-platform-setup/README.md",
    });
    assert.deepEqual(resolveMarkdownLink("lesson", "../docs/capstone-prep.md"), {
        url: "https://github.com/IcodeNet/langfuse-101/blob/main/docs/capstone-prep.md",
    });
});