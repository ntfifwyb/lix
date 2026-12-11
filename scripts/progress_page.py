"""Builds the progress page from docs/progress.toml (goals, parts, stack, findings, tests)
and main's
merged PRs, as one self-contained index.html.

    python3 scripts/progress_page.py OUT_DIR   writes OUT_DIR/index.html
    python3 scripts/progress_page.py --check   checks docs/progress.toml only

scripts/publish-progress.sh builds it from main and publishes it to GitHub Pages.
Standard library only: .local-ci runs the check.
"""
import datetime
import html
import pathlib
import re
import subprocess
import sys
import tomllib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "docs/progress.toml"
REPO = "https://github.com/ntfifwyb/lix"
# Each state's mark: a CSS circle (full, half, empty, dot) or a check glyph.
STATES = {
    "goal": {"met": "full", "in progress": "half", "not tested": "empty"},
    "part": {"works": "full", "partly": "half", "untested": "empty", "not started": "dot"},
    "test": {"pass": "✓", "partial": "half", "fail": "✗"},
}
FIELDS = {
    "goal": ({"what", "state"}, {"note"}),
    "part": ({"name", "state"}, {"note"}),
    "test": ({"date", "area", "what", "result"}, {"note", "pr", "doc"}),
}
# Kinds without a state: required and optional fields.
PLAIN = {
    "stack": ({"layer", "what"}, {"note"}),
    "finding": ({"title", "body"}, {"links", "pr"}),
}


def slug(heading):
    """GitHub's anchor for a Markdown heading."""
    return re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")


def anchors(doc):
    return {slug(line.lstrip("#")) for line in (ROOT / doc).read_text().splitlines()
            if line.startswith("#")}


def link_problem(link):
    """Why a repo path (path#anchor) or URL can't be linked, or None."""
    if link.startswith("https://"):
        return None
    path, _, anchor = link.partition("#")
    if not (ROOT / path).is_file():
        return f"{path} doesn't exist"
    if anchor and anchor not in anchors(path):
        return f"{path} has no heading #{anchor}"
    return None


def problems(data):
    """Everything wrong with progress.toml, as messages; empty when it is right."""
    out = []
    for kind, (required, optional) in PLAIN.items():
        items = data.get(kind, [])
        if not items:
            out.append(f"no [[{kind}]] entries")
        for n, item in enumerate(items, 1):
            missing, unknown = required - item.keys(), item.keys() - required - optional
            if missing:
                out.append(f"{kind} {n}: missing {', '.join(sorted(missing))}")
            if unknown:
                out.append(f"{kind} {n}: unknown {', '.join(sorted(unknown))}")
            for link in item.get("links", []):
                if (why := link_problem(link)):
                    out.append(f"{kind} {n}: link {why}")
            if "pr" in item and not (isinstance(item["pr"], int) and item["pr"] > 0):
                out.append(f"{kind} {n}: pr must be a PR number")
    for kind, (required, optional) in FIELDS.items():
        items = data.get(kind, [])
        if not items:
            out.append(f"no [[{kind}]] entries")
        for n, item in enumerate(items, 1):
            where = f"{kind} {n}"
            missing, unknown = required - item.keys(), item.keys() - required - optional
            if missing:
                out.append(f"{where}: missing {', '.join(sorted(missing))}")
            if unknown:
                out.append(f"{where}: unknown {', '.join(sorted(unknown))}")
            state = item.get("result" if kind == "test" else "state")
            if state not in STATES[kind]:
                out.append(f"{where}: state {state!r} is not one of {', '.join(STATES[kind])}")
    parts = {p.get("name") for p in data.get("part", [])}
    last = ""
    for n, test in enumerate(data.get("test", []), 1):
        where = f"test {n}"
        try:
            date = str(datetime.date.fromisoformat(str(test.get("date"))))
        except ValueError:
            out.append(f"{where}: date {test.get('date')!r} is not YYYY-MM-DD")
            continue
        if date < last:
            out.append(f"{where}: dated {date}, before the test above it (keep them oldest first)")
        last = date
        if test.get("area") not in parts:
            out.append(f"{where}: area {test.get('area')!r} is not a [[part]] name")
        if "pr" in test and not (isinstance(test["pr"], int) and test["pr"] > 0):
            out.append(f"{where}: pr must be a PR number")
        if "doc" in test and (why := link_problem(test["doc"])):
            out.append(f"{where}: {why}" if "heading" in why else f"{where}: doc {why}")
    return out


