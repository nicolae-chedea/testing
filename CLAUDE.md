# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

End-to-end tests for the live site [chedea.eu](https://chedea.eu), whose source is a different
repository (`nicolae-chedea/nicolae-chedea.github.io`). The scenarios are BDD-style Robot Framework
tests that drive real browsers through the Browser library (Playwright). A weekly GitHub Actions
pipeline runs them and publishes the results at [testing.chedea.eu](https://testing.chedea.eu).

## Commands

Setup (Python 3.11+, no Node.js needed):

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
rfbrowser install
```

Run the scenarios. Always pass the `tests` folder and filter inside it:

```bash
robot --outputdir results/chromium tests
robot --outputdir results/chromium --test "Every link on the home page works" tests
robot --outputdir results/chromium --include links tests
```

Do not run a single file (`robot tests/links.robot`): that skips `tests/__init__.robot`, which
opens the browser chosen by `${BROWSER}` and registers the teardown that saves the video.

Variables, all optional: `--variable BROWSER:webkit` (chromium, firefox, webkit),
`HEADLESS:false`, `RECORD:true` (video and trace per scenario), `BASE_URL:http://localhost:8000`.
By default the tests run against the live site.

Unit tests of the Python code:

```bash
python -m pytest unit
python -m pytest unit/test_links.py::test_check_link_follows_a_redirect
```

Build the results page from local results and look at it:

```bash
python scripts/build_site.py --results results --site site --run-id local-1
python -m http.server --directory site
```

There is no linter or formatter configured.

## How the tests are layered

Each layer only talks to the one below it:

1. `tests/*.robot`: scenarios. Only Given/When/Then lines and expected values. No selectors, no
   JavaScript, no library calls.
2. `resources/visitor.resource`: the "Given" steps (who is visiting) and the life cycle of a visit.
   `resources/site.resource`: the "When" and "Then" steps, and every selector.
3. `libraries/*.py`: plain functions that Robot Framework exposes as keywords. They contain no
   browser code, which is what makes them unit-testable in `unit/`.

`resources/facts.resource` holds what the site is expected to say (name, role, menu, CV sections).
When the site changes, that is the file to update.

Conventions that are easy to break:

- Step keywords are lower-case sentences from the visitor's point of view. Robot Framework strips
  `Given`/`When`/`Then`/`And` before matching, so a step is defined once and usable with any of them.
- Embedded arguments use a pattern to stay unambiguous, for example
  `a ${device:desktop|phone} visitor on the ${page:home|CV} page`.
- Every scenario gets a fresh browser context through `Start a visit`. It does nothing when the
  scenario already has one, so a `[Template]` keyword can repeat its "Given" step for each row.
- The menu check passes when the expected entries are present in order; extra entries are allowed.
  This lets the site add a page without failing the run before `facts.resource` is updated.

## Link checking

Links to the site itself are fetched by the browser (`Http ... HEAD`). Links to other websites are
requested from Python (`libraries/Links.py`), because a page may not read another site's answer.

LinkedIn answers every automated request with HTTP 999, whatever the address. Links listed in
`@{LINKS_NOT_REQUESTED}` are therefore not requested, and they only pass if they are exactly the
listed address.

## Recordings and the results site

With `RECORD:true`, each scenario saves `videos/<slug>.webm` and `traces/<slug>.zip`, where the slug
comes from the scenario's name. `scripts/build_site.py` finds them by recomputing the same slug, so
`slug_for` in `libraries/Recordings.py` and in `scripts/build_site.py` must stay identical (a unit
test checks this).

`build_site.py` adds one run to a copy of the published site: it reads each browser's `output.xml`,
writes `index.html`, `history.json` and `runs/<run id>/<browser>/`, keeps the last 10 runs and lets
only the latest keep its videos and traces. The step texts on the page are read from the results,
with variables filled in from `facts.resource`.

## The pipeline

`.github/workflows/site-tests.yml` has three jobs: `helpers` (pytest), `scenarios` (one per browser,
in parallel; only Chromium records) and `publish`.

- It starts on a schedule (Mondays 05:23 UTC), by hand, and on a `site-deployed` repository
  dispatch. It does not run on pushes or pull requests, so a change here is not tested by CI until a
  run is started. Run the scenarios locally before pushing, or start the workflow afterwards.
- `publish` replaces the `gh-pages` branch with a single new commit on every run. That branch is the
  published site and is machine-owned: never edit it by hand.
- The push to `gh-pages` goes through a second working tree of the checkout, so it uses the
  credentials the checkout step sets up. Pushing with the job token in the address was refused with
  HTTP 403.
- The site's address and domain come from the repository variables `SITE_URL` and `CUSTOM_DOMAIN`.
  The generator writes the `CNAME` file on every run; without it the next run would drop the custom
  domain.

## Things worth knowing

- The `more-scenarios` branch holds 19 further scenarios that were set aside (CV and its PDF,
  privacy, link previews, themes, phone layout, retired pages). It adds `pypdf`.
- Playwright's Firefox has failed to start on macOS 27 ("Could not find profile folder"). If that
  happens locally, rely on the pipeline for Firefox.
