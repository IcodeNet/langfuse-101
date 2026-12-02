import assert from "node:assert/strict";
import { existsSync } from "node:fs";
import { resolve } from "node:path";
import test from "node:test";
import { lessons, personaProfiles, scenarioIndex } from "../../course-guide-shared/src/courseData.js";
import {
    getSelectedLesson,
    getSelectedPersona,
    getVisibleLessons,
} from "../../course-guide-shared/src/courseGuideUtils.js";

test("getSelectedPersona falls back to PM/SL", () => {
    assert.equal(getSelectedPersona(personaProfiles, "pm_sl").id, "pm_sl");
    assert.equal(getSelectedPersona(personaProfiles, "missing").id, "pm_sl");
});

test("getVisibleLessons filters by persona core path when focus mode is enabled", () => {
    const persona = getSelectedPersona(personaProfiles, "pm_sl");
    const visible = getVisibleLessons(lessons, persona, true);

    assert.deepEqual(visible.map((lesson) => lesson.id), persona.lessonIds);
});

test("getVisibleLessons returns the full ladder when focus mode is disabled", () => {
    const persona = getSelectedPersona(personaProfiles, "pm_sl");
    const visible = getVisibleLessons(lessons, persona, false);

    assert.equal(visible.length, lessons.length);
    assert.equal(visible[0].id, lessons[0].id);
});

test("scenario index points only to real lessons", () => {
    const lessonIds = new Set(lessons.map((lesson) => lesson.id));
    const indexedLessonIds = scenarioIndex.flatMap((group) => group.items.map((item) => item.lessonId));

    assert.ok(indexedLessonIds.length > 0);
    assert.deepEqual(indexedLessonIds.filter((lessonId) => !lessonIds.has(lessonId)), []);
});

test("getSelectedLesson prefers the requested visible lesson and otherwise falls back safely", () => {
    const persona = getSelectedPersona(personaProfiles, "pm_sl");
    const visible = getVisibleLessons(lessons, persona, true);

    assert.equal(getSelectedLesson(visible, "16", lessons).id, "16");
    assert.equal(getSelectedLesson(visible, "01", lessons).id, visible[0].id);
});

test("persona reading pack docs point to files in the repo", () => {
    const repoRoot = resolve(import.meta.dirname, "../..");
    const docPaths = Object.values(personaProfiles).flatMap((profile) => profile.docs.map((doc) => doc.path));

    assert.ok(docPaths.length > 0);
    assert.deepEqual(
        docPaths.filter((docPath) => !existsSync(resolve(repoRoot, docPath))),
        [],
    );
});
