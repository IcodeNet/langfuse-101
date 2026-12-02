export function getSelectedPersona(personaProfiles, selectedPersonaId) {
    return personaProfiles[selectedPersonaId] || personaProfiles.pm_sl;
}

export function getVisibleLessons(lessons, selectedPersona, focusMode) {
    if (!focusMode) return lessons;
    const allowed = new Set(selectedPersona.lessonIds);
    return lessons.filter((lesson) => allowed.has(lesson.id));
}

export function getSelectedLesson(visibleLessons, selectedId, allLessons) {
    return visibleLessons.find((lesson) => lesson.id === selectedId) || visibleLessons[0] || allLessons[0];
}
