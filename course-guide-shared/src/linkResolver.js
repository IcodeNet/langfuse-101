export const REPO_FILE_BASE_URL = "https://github.com/IcodeNet/langfuse-101/blob/main";
export const REPO_RAW_BASE_URL = "https://raw.githubusercontent.com/IcodeNet/langfuse-101/main";

const EXTERNAL_LINK_PATTERN = /^(https?:|mailto:|tel:)/;

export function getLessonDocPath(lesson) {
  return lesson.path.endsWith(".md") ? lesson.path : `${lesson.path}/README.md`;
}

export function getLessonDocUrl(lesson) {
  return `${REPO_FILE_BASE_URL}/${getLessonDocPath(lesson)}`;
}

export function resolveRepoMarkdownLink(currentDocPath, linkHref) {
  if (!linkHref) return linkHref;
  if (EXTERNAL_LINK_PATTERN.test(linkHref) || linkHref.startsWith("#")) return linkHref;

  const [pathPart, hashPart] = linkHref.split("#");
  const hash = hashPart ? `#${hashPart}` : "";
  const currentDir = currentDocPath.includes("/")
    ? currentDocPath.slice(0, currentDocPath.lastIndexOf("/") + 1)
    : "";
  const normalizedPath = new URL(pathPart || "", `https://repo.local/${currentDir}`).pathname.slice(1);
  const targetPath = normalizedPath.endsWith("/") ? `${normalizedPath}README.md` : normalizedPath;

  return `${REPO_FILE_BASE_URL}/${targetPath}${hash}`;
}

export function resolveRepoAssetLink(currentDocPath, assetHref) {
  if (!assetHref) return assetHref;
  if (EXTERNAL_LINK_PATTERN.test(assetHref) || assetHref.startsWith("#")) return assetHref;

  const currentDir = currentDocPath.includes("/")
    ? currentDocPath.slice(0, currentDocPath.lastIndexOf("/") + 1)
    : "";
  const normalizedPath = new URL(assetHref, `https://repo.local/${currentDir}`).pathname.slice(1);

  return `${REPO_RAW_BASE_URL}/${normalizedPath}`;
}