"""Turn the results of a test run into the public results site.

The site is a folder of static files:

    index.html              the page people land on: latest run, scenarios, past runs
    history.json            one entry per kept run, newest first
    runs/<run id>/<browser>/log.html, report.html, output.xml, videos/, traces/

Each call adds one run to an existing copy of the site, forgets the runs that
are too old, and rewrites ``index.html``. The scenario texts on the page come
from the test results themselves, so the page cannot drift from the tests.

Usage:

    python scripts/build_site.py --results results --site site --run-id 12
"""

from __future__ import annotations

import argparse
import html
import json
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote

from robot.api import ExecutionResult
from robot.running import ResourceFile

ROOT = Path(__file__).resolve().parent.parent
BROWSERS = ("chromium", "firefox", "webkit")
BROWSER_NAMES = {"chromium": "Chromium", "firefox": "Firefox", "webkit": "WebKit"}
# What is published from a browser's results folder. Everything else in there
# is working data of the browser library.
PUBLISHED_FILES = ("log.html", "report.html", "output.xml")
PUBLISHED_FOLDERS = ("videos", "traces", "browser/screenshot")
# Videos and traces are large, so only the latest run keeps them.
HEAVY_FOLDERS = ("videos", "traces")
STEP_WORDS = ("Given", "When", "Then", "And", "But")
TRIGGERS = {
    "schedule": "the weekly schedule",
    "workflow_dispatch": "a manual start",
    "repository_dispatch": "a deploy of chedea.eu",
    "local": "a local run",
}


# ---------- Reading the results ----------


