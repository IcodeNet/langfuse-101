export function slugifyHeading(text) {
    return String(text)
        .toLowerCase()
        .trim()
        .replace(/<[^>]+>/g, "")
        .replace(/&[^;]+;/g, "")
        .replace(/[^a-z0-9\s-]/g, "")
        .replace(/\s/g, "-")
        .replace(/^-+|-+$/g, "");
}

export function escapeHtml(text) {
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/\"/g, "&quot;")
        .replace(/'/g, "&#39;");
}
