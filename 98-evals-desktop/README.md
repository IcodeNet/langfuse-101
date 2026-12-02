# 98-Evals Desktop

This desktop wrapper packages the isolated 98-Evals feedback-loop learning resource as a standalone Tauri app.

## What it wraps

- Frontend source: `../98-evals`
- Launch mode: focused feedback-loop learning app
- Dedicated desktop dev port: `4273` (avoids clashes with other local guide sessions)

This gives non-engineering reviewers a focused desktop entry point for understanding how traces, scores, review queues, datasets, experiments, and release gates fit together.

## Run

```bash
cd 98-evals-desktop
npm install
npm run dev
```

## Build

```bash
cd 98-evals-desktop
npm run build
```

## Notes

- Requires Rust toolchain (`rustc`, `cargo`).
- This wrapper uses the isolated 98-evals frontend assets and dev server.
