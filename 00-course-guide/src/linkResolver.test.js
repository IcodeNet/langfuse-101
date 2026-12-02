import assert from "node:assert/strict";
import test from "node:test";
import { getLessonDocPath, getLessonDocUrl, resolveRepoAssetLink, resolveRepoMarkdownLink } from "../../course-guide-shared/src/linkResolver.js";

test("lesson doc URLs point to README files by default", () => {
  assert.equal(getLessonDocPath({ path: "16-user-feedback-loop" }), "16-user-feedback-loop/README.md");
  assert.equal(
    getLessonDocUrl({ path: "00a-platform-setup" }),
    "https://github.com/IcodeNet/langfuse-101/blob/main/00a-platform-setup/README.md",
  );
});

test("relative README links resolve from the current lesson folder", () => {
  assert.equal(
    resolveRepoMarkdownLink("16-user-feedback-loop/README.md", "../00a-platform-setup/"),
    "https://github.com/IcodeNet/langfuse-101/blob/main/00a-platform-setup/README.md",
  );
  assert.equal(
    resolveRepoMarkdownLink("16-user-feedback-loop/README.md", "../docs/capstone-prep.md"),
    "https://github.com/IcodeNet/langfuse-101/blob/main/docs/capstone-prep.md",
  );
});

test("external and same-document links are preserved", () => {
  assert.equal(resolveRepoMarkdownLink("16-user-feedback-loop/README.md", "#running-the-lesson"), "#running-the-lesson");
  assert.equal(resolveRepoMarkdownLink("16-user-feedback-loop/README.md", "https://langfuse.com"), "https://langfuse.com");
});

test("relative README images resolve to raw GitHub asset URLs", () => {
  assert.equal(
    resolveRepoAssetLink("16-user-feedback-loop/README.md", "../docs/images/foundry-keys-location.png"),
    "https://raw.githubusercontent.com/IcodeNet/langfuse-101/main/docs/images/foundry-keys-location.png",
  );
  assert.equal(
    resolveRepoAssetLink("README.md", "docs/images/course-guide.png"),
    "https://raw.githubusercontent.com/IcodeNet/langfuse-101/main/docs/images/course-guide.png",
  );
});