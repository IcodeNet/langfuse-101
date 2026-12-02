"""Create reusable Langfuse dashboard widgets for the course.

The widgets are designed for traces and scores produced by Lessons 15-18. The
script uses only the Python standard library so it can run from the repo without
adding another package manager path.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from copy import deepcopy
from pathlib import Path
from typing import Any

from dashboard_widget_definitions import LANGFUSE_DASHBOARD_WIDGETS, WidgetDefinition


def load_dotenv(path: Path) -> None:
    if not path.exists():
        return

    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def basic_auth(public_key: str, secret_key: str) -> str:
    token = base64.b64encode(f"{public_key}:{secret_key}".encode("utf-8")).decode("ascii")
    return f"Basic {token}"


def environment_filter(environment: str) -> dict[str, Any]:
    return {"column": "environment", "operator": "=", "type": "string", "value": environment}


def with_environment_filter(widget: WidgetDefinition, environment: str | None) -> WidgetDefinition:
    if not environment or environment == "all":
        return deepcopy(widget)

    scoped = deepcopy(widget)
    scoped["name"] = f"{scoped['name']} [{environment}]"
    scoped["filters"] = [*scoped.get("filters", []), environment_filter(environment)]
    return scoped


def split_only_names(raw_value: str | None) -> list[str] | None:
    if not raw_value:
        return None
    names = [name.strip() for name in raw_value.split("|")]
    return [name for name in names if name]


def selected_widgets(only_names: list[str] | None) -> list[WidgetDefinition]:
    if not only_names:
        return list(LANGFUSE_DASHBOARD_WIDGETS)

    widgets = [widget for widget in LANGFUSE_DASHBOARD_WIDGETS if widget["name"] in only_names]
    found = {widget["name"] for widget in widgets}
    missing = [name for name in only_names if name not in found]
    if missing:
        raise ValueError(f"Unknown widget name(s): {', '.join(missing)}")
    return widgets


def post_widget(base_url: str, auth_header: str, widget: WidgetDefinition) -> tuple[bool, str]:
    url = f"{base_url.rstrip('/')}/api/public/unstable/dashboard-widgets"
    body = json.dumps(widget).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Authorization": auth_header, "Content-Type": "application/json"},
    )

    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            response_body = response.read().decode("utf-8")
            payload = json.loads(response_body) if response_body else {}
            return True, str(payload.get("id", "created"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:500]
        return False, f"{exc.code} {exc.reason}: {detail}"
    except urllib.error.URLError as exc:
        return False, str(exc.reason)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create Langfuse dashboard widgets for the course.")
    parser.add_argument("--dry-run", action="store_true", help="Print widgets without calling Langfuse.")
    parser.add_argument("--list", action="store_true", help="List available widget names and exit.")
    parser.add_argument("--only", help="Pipe-separated widget names to create, e.g. 'A|B'.")
    parser.add_argument(
        "--environment",
        default=os.getenv("LANGFUSE_TRACING_ENVIRONMENT"),
        help="Append an environment filter. Use 'all' to skip filtering.",
    )
    parser.add_argument(
        "--base-url",
        default=os.getenv("LANGFUSE_BASEURL") or os.getenv("LANGFUSE_HOST") or "http://localhost:3000",
        help="Langfuse base URL. Defaults to LANGFUSE_BASEURL, LANGFUSE_HOST, or local Langfuse.",
    )
    return parser.parse_args()


def main() -> int:
    repo_root = Path(__file__).resolve().parents[2]
    load_dotenv(repo_root / ".env")
    load_dotenv(Path.cwd() / ".env")

    args = parse_args()
    only_names = split_only_names(args.only)
    widgets = selected_widgets(only_names)

    if args.list:
        for widget in widgets:
            print(widget["name"])
        return 0

    environment = None if args.environment == "all" else args.environment
    widgets = [with_environment_filter(widget, environment) for widget in widgets]

    print(f"Target: {args.base_url}{' (dry run)' if args.dry_run else ''}")
    print(f"Data environment filter: {environment or 'none'}")
    print("This Langfuse API creates reusable widgets only. Place them on a dashboard in the UI.")

    if args.dry_run:
        for widget in widgets:
            print(f"  would create {widget['name']}")
        return 0

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    if not public_key or not secret_key:
        print("LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY are required unless --dry-run is used.", file=sys.stderr)
        return 2

    auth_header = basic_auth(public_key, secret_key)
    failures = 0

    for widget in widgets:
        ok, message = post_widget(args.base_url, auth_header, widget)
        if ok:
            print(f"created {widget['name']}: {message}")
        else:
            failures += 1
            print(f"failed  {widget['name']}: {message}")

    print(f"Created {len(widgets) - failures}/{len(widgets)} widget(s).")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())