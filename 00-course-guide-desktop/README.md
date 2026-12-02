# 00 · Course Guide Desktop Track

This folder is the parallel path for the desktop launcher version of the course guide.

## Why this exists

- `00-course-guide` remains the normal web-first guide path.
- `00-course-guide-desktop` is where desktop launcher work can move quickly without destabilizing the web path.
- `course-guide-shared` holds shared lesson data and helper logic so both tracks can sync intentionally.

## Current state

Tauri runtime is initialized in this folder (`src-tauri`).

The desktop app wraps the existing guide frontend in `../00-course-guide`.

## Sync rules

1. Shared lesson data and helper logic belong in `../course-guide-shared/src`.
2. Web-only behavior stays in `../00-course-guide`.
3. Desktop-only launcher behavior stays in this folder.
4. When shared files change, run the web guide tests and build before merging.

## Run

```bash
cd 00-course-guide-desktop
npm install
npm run dev
```

This will run Tauri and start the web guide dev server via the configured `beforeDevCommand`.

## Build

```bash
cd 00-course-guide-desktop
npm run build
```

## Environment note

Tauri requires a Rust toolchain (`rustc` and `cargo`).

If Rust is missing, install it first, then run `npm run dev` again.
