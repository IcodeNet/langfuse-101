# Lesson 06: Sessions, Users, Tags

**Concept:** Track context — which session, user, and tags — across traces.

## Key Concepts

1. **Sessions** — Group related traces (e.g., one chat conversation)
2. **Users** — Attribute traces to a person or ID
3. **Tags** — Label traces for filtering (e.g., "premium", "free")
4. **Propagate Context** — Tags propagate to all child spans automatically

Docs:
- Sessions: https://langfuse.com/docs/observability/features/sessions
- Users: https://langfuse.com/docs/observability/features/users
- Tags: https://langfuse.com/docs/observability/features/tags

## Running

```bash
cp ../01-single-ticket/.env .env && uv sync && uv run python main.py
```
