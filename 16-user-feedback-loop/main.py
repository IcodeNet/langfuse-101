"""16-user-feedback-loop — Northwind Outfitters Flo support agent with user feedback.

The lesson implementation lives in the backend/ subdirectory.

Run the backend:
    cd backend && uv run python -m uvicorn main:app --reload --port 8000

Run the frontend (in a separate terminal):
    cd frontend && npm install && npm run dev

Then open http://127.0.0.1:5173/ in your browser.
"""


def main():
    print(
        "Lesson 16 runs as a web app.\n"
        "  Backend:  cd 16-user-feedback-loop/backend && uv run python -m uvicorn main:app --reload --port 8000\n"
        "  Frontend: cd 16-user-feedback-loop/frontend && npm install && npm run dev\n"
        "  Browser:  http://127.0.0.1:5173/"
    )


if __name__ == "__main__":
    main()
