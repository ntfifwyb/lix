#!/usr/bin/env bash
# Builds the progress page (scripts/progress_page.py) from main as merged and publishes it
# to GitHub Pages: the gh-pages branch holds the page alone, one commit replaced on every
# publish. Run it from the updated main after each merge.
# Usage: scripts/publish-progress.sh
set -euo pipefail
cd "$(dirname "$0")/.."
git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] ||
	{ echo "publish from main as merged (HEAD is not origin/main)" >&2; exit 1; }
site=$(mktemp -d)
trap 'rm -rf "$site"' EXIT
python3 -I scripts/progress_page.py "$site" >/dev/null
touch "$site/.nojekyll"
remote=$(git remote get-url origin)
source=$(git rev-parse --short HEAD)
(
	cd "$site"
	git init -q -b gh-pages
	git add -A
	git commit -q -m "The progress page, built from main at $source"
	git push -q -f "$remote" gh-pages
)
echo "published: https://ntfifwyb.github.io/lix/ (built from $source)"