def slug_for(name: str) -> str:
    """Same rule as libraries/Recordings.py: the name videos and traces are saved under."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "unnamed"


def load_facts(resource: Path) -> dict[str, tuple[str, ...]]:
    """Read the variables of a resource file, as ``{'${ROLE}': ('Software QA Manager',)}``."""
    if not resource.exists():
        return {}
    return {variable.name: tuple(variable.value) for variable in ResourceFile.from_file_system(resource).variables}


def resolve(text: str, facts: dict[str, tuple[str, ...]]) -> str:
    """Replace ``${NAME}`` and ``@{NAME}`` in ``text`` with their values, where known."""
    for _ in range(5):  # values may mention other variables
        replaced = re.sub(
            r"[$@]\{[^}]+\}",
            lambda match: ", ".join(facts[match.group(0)]) if match.group(0) in facts else match.group(0),
            text,
        )
        if replaced == text:
            break
        text = replaced
    return text


def step_text(name: str, args: tuple[str, ...], facts: dict[str, tuple[str, ...]]) -> str:
    """One scenario step as a reader should see it, with its values filled in."""
    text = resolve(name, facts)
    if args:
        text += ": " + ", ".join(resolve(arg, facts) for arg in args)
    return text


def read_browser_results(output_xml: Path, facts: dict[str, tuple[str, ...]]) -> dict:
    """Read one browser's ``output.xml`` into plain data."""
    suite = ExecutionResult(output_xml).suite
    features = []
    for feature in suite.suites:
        scenarios = []
        for test in feature.tests:
            scenarios.append(
                {
                    "name": test.name,
                    "id": test.id,
                    "status": test.status,
                    "seconds": round(test.elapsed_time.total_seconds(), 1),
                    "message": test.message,
                    "doc": test.doc,
                    "steps": [
                        step_text(step.name, tuple(step.args), facts)
                        for step in test.body
                        if getattr(step, "type", "") == "KEYWORD"
                    ],
                }
            )
        features.append({"name": feature.name, "doc": feature.doc, "scenarios": scenarios})
    stats = suite.statistics
    started = suite.start_time.astimezone(timezone.utc) if suite.start_time else datetime.now(timezone.utc)
    return {
        "features": features,
        "passed": stats.passed,
        "failed": stats.failed,
        "skipped": stats.skipped,
        "seconds": round(suite.elapsed_time.total_seconds(), 1),
        "started": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def find_results(results: Path) -> dict[str, Path]:
    """Map each browser to its results folder. Folders may be named ``results-<browser>``."""
    found = {}
    for folder in sorted(path for path in results.iterdir() if path.is_dir()):
        browser = folder.name.removeprefix("results-")
        if browser in BROWSERS and (folder / "output.xml").exists():
            found[browser] = folder
    return found


# ---------- Updating the site folder ----------


def publish_run(found: dict[str, Path], run_dir: Path) -> None:
    """Copy the files worth publishing from each browser's results into the site."""
    for browser, folder in found.items():
        target = run_dir / browser
        target.mkdir(parents=True, exist_ok=True)
        for name in PUBLISHED_FILES:
            if (folder / name).exists():
                shutil.copy2(folder / name, target / name)
        for name in PUBLISHED_FOLDERS:
            if (folder / name).is_dir():
                shutil.copytree(folder / name, target / name, dirs_exist_ok=True)


def update_history(site: Path, entry: dict, keep: int) -> list[dict]:
    """Add ``entry`` to ``history.json``, drop runs beyond ``keep`` and slim down older ones."""
    history_file = site / "history.json"
    runs = json.loads(history_file.read_text(encoding="utf-8"))["runs"] if history_file.exists() else []
    runs = [entry] + [run for run in runs if run["id"] != entry["id"]]
    for run in runs[keep:]:
        shutil.rmtree(site / "runs" / run["id"], ignore_errors=True)
    runs = runs[:keep]
    for run in runs[1:]:
        for browser in BROWSERS:
            for name in HEAVY_FOLDERS:
                shutil.rmtree(site / "runs" / run["id"] / browser / name, ignore_errors=True)
    history_file.write_text(json.dumps({"runs": runs}, indent=2) + "\n", encoding="utf-8")
    return runs


# ---------- Writing the page ----------


def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def when(timestamp: str) -> str:
    """``2026-12-23T10:02:11Z`` as ``23 Dec 2026, 10:02 UTC``."""
    moment = datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ")
    return f"{moment.day} {moment.strftime('%b %Y, %H:%M')} UTC"


def duration(seconds: float) -> str:
    return f"{seconds:.0f} s" if seconds < 90 else f"{seconds / 60:.1f} min"


def merge_scenarios(per_browser: dict[str, dict]) -> list[dict]:
    """Line the browsers' results up per scenario: one feature list with a status per browser."""
    features: dict[str, dict] = {}
    for browser in BROWSERS:
        if browser not in per_browser:
            continue
        for feature in per_browser[browser]["features"]:
            merged = features.setdefault(feature["name"], {"name": feature["name"], "doc": feature["doc"], "scenarios": {}})
            for scenario in feature["scenarios"]:
                entry = merged["scenarios"].setdefault(
                    scenario["name"], {"name": scenario["name"], "doc": scenario["doc"], "steps": scenario["steps"], "results": {}}
                )
                entry["results"][browser] = scenario
    return [{**feature, "scenarios": list(feature["scenarios"].values())} for feature in features.values()]


def render_step(step: str) -> str:
    word, _, rest = step.partition(" ")
    if word in STEP_WORDS:
        return f'<li><span class="word">{esc(word)}</span> {esc(rest)}</li>'
    return f"<li>{esc(step)}</li>"


def render_scenario(scenario: dict, run: dict, site: Path, site_url: str) -> str:
    run_path = f"runs/{run['id']}"
    chips = []
    for browser in BROWSERS:
        result = scenario["results"].get(browser)
        if result is None:
            chips.append(f'<span class="chip none">{BROWSER_NAMES[browser]}: no result</span>')
            continue
        state = "pass" if result["status"] == "PASS" else "fail" if result["status"] == "FAIL" else "none"
        mark = {"pass": "✓ passed", "fail": "✗ failed", "none": "skipped"}[state]
        chips.append(
            f'<a class="chip {state}" href="{run_path}/{browser}/log.html#{esc(result["id"])}">'
            f"{BROWSER_NAMES[browser]}: {mark}</a>"
        )
    failures = [
        f"<p class=\"failure\"><strong>{BROWSER_NAMES[browser]}:</strong> {esc(result['message'])}</p>"
        for browser, result in scenario["results"].items()
        if result["status"] == "FAIL" and result["message"]
    ]
    slug = slug_for(scenario["name"])
    watch = ""
    for browser in BROWSERS:
        video = f"{run_path}/{browser}/videos/{slug}.webm"
        trace = f"{run_path}/{browser}/traces/{slug}.zip"
        if not (site / video).exists():
            continue
        trace_link = ""
        if (site / trace).exists():
            viewer = "https://trace.playwright.dev/?trace=" + quote(f"{site_url}/{trace}", safe="")
            trace_link = (
                f'<p class="note"><a href="{esc(viewer)}">Step through this run in the Playwright trace viewer</a>'
                " to see the page before and after every action.</p>"
            )
        watch = (
            "<details><summary>Watch it run</summary>"
            f'<video controls preload="none" src="{video}"></video>'
            f'<p class="note">Recorded in {BROWSER_NAMES[browser]} during this run.</p>{trace_link}</details>'
        )
        break
    doc = f'<p class="note">{esc(scenario["doc"])}</p>' if scenario["doc"] else ""
    steps = "".join(render_step(step) for step in scenario["steps"])
    return (
        '<article class="scenario">'
        f"<h4>{esc(scenario['name'])}</h4>{doc}"
        f'<p class="chips">{"".join(chips)}</p>{"".join(failures)}'
        f'<ol class="steps">{steps}</ol>{watch}'
        "</article>"
    )


def render_history(runs: list[dict]) -> str:
    rows = []
    for run in runs:
        cells = []
        for browser in BROWSERS:
            result = run["browsers"].get(browser)
            if result is None:
                cells.append("<td>no result</td>")
                continue
            total = result["passed"] + result["failed"]
            state = "fail" if result["failed"] else "pass"
            cells.append(
                f'<td><a class="{state}" href="runs/{esc(run["id"])}/{browser}/report.html">'
                f"{result['passed']} of {total} passed</a></td>"
            )
        number = f'<a href="{esc(run["run_url"])}">#{esc(run["id"])}</a>' if run.get("run_url") else f"#{esc(run['id'])}"
        rows.append(
            f"<tr><td>{number}</td><td>{esc(when(run['started']))}</td>"
            f"<td>{esc(TRIGGERS.get(run['trigger'], run['trigger']))}</td>{''.join(cells)}</tr>"
        )
    heads = "".join(f"<th>{BROWSER_NAMES[browser]}</th>" for browser in BROWSERS)
    return (
        '<div class="scroll"><table><thead><tr><th>Run</th><th>Started</th><th>Started by</th>'
        f"{heads}</tr></thead><tbody>{''.join(rows)}</tbody></table></div>"
    )


def render_page(run: dict, features: list[dict], runs: list[dict], site: Path, site_url: str, repo_url: str) -> str:
    browsers = [browser for browser in BROWSERS if browser in run["browsers"]]
    scenario_count = sum(len(feature["scenarios"]) for feature in features)
    failed = sum(
        1
        for feature in features
        for scenario in feature["scenarios"]
        if any(result["status"] == "FAIL" for result in scenario["results"].values())
    )
    target = run["target"]
    host = target.split("://", 1)[-1].rstrip("/")
    browser_words = f"{len(browsers)} browser{'s' if len(browsers) != 1 else ''}"
    if failed == 0 and len(browsers) == len(BROWSERS):
        verdict, state = f"Yes. All {scenario_count} scenarios passed in {browser_words}.", "pass"
    elif failed == 0:
        missing = ", ".join(BROWSER_NAMES[browser] for browser in BROWSERS if browser not in browsers)
        verdict, state = f"Mostly. All {scenario_count} scenarios passed, but {missing} gave no result.", "fail"
    else:
        verdict, state = f"Not entirely. {failed} of {scenario_count} scenarios failed.", "fail"
    longest = max(result["seconds"] for result in run["browsers"].values())
    run_link = f' · <a href="{esc(run["run_url"])}">this run on GitHub</a>' if run.get("run_url") else ""
    feature_html = "".join(
        f'<section class="feature"><h3>{esc(feature["name"])}</h3><p>{esc(feature["doc"])}</p>'
        + "".join(render_scenario(scenario, run, site, site_url) for scenario in feature["scenarios"])
        + "</section>"
        for feature in features
    )
    workflow_url = f"{repo_url}/blob/main/.github/workflows/site-tests.yml"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Is {esc(host)} working? Automated test results</title>
<meta name="description" content="Automated end-to-end tests of {esc(host)}: the latest results, what each scenario checks, and a video of every run.">
<style>
:root {{ --bg: #fff; --text: #1f2d4d; --muted: #5b667d; --line: #d9dee8; --card: #f6f8fb; --link: #0b6b62;
  --pass: #0f6e56; --pass-bg: #e1f5ee; --fail: #a32d2d; --fail-bg: #fcebeb; --none: #5e5e5e; --none-bg: #efefef; }}
@media (prefers-color-scheme: dark) {{
  :root {{ --bg: #1c1f26; --text: #e6e9ef; --muted: #a3acbd; --line: #3a4150; --card: #252a33; --link: #5dcaa5;
    --pass: #9fe1cb; --pass-bg: #0b3b31; --fail: #f7c1c1; --fail-bg: #4a1c1c; --none: #d1d1d1; --none-bg: #3a3a3a; }}
}}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--text); font: 17px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; }}
main {{ max-width: 860px; margin: 0 auto; padding: 32px 20px 64px; }}
a {{ color: var(--link); }}
h1 {{ font-size: 2em; line-height: 1.2; margin: 8px 0 12px; }}
h2 {{ font-size: 1.35em; margin: 48px 0 8px; padding-bottom: 6px; border-bottom: 1px solid var(--line); }}
h3 {{ font-size: 1.1em; margin: 28px 0 0; }}
h4 {{ font-size: 1em; margin: 0 0 8px; }}
p {{ margin: 6px 0 12px; }}
.eyebrow, .note, .meta {{ color: var(--muted); font-size: .9em; }}
.verdict {{ font-size: 1.25em; font-weight: 600; padding: 12px 16px; border-radius: 8px; margin: 16px 0 8px; }}
.verdict.pass {{ background: var(--pass-bg); color: var(--pass); }}
.verdict.fail {{ background: var(--fail-bg); color: var(--fail); }}
.scenario {{ background: var(--card); border: 1px solid var(--line); border-radius: 8px; padding: 16px; margin: 12px 0; }}
.chips {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 10px; }}
.chip {{ font-size: .85em; font-weight: 600; text-decoration: none; padding: 3px 10px; border-radius: 999px; }}
.chip.pass, td a.pass {{ color: var(--pass); }} .chip.pass {{ background: var(--pass-bg); }}
.chip.fail, td a.fail {{ color: var(--fail); }} .chip.fail {{ background: var(--fail-bg); }}
.chip.none {{ color: var(--none); background: var(--none-bg); }}
.failure {{ color: var(--fail); font-size: .9em; }}
.steps {{ list-style: none; margin: 0; padding: 0; }}
.steps li {{ padding: 2px 0; }}
.word {{ display: inline-block; min-width: 3.4em; font-weight: 600; color: var(--muted); }}
details {{ margin-top: 12px; }} summary {{ cursor: pointer; color: var(--link); font-weight: 600; }}
video {{ display: block; width: 100%; max-width: 640px; margin: 10px 0 4px; border: 1px solid var(--line); border-radius: 6px; }}
.scroll {{ overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: .92em; }}
th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--line); white-space: nowrap; }}
footer {{ margin-top: 56px; padding-top: 16px; border-top: 1px solid var(--line); }}
</style>
</head>
<body>
<main>
<p class="eyebrow"><a href="{esc(target)}">{esc(host)}</a> · automated tests</p>
<h1>Is {esc(host)} working?</h1>
<p class="verdict {state}">{esc(verdict)}</p>
<p class="meta">Last run: {esc(when(run["started"]))} · started by {esc(TRIGGERS.get(run["trigger"], run["trigger"]))} · took {esc(duration(longest))}{run_link}</p>
<p>This page is written by the tests themselves. Each scenario below describes something a visitor to
<a href="{esc(target)}">{esc(host)}</a> should be able to see or do. Every week a robot tries each one in three browsers
and publishes what happened here.</p>

