# 00 · Course Guide

Start here if you are new to the repo. This is a static React app that shows the course ladder, the current lesson task, and an always-visible concept map.

It does not require Langfuse keys, Docker, Python, or Azure OpenAI. It only needs Node.js 20 or newer.

Before setup, open the **Course Story** lesson in the guide. It explains Flo, Northwind, Langfuse, review queues, datasets such as `user-approved-responses`, experiments, CI gates, and what comes next after each step in simple English.

## Run

```bash
cd 00-course-guide
npm install
npm run dev
```

Open the local Vite URL printed in the terminal.

## What to look for

- The left rail shows the recommended learning order.
- The Course Story lesson explains the actors, roles, and named objects before the technical setup starts.
- The persona selector defaults to **PM / Service Line** and tailors the lesson path.
- Focus mode can show only persona-core lessons.
- The center panel explains what to do in the selected lesson.
- The center panel includes a persona reading pack with direct links to key docs.
- The right panel shows how concepts connect.
- On the capstone bridge and Lesson 16, the right panel also offers a `Mini app` tab for the feedback-loop demo when the lesson 16 frontend is running locally.
- The final red node previews the concept that carries into the next lesson.

For OS, Python, Docker, Node, and VS Code setup, use [`../00a-platform-setup`](../00a-platform-setup/).
