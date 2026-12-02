#!/usr/bin/env bash
# update-langfuse.sh
# Syncs the vendored Langfuse source in 00b-langfuse-local-setup/ with the
# latest upstream release, while preserving course-specific files.
#
# Usage (from anywhere inside the repo):
#   ./scripts/update-langfuse.sh
#
# Requirements: git, rsync (both available by default on Linux/macOS/WSL2)

set -euo pipefail

REPO_ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
TARGET="$REPO_ROOT/00b-langfuse-local-setup"
TMP_DIR="/tmp/langfuse-latest-$$"   # $$ = PID keeps it unique

echo "==> Cloning latest upstream Langfuse (shallow)..."
git clone --depth 1 https://github.com/langfuse/langfuse.git "$TMP_DIR"

UPSTREAM_VERSION=$(python3 -c "import json; print(json.load(open('$TMP_DIR/package.json'))['version'])" 2>/dev/null \
  || grep -m1 '"version"' "$TMP_DIR/package.json" | sed 's/.*"version": "\(.*\)".*/\1/' \
  || echo "unknown")
echo "    Upstream version: $UPSTREAM_VERSION"

echo "==> Syncing into $TARGET ..."
rsync -a --delete \
  --exclude='.git/' \
  --exclude='README.md' \
  --exclude='README.langfuse-upstream.md' \
  --exclude='images/expected-containers.png' \
  "$TMP_DIR/" "$TARGET/"

echo "==> Refreshing README.langfuse-upstream.md ..."
cp "$TMP_DIR/README.md" "$TARGET/README.langfuse-upstream.md"

echo "==> Cleaning up..."
rm -rf "$TMP_DIR"

echo ""
echo "==> Done. Changes staged for review:"
cd "$REPO_ROOT"
git diff --stat -- 00b-langfuse-local-setup/ || true
echo ""
echo "Next steps:"
echo "  git add 00b-langfuse-local-setup/"
echo "  git commit -m \"chore: update vendored Langfuse to $UPSTREAM_VERSION\""