<h2>The scenarios</h2>
<p class="note">Each result links to the step-by-step log of that browser.</p>
{feature_html}

<h2>Past runs</h2>
{render_history(runs)}

<h2>How this works</h2>
<ul>
<li>The scenarios are written in plain Given/When/Then sentences with <a href="https://robotframework.org">Robot Framework</a>.</li>
<li>The <a href="https://robotframework-browser.org">Browser library</a> drives real browsers through Playwright, and records the video and the trace.</li>
<li>A <a href="{esc(workflow_url)}">GitHub Actions workflow</a> runs them every Monday, on demand, and after the site is deployed, in Chromium, Firefox and WebKit in parallel.</li>
<li>A Python script turns the results into this page. The last {len(runs)} run{'s are' if len(runs) != 1 else ' is'} kept.</li>
</ul>
<p>The tests, the workflow and this page's generator are in <a href="{esc(repo_url)}">the source repository</a>.</p>

<footer><a href="{esc(target)}">← Back to {esc(host)}</a></footer>
</main>
</body>
</html>
"""


def render_summary(run: dict, features: list[dict], site_url: str) -> str:
    """A short Markdown report for the GitHub Actions run page."""
    lines = [f"## Results for {run['target']}", "", "| Scenario | " + " | ".join(BROWSER_NAMES[b] for b in BROWSERS) + " |"]
    lines.append("| --- |" + " --- |" * len(BROWSERS))
    for feature in features:
        for scenario in feature["scenarios"]:
            cells = [scenario["results"].get(browser, {}).get("status", "no result").lower() for browser in BROWSERS]
            lines.append(f"| {scenario['name']} | " + " | ".join(cells) + " |")
    lines += ["", f"Published at {site_url}/"]
    return "\n".join(lines) + "\n"


# ---------- Command line ----------


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--results", type=Path, required=True, help="folder with one results folder per browser")
    parser.add_argument("--site", type=Path, required=True, help="copy of the published site to update")
    parser.add_argument("--run-id", required=True, help="short name of this run, used in its address")
    parser.add_argument("--run-url", default="", help="address of the GitHub Actions run")
    parser.add_argument("--trigger", default="local", help="what started the run (the GitHub event name)")
    parser.add_argument("--target", default="https://chedea.eu", help="the site that was tested")
    parser.add_argument("--site-url", default="https://chedea.eu/testing", help="where this results site is published")
    parser.add_argument("--repo-url", default="https://github.com/nicolae-chedea/testing")
    parser.add_argument("--custom-domain", default="", help="write a CNAME file for this domain")
    parser.add_argument("--keep", type=int, default=10, help="how many runs to keep")
    parser.add_argument("--summary", type=Path, help="also append a Markdown summary to this file")
    args = parser.parse_args()

    found = find_results(args.results)
    if not found:
        raise SystemExit(f"No browser results found in {args.results}")
    facts = load_facts(ROOT / "resources" / "facts.resource")
    per_browser = {browser: read_browser_results(folder / "output.xml", facts) for browser, folder in found.items()}

    args.site.mkdir(parents=True, exist_ok=True)
    publish_run(found, args.site / "runs" / args.run_id)
    site_url = args.site_url.rstrip("/")
    run = {
        "id": args.run_id,
        "started": min(result["started"] for result in per_browser.values()),
        "trigger": args.trigger,
        "run_url": args.run_url,
        "target": args.target.rstrip("/"),
        "browsers": {
            browser: {key: result[key] for key in ("passed", "failed", "skipped", "seconds")}
            for browser, result in per_browser.items()
        },
    }
    runs = update_history(args.site, run, args.keep)
    features = merge_scenarios(per_browser)
    page = render_page(run, features, runs, args.site, site_url, args.repo_url.rstrip("/"))
    (args.site / "index.html").write_text(page, encoding="utf-8")
    (args.site / ".nojekyll").write_text("", encoding="utf-8")
    if args.custom_domain:
        (args.site / "CNAME").write_text(args.custom_domain + "\n", encoding="utf-8")
    if args.summary:
        with args.summary.open("a", encoding="utf-8") as summary:
            summary.write(render_summary(run, features, site_url))
    print(f"Run {args.run_id}: wrote {args.site / 'index.html'} ({len(runs)} run(s) kept)")


if __name__ == "__main__":
    main()
