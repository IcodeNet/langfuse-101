export const MARKDOWN_DOC_SOURCES = {
    lesson: {
        title: "Lesson README",
        sourcePath: "16-user-feedback-loop/README.md",
    },
    root: {
        title: "Course README",
        sourcePath: "README.md",
    },
};

export const REPO_FILE_BASE_URL = "https://github.com/IcodeNet/langfuse-101/blob/main";

export function resolveMarkdownLink(currentDocKey, href) {
    if (!href || href.startsWith("http://") || href.startsWith("https://") || href.startsWith("mailto:")) {
        return null;
    }

    const [pathPart, hashPart] = href.split("#");
    const hash = hashPart ? `#${hashPart}` : "";
    const currentDoc = MARKDOWN_DOC_SOURCES[currentDocKey] || MARKDOWN_DOC_SOURCES.lesson;

    if (!pathPart) {
        return { docKey: currentDocKey, hash };
    }

    const basePath = currentDoc.sourcePath.includes("/")
        ? currentDoc.sourcePath.slice(0, currentDoc.sourcePath.lastIndexOf("/"))
        : "";
    const normalized = new URL(pathPart, `https://local/${basePath ? `${basePath}/` : ""}`).pathname.slice(1);

    if (normalized === "16-user-feedback-loop/README.md") {
        return { docKey: "lesson", hash };
    }
    if (normalized === "README.md") {
        return { docKey: "root", hash };
    }

    const targetPath = normalized.endsWith("/") ? `${normalized}README.md` : normalized;
    return { url: `${REPO_FILE_BASE_URL}/${targetPath}${hash}` };
}