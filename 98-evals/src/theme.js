import { useEffect, useState } from "react";

export const THEME_STORAGE_KEY = "lf101-theme";
export const THEME_CHOICES = ["dark", "light", "system"];
export const DEFAULT_THEME_CHOICE = "dark";

export function readThemeChoice() {
    try {
        const saved = window.localStorage.getItem(THEME_STORAGE_KEY);
        if (THEME_CHOICES.includes(saved)) return saved;
    } catch {
        // Storage can be unavailable (private mode, blocked cookies): use the default.
    }
    return DEFAULT_THEME_CHOICE;
}

export function resolveTheme(choice) {
    if (choice !== "system") return choice;
    try {
        return window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
    } catch {
        return "dark";
    }
}

export function applyThemeChoice(choice) {
    const root = document.documentElement;
    root.setAttribute("data-theme", resolveTheme(choice));
    root.setAttribute("data-theme-choice", choice);
}

export function saveThemeChoice(choice) {
    try {
        window.localStorage.setItem(THEME_STORAGE_KEY, choice);
    } catch {
        // Ignore: the choice still applies for this visit.
    }
}

// Re-renders when the resolved theme changes (for example the diagram theme).
export function useResolvedTheme() {
    const read = () => document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
    const [theme, setTheme] = useState(read);
    useEffect(() => {
        const observer = new MutationObserver(() => setTheme(read()));
        observer.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
        return () => observer.disconnect();
    }, []);
    return theme;
}
