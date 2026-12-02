import { useEffect, useState } from "react";
import { applyThemeChoice, readThemeChoice, saveThemeChoice } from "../theme";

export default function ThemeSwitch() {
    const [choice, setChoice] = useState(readThemeChoice);

    useEffect(() => {
        applyThemeChoice(choice);
        if (choice !== "system") return undefined;
        let query;
        try {
            query = window.matchMedia("(prefers-color-scheme: light)");
        } catch {
            return undefined;
        }
        const onChange = () => applyThemeChoice("system");
        query.addEventListener("change", onChange);
        return () => query.removeEventListener("change", onChange);
    }, [choice]);

    return (
        <div className="theme-switch">
            <label className="theme-switch__label" htmlFor="theme-select">Theme</label>
            <select
                id="theme-select"
                className="theme-switch__select"
                value={choice}
                onChange={(event) => {
                    saveThemeChoice(event.target.value);
                    setChoice(event.target.value);
                }}
            >
                <option value="dark">Dark</option>
                <option value="light">Light</option>
                <option value="system">Match system</option>
            </select>
        </div>
    );
}