def merged():
    """Main's merged PRs, newest first: (date, number, title)."""
    log = subprocess.run(["git", "-C", str(ROOT), "log", "--first-parent", "--date=short",
                          "--format=%ad%x09%s", "origin/main"],
                         capture_output=True, text=True, check=True).stdout
    out = []
    for line in log.splitlines():
        date, subject = line.split("\t", 1)
        m = re.fullmatch(r"(.*) \(#(\d+)\)", subject)
        if m:
            out.append((date, int(m[2]), m[1]))
    return out


def text(s):
    """Escaped text, with `code` spans."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(s))


def link(target):
    """An <a> for a repo path (path#anchor) or a URL; GitHub issues read as repo#n."""
    m = re.fullmatch(r"https://github\.com/[^/]+/([^/]+)/(?:issues|pull)/(\d+)", target)
    if target.startswith("https://"):
        label, url = (f"{m[1]}#{m[2]}" if m else target), target
    else:
        path, _, anchor = target.partition("#")
        label, url = path.rsplit("/", 1)[-1], f"{REPO}/blob/main/{target}"
    return f'<a href="{html.escape(url)}">{html.escape(label)}</a>'


def mark(kind, state):
    look = STATES[kind][state]
    if len(look) == 1:
        return f'<span class="mark" title="{state}">{look}</span>'
    return f'<span class="mark" title="{state}"><i class="{look}"></i></span>'


def page(data, prs, built):
    goals, parts, tests = data["goal"], data["part"], data["test"]
    results = [t["result"] for t in tests]
    tiles = [
        (sum(g["state"] == "met" for g in goals), f"of {len(goals)} goals met"),
        (sum(p["state"] == "works" for p in parts), f"of {len(parts)} parts working"),
        (len(tests), f"tests run: {results.count('pass')} passed, {results.count('fail')} failed"),
        (len(prs), "PRs merged"),
    ]
    out = [HEAD, '<div class="wrap"><header><p class="eyebrow">Progress · built ',
           built, '</p><h1>lix</h1><p>Linux on the owner\'s iPhone X, so the phone becomes a '
           'pocket terminal for their devbox. Everything below comes from <a href="', REPO,
           '/blob/main/docs/progress.toml">docs/progress.toml</a> and the merged PRs of <a href="',
           REPO, '">the repository</a>.</p><div class="tiles">']
    out += [f'<div class="tile"><b>{n}</b><span>{html.escape(label)}</span></div>' for n, label in tiles]
    out.append('</div></header><section><h2>Goals</h2><p class="muted">The MVP\'s success '
               'criteria, from the brief.</p><ul class="rows">')
    for g in goals:
        out.append(f'<li>{mark("goal", g["state"])}<div><b>{text(g["what"])}</b>'
                   f'<span class="state">{g["state"]}</span>'
                   f'{"<p>" + text(g["note"]) + "</p>" if "note" in g else ""}</div></li>')
    out.append('</ul></section><section><h2>Parts</h2><ul class="rows">')
    for p in parts:
        out.append(f'<li>{mark("part", p["state"])}<div><b>{text(p["name"])}</b>'
                   f'<span class="state">{p["state"]}</span>'
                   f'{"<p>" + text(p["note"]) + "</p>" if "note" in p else ""}</div></li>')
    out.append('</ul></section><section><h2>Stack</h2><p class="muted">What runs on the phone, '
               'from the boot exploit up.</p><ul class="rows stack">')
    for s in data["stack"]:
        out.append(f'<li><span class="layer">{text(s["layer"])}</span><div><b>{text(s["what"])}</b>'
                   f'{"<p>" + text(s["note"]) + "</p>" if "note" in s else ""}</div></li>')
    out.append('</ul></section><section><h2>Findings</h2><p class="muted">What was found on '
               'the way, and what was done about it.</p><ul class="rows findings">')
    for f in data["finding"]:
        links = [link(x) for x in f.get("links", [])]
        if "pr" in f:
            links.append(f'<a href="{REPO}/pull/{f["pr"]}">#{f["pr"]}</a>')
        out.append(f'<li><div><b>{text(f["title"])}</b><p>{text(f["body"])}</p>'
                   f'{"<p class=links>" + " · ".join(links) + "</p>" if links else ""}</div></li>')
    out.append('</ul></section><section><h2>Tests</h2><p class="muted">Every test run on the '
               'phone, newest first: ✓ passed, ' + mark("test", "partial") + ' partly, ✗ failed.</p>')
    for date in sorted({t["date"] for t in tests}, reverse=True):
        out.append(f'<h3>{date}</h3><ul class="rows">')
        for t in reversed([t for t in tests if t["date"] == date]):
            links = []
            if "doc" in t:
                links.append(f'<a href="{REPO}/blob/main/{html.escape(t["doc"])}">details</a>')
            if "pr" in t:
                links.append(f'<a href="{REPO}/pull/{t["pr"]}">#{t["pr"]}</a>')
            note = f'<p>{text(t["note"])}</p>' if "note" in t else ""
            out.append(f'<li>{mark("test", t["result"])}<div><b>{text(t["what"])}</b>'
                       f'<span class="state">{html.escape(t["area"])}</span>{note}'
                       f'{"<p class=links>" + " · ".join(links) + "</p>" if links else ""}</div></li>')
        out.append("</ul>")
    out.append('</section><section><h2>Merged</h2><ol class="prs">')
    out += [f'<li><span>{d}</span><a href="{REPO}/pull/{n}">#{n}</a> {html.escape(t)}</li>'
            for d, n, t in prs]
    out.append("</ol></section></div>\n</html>\n")
    return "".join(out)


HEAD = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#000">
<title>lix progress</title>
<style>
/* Black, greys only; states are told apart by their marks and words, not hue. */
:root { --bg: #000; --panel: #0d0d0d; --fg: #ececec; --muted: #9a9a9a; --rule: #262626;
  color-scheme: dark;
  --body: system-ui, -apple-system, "Segoe UI", sans-serif; --mono: ui-monospace, Menlo, Consolas, monospace; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 15px/1.5 var(--body); }
.wrap { max-width: 860px; margin: 0 auto; padding: 28px max(16px, env(safe-area-inset-left)) 64px;
  display: grid; gap: 44px; }
h1, h2, h3 { margin: 0; line-height: 1.1; }
h1 { font-size: clamp(40px, 9vw, 64px); letter-spacing: -0.02em; }
h2 { font-size: 26px; }
h3 { font: 600 13px var(--mono); color: var(--muted); margin-top: 8px; }
p { margin: 0; }
a { color: var(--fg); text-underline-offset: 2px; }
code { font: 13px var(--mono); }
.muted, .state { color: var(--muted); }
.eyebrow { font: 500 12px var(--mono); letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
header, section { display: grid; gap: 14px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 1px;
  background: var(--rule); border: 1px solid var(--rule); }
.tile { background: var(--panel); padding: 12px 14px; display: grid; gap: 2px; }
.tile b { font-size: 30px; font-variant-numeric: tabular-nums; }
.tile span { font-size: 13px; color: var(--muted); }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: 1px; background: var(--rule);
  border: 1px solid var(--rule); }
.rows li { background: var(--panel); padding: 10px 14px; display: grid; grid-template-columns: 26px 1fr; gap: 8px; }
.rows b { font-weight: 600; }
.rows .state { font: 12px var(--mono); margin-left: 8px; white-space: nowrap; }
.rows p { color: var(--muted); font-size: 14px; }
.rows .links { font-size: 13px; }
.mark { font-size: 17px; line-height: 1.3; text-align: center; }
.mark i { display: inline-block; width: 12px; height: 12px; border-radius: 50%;
  border: 1.5px solid var(--fg); box-sizing: border-box; vertical-align: -1px; }
.mark .full { background: var(--fg); }
.mark .half { background: linear-gradient(90deg, var(--fg) 50%, transparent 50%); }
.mark .dot { width: 5px; height: 5px; border: 0; background: var(--muted); vertical-align: 2px; }
.muted .mark { font-size: inherit; }
.stack li { grid-template-columns: 96px 1fr; }
.layer { font: 12px/1.9 var(--mono); color: var(--muted); }
.findings li { grid-template-columns: 1fr; }
.prs { margin: 0; padding: 0; list-style: none; display: grid; gap: 4px; }
.prs span { font: 12px var(--mono); color: var(--muted); margin-right: 10px; }
</style>
"""


def main():
    data = tomllib.loads(DATA.read_text())
    errors = problems(data)
    if errors:
        sys.exit("docs/progress.toml:\n  " + "\n  ".join(errors))
    if sys.argv[1:] == ["--check"]:
        return
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    built = datetime.date.today().isoformat()
    (out / "index.html").write_text(page(data, merged(), built))
    print(out / "index.html")


if __name__ == "__main__":
    main()
