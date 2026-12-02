export const MARKDOWN_DOC_SOURCES = {
    lesson: {
        title: "Feedback Loop Guide",
        sourcePath: "98-evals/content/lesson.md",
    },
    root: {
        title: "Evals Overview",
        sourcePath: "98-evals/content/course.md",
    },
};

const ROOT_README_PATHS = new Set([
    "README.md",
    "98-evals/README.md",
    "98-evals/content/course.md",
]);

const GUIDE_README_PATHS = new Set([
    "98-evals/content/lesson.md",
    "98-evals/README.md",
]);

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
    const normalized = new URL(pathPart, `https://local/${basePath ? `${basePath}/` : ""}`).pathname
        .slice(1)
        .replace("98-evals/content/98-evals/content/", "98-evals/content/");

    if (ROOT_README_PATHS.has(normalized)) {
        return { docKey: "root", hash };
    }
    if (GUIDE_README_PATHS.has(normalized)) {
        return { docKey: "lesson", hash };
    }

    return null;
}