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


def note(item, key="note"):
    return f'<p class="note">{text(item[key])}</p>' if key in item else ""


def links_of(item, doc_label="details"):
    out = [link(x) for x in item.get("links", [])]
    if "doc" in item:
        out.append(f'<a href="{REPO}/blob/main/{html.escape(item["doc"])}">{doc_label}</a>')
    if "pr" in item:
        out.append(f'<a href="{REPO}/pull/{item["pr"]}">#{item["pr"]}</a>')
    return f'<p class="links">{" · ".join(out)}</p>' if out else ""


def row(kind, state, title, *rest):
    return (f'<li>{mark(kind, state)}<div><b>{title}</b><span class="state">{state}</span>'
            f'{"".join(rest)}</div></li>')


SECTIONS = ["Goals", "Parts", "Stack", "Findings", "Tests", "Merged"]


def page(data, prs, built):
    goals, parts, tests = data["goal"], data["part"], data["test"]
    results = [t["result"] for t in tests]
    tiles = [
        (sum(g["state"] == "met" for g in goals), f"of {len(goals)} goals met"),
        (sum(p["state"] == "works" for p in parts), f"of {len(parts)} parts working"),
        (len(tests), f"tests: {results.count('pass')} passed, {results.count('fail')} failed"),
        (len(prs), "PRs merged"),
    ]
    nav = "".join(f'<a href="#{s.lower()}">{s}</a>' for s in SECTIONS)
    out = [HEAD, f'<nav class="bar"><b>lix</b>{nav}<span>built {built}</span></nav>',
           '<div class="wrap"><header><p>Linux on the owner\'s iPhone X (A11, D22), so the phone '
           'becomes a pocket terminal for their devbox. From <a href="', REPO,
           '/blob/main/docs/progress.toml">docs/progress.toml</a> and the merged PRs of <a href="',
           REPO, '">the repository</a>.</p><div class="tiles">']
    out += [f'<div class="tile"><b>{n}</b><span>{html.escape(label)}</span></div>' for n, label in tiles]
    out.append('</div></header><div class="grid">')

    out.append('<div class="col"><section id="goals"><h2>Goals</h2><ul class="rows">')
    out += [row("goal", g["state"], text(g["what"]), note(g)) for g in goals]
    out.append('</ul></section><section id="stack"><h2>Stack</h2><ul class="rows stack">')
    out += [f'<li><span class="layer">{text(s["layer"])}</span><div><b>{text(s["what"])}</b>'
            f'{note(s)}</div></li>' for s in data["stack"]]
    out.append('</ul></section></div><div class="col"><section id="parts"><h2>Parts</h2><ul class="rows">')
    out += [row("part", p["state"], text(p["name"]), note(p)) for p in parts]
    out.append('</ul></section><section id="findings"><h2>Findings</h2><ul class="rows fold">')
    out += [f'<li><details><summary><b>{text(f["title"])}</b></summary>'
            f'{note(f, "body")}{links_of(f)}</details></li>' for f in data["finding"]]
    out.append('</ul></section></div></div>')

    counts = {r: results.count(r) for r in STATES["test"]}
    names = {"pass": "passed", "partial": "partly", "fail": "failed"}
    chips = [f'<button class="on" data-f="all">all {len(tests)}</button>']
    chips += [f'<button data-f="{r}">{STATES["test"][r] if len(STATES["test"][r]) == 1 else "◐"} '
              f'{names[r]} {n}</button>' for r, n in counts.items() if n]
    areas = sorted({t["area"] for t in tests})
    chips.append('<select aria-label="area"><option value="">every part</option>' +
                 "".join(f'<option>{html.escape(a)}</option>' for a in areas) + '</select>')
    chips.append('<button data-open>expand all</button>')
    out.append(f'<section id="tests"><h2>Tests</h2><div class="chips">{"".join(chips)}</div>'
               '<ul class="rows fold tests">')
    for t in reversed(tests):
        out.append(f'<li data-r="{t["result"]}" data-a="{html.escape(t["area"])}"><details><summary>'
                   f'{mark("test", t["result"])}<span><b>{text(t["what"])}</b>'
                   f'<span class="state">{html.escape(t["area"])} · {t["date"]}</span></span></summary>'
                   f'{note(t)}{links_of(t)}</details></li>')
    out.append('</ul></section><section id="merged"><h2>Merged</h2><ol class="prs">')
    out += [f'<li><span>{d}</span><a href="{REPO}/pull/{n}">#{n}</a> {html.escape(t)}</li>'
            for d, n, t in prs]
    out.append("</ol></section></div>" + SCRIPT + "\n</html>\n")
    return "".join(out)


SCRIPT = """<script>
const list = document.querySelector('.tests'), sel = document.querySelector('.chips select');
let r = 'all';
function show() {
  for (const li of list.children)
    li.hidden = (r !== 'all' && li.dataset.r !== r) || (sel.value && li.dataset.a !== sel.value);
}
document.querySelectorAll('.chips [data-f]').forEach(b => b.onclick = () => {
  r = b.dataset.f; document.querySelectorAll('.chips [data-f]').forEach(x => x.classList.toggle('on', x === b)); show();
});
sel.onchange = show;
const all = document.querySelector('[data-open]');
all.onclick = () => {
  const open = all.textContent === 'expand all';
  list.querySelectorAll('details').forEach(d => d.open = open);
  all.textContent = open ? 'collapse all' : 'expand all';
};
</script>"""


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
html { scroll-padding-top: 52px; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 14px/1.45 var(--body); }
.bar { position: sticky; top: 0; z-index: 1; display: flex; gap: 16px; align-items: baseline;
  padding: 10px max(16px, env(safe-area-inset-left)); background: rgba(0,0,0,.9);
  backdrop-filter: blur(6px); border-bottom: 1px solid var(--rule); overflow-x: auto;
  white-space: nowrap; font-size: 13px; }
.bar b { font: 700 16px var(--mono); margin-right: 4px; }
.bar a { color: var(--muted); text-decoration: none; }
.bar a:hover { color: var(--fg); }
.bar span { margin-left: auto; font: 12px var(--mono); color: var(--muted); }
.wrap { max-width: 1240px; margin: 0 auto; padding: 18px max(16px, env(safe-area-inset-left)) 48px;
  display: grid; gap: 28px; }
.grid, .col { display: grid; gap: 28px; align-content: start; }
@media (min-width: 900px) { .grid { grid-template-columns: 1fr 1fr; align-items: start; } }
h2 { margin: 0; font-size: 18px; }
p { margin: 0; }
a { color: var(--fg); text-underline-offset: 2px; }
code { font: 12px var(--mono); }
.muted, .state, .note { color: var(--muted); }
header, section { display: grid; gap: 10px; }
header > p { color: var(--muted); max-width: 70ch; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 1px;
  background: var(--rule); border: 1px solid var(--rule); }
.tile { background: var(--panel); padding: 8px 12px; display: flex; gap: 8px; align-items: baseline; }
.tile b { font-size: 22px; font-variant-numeric: tabular-nums; }
.tile span { font-size: 12px; color: var(--muted); }
.rows { list-style: none; margin: 0; padding: 0; display: grid; gap: 1px; background: var(--rule);
  border: 1px solid var(--rule); }
.rows li { background: var(--panel); padding: 6px 10px; display: grid; grid-template-columns: 20px 1fr; gap: 6px; }
.rows li[hidden] { display: none; }
.rows b { font-weight: 600; }
.rows .state { font: 11px var(--mono); margin-left: 8px; }
.note { font-size: 13px; }
.links { font-size: 12px; margin-top: 2px; }
.stack li { grid-template-columns: 84px 1fr; }
.layer { font: 11px/1.9 var(--mono); color: var(--muted); }
.fold li { grid-template-columns: 1fr; padding: 0; }
.fold summary { padding: 6px 10px; cursor: pointer; list-style: none; display: grid;
  grid-template-columns: 20px 1fr; gap: 6px; }
.fold summary::-webkit-details-marker { display: none; }
#findings summary { grid-template-columns: 1fr; }
#findings summary b::before { content: "▸ "; color: var(--muted); }
#findings details[open] summary b::before { content: "▾ "; }
.fold details > :not(summary) { padding: 0 10px 8px 36px; }
#findings details > :not(summary) { padding-left: 22px; }
.fold summary:hover { background: #151515; }
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chips button, .chips select { font: 12px var(--mono); color: var(--muted); background: var(--panel);
  border: 1px solid var(--rule); padding: 3px 9px; border-radius: 999px; cursor: pointer; }
.chips .on { color: var(--fg); border-color: var(--muted); }
.mark { font-size: 15px; line-height: 1.3; text-align: center; }
.mark i { display: inline-block; width: 11px; height: 11px; border-radius: 50%;
  border: 1.5px solid var(--fg); box-sizing: border-box; vertical-align: -1px; }
.mark .full { background: var(--fg); }
.mark .half { background: linear-gradient(90deg, var(--fg) 50%, transparent 50%); }
.mark .dot { width: 5px; height: 5px; border: 0; background: var(--muted); vertical-align: 2px; }
.prs { margin: 0; padding: 0; list-style: none; display: grid; gap: 2px;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); }
.prs span { font: 12px var(--mono); color: var(--muted); margin-right: 8px; }
</style>
"""


def main():
    data = tomllib.loads(DATA.read_text())
    errors = problems(data)
    if errors:
        sys.exit("docs/progress.toml:\n  " + "\n  ".join(errors))
    if sys.argv[1:] == ["--check"]:
        return
    # An option such as --help is not a folder: one made a tracked --help/index.html.
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    built = datetime.date.today().isoformat()
    (out / "index.html").write_text(page(data, merged(), built))
    print(out / "index.html")


if __name__ == "__main__":
    main()
