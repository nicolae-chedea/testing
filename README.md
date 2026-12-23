# Automated tests for chedea.eu

End-to-end tests of [chedea.eu](https://chedea.eu), written as plain Given/When/Then scenarios and
run every week in three browsers. The results are public:
**[testing.chedea.eu](https://testing.chedea.eu/)** (chedea.eu/testing leads there too).

- **Scenarios:** [Robot Framework](https://robotframework.org) in its BDD style.
- **Browser automation:** the [Browser library](https://robotframework-browser.org), which drives
  Chromium, Firefox and WebKit through Playwright.
- **Helpers:** small Python keyword libraries, with their own unit tests.
- **Pipeline:** a GitHub Actions workflow that runs weekly, on demand and after the site deploys,
  then publishes the reports, a video and a trace of each scenario.

## What is tested

| Feature | What its scenarios check |
| --- | --- |
| [Site structure](tests/structure.robot) | The site has all its sections. |
| [Links](tests/links.robot) | Every link on the home page works. |
| [Home page](tests/home.robot) | The sidebar leads to the CV, and the contact links point to the right places. |
| [CV](tests/cv.robot) | The CV downloads as a PDF, and the PDF lists the same roles and dates as the page. |
| [Privacy](tests/privacy.robot) | No page loads anything from another website, and the fonts are the site's own. |
| [Link previews](tests/link_previews.robot) | A shared link to each page has the right title, address and description. |
| [Appearance](tests/appearance.robot) | Dark and light themes follow the visitor's preference, and the layout adapts to a phone. |
| [Retired pages](tests/retired_pages.robot) | Pages that were taken down stay down. |

A scenario reads like this:

```robotframework
Every link on the home page works
    Given a desktop visitor on the home page
    When the visitor tries every link on the page
    Then every link to the site itself opens
    And every link to another website is answered
    And every email link is addressed to "${EMAIL}"
```

## How the repository is organised

| Path | What it holds |
| --- | --- |
| `tests/` | The scenarios, one file per feature. |
| `resources/visitor.resource` | The "Given" steps: who is visiting, and the setup and teardown of a visit. |
| `resources/site.resource` | The "When" and "Then" steps, with the selectors behind them. |
| `resources/facts.resource` | What the site is expected to say. Update it when the site changes. |
| `libraries/` | Python keyword libraries: link checking, reading the CV PDF, page checks, video handling. |
| `scripts/build_site.py` | Turns the results of a run into the public results page. |
| `unit/` | Unit tests for the Python code. |
| `.github/workflows/site-tests.yml` | The pipeline. |

## Running the tests locally

Python 3.11 or newer is needed. Node.js is not.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
rfbrowser install          # downloads the Playwright browsers, once
```

```bash
robot --outputdir results/chromium tests
```

Useful variations:

```bash
robot --variable BROWSER:webkit --outputdir results/webkit tests
robot --variable HEADLESS:false --outputdir results/chromium tests      # watch the browser
robot --variable RECORD:true --outputdir results/chromium tests         # save a video and a trace
robot --variable BASE_URL:http://localhost:8000 --outputdir results/chromium tests
```

The unit tests of the Python helpers:

```bash
python -m pytest unit
```

To see the results page a run would publish:

```bash
python scripts/build_site.py --results results --site site --run-id local-1
python -m http.server --directory site
```

## The pipeline

[`site-tests.yml`](.github/workflows/site-tests.yml) has three jobs:

1. **Python helpers** runs the unit tests.
2. **Scenarios** runs the scenarios in Chromium, Firefox and WebKit, in parallel. Chromium also
   records a video and a Playwright trace of each scenario.
3. **Publish** adds the run to the results site on the `gh-pages` branch. It keeps the last 10
   runs; only the latest keeps its videos and traces.

It starts in four ways:

- **Every Monday** at 05:23 UTC.
- **By hand**, with the "Run workflow" button on the Actions page.
- **After the site deploys**, when the site's repository sends a `site-deployed` event.
- **On a pull request** to this repository. That run tries the change in all three browsers and
  publishes nothing.

### Starting a run after the site deploys

One repository cannot start a workflow in another with its built-in token, so this needs a token
of your own:

1. Create a fine-grained personal access token that can access only this repository, with the
   "Contents: read and write" permission.
2. Save it in the site's repository as the secret `TESTING_DISPATCH_TOKEN`.
3. Add a step to the site's deploy workflow that sends the event:

```yaml
- name: Start the site tests
  env:
    GH_TOKEN: ${{ secrets.TESTING_DISPATCH_TOKEN }}
  run: gh api repos/nicolae-chedea/testing/dispatches -f event_type=site-deployed
```

## Things worth knowing

- **LinkedIn is not requested.** It answers every automated request with its own error (HTTP 999),
  whatever the address. The link to it passes only if it is exactly the address in
  `resources/facts.resource`.
- **The CV PDF is compared with the CV page.** The site's PDF is regenerated by hand, so it can
  fall behind the page. The scenario fails when a role or its dates differ between the two.
- **The menu check allows extra entries.** A new page on the site does not fail the run; a missing
  or reordered entry does.
- **The results page writes itself.** The scenario texts on it are read from the test results, so
  they cannot drift from the tests.
