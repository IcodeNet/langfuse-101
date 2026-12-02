"""Small shared helpers."""

from typing import Any, Callable, Optional

from config import client, model_name


def usage_dict(response: Any) -> dict[str, int]:
    """Extract token usage as the plain dict Langfuse expects."""
    if response.usage is None:
        return {}
    return response.usage.model_dump(
        include={"prompt_tokens", "completion_tokens", "total_tokens"}
    )


def stream_completion(
    messages: list,
    *,
    echo: bool = True,
    on_token: Optional[Callable[[str], None]] = None,
) -> tuple[str, dict[str, int]]:
    """Stream a chat completion, returning the full text and token usage.

    Tokens are printed live when ``echo`` is True (this is the visible
    "streaming" effect). ``stream_options={"include_usage": True}`` asks the
    API to send a final usage chunk so Langfuse can still record token counts.
    """
    stream = client.chat.completions.create(
        model=model_name,
        messages=messages,
        stream=True,
        stream_options={"include_usage": True},
    )

    parts: list[str] = []
    usage: dict[str, int] = {}
    for chunk in stream:
        if chunk.usage is not None:
            usage = chunk.usage.model_dump(
                include={"prompt_tokens", "completion_tokens", "total_tokens"}
            )
        if not chunk.choices:
            continue
        token = chunk.choices[0].delta.content
        if token:
            parts.append(token)
            if echo:
                print(token, end="", flush=True)
            if on_token is not None:
                on_token(token)

    if echo:
        print()
    return "".join(parts), usage
