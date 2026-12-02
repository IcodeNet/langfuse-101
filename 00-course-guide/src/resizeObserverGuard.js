const ignoredResizeObserverMessages = [
    "ResizeObserver loop completed with undelivered notifications.",
    "ResizeObserver loop limit exceeded",
];

function isResizeObserverNoise(message) {
    return ignoredResizeObserverMessages.some((ignoredMessage) => message.includes(ignoredMessage));
}

window.addEventListener("error", (event) => {
    if (isResizeObserverNoise(event.message)) {
        event.stopImmediatePropagation();
    }
});

window.addEventListener("unhandledrejection", (event) => {
    const reason = event.reason;
    const message = reason instanceof Error ? reason.message : String(reason);

    if (isResizeObserverNoise(message)) {
        event.stopImmediatePropagation();
    }
});
