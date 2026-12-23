"""Unit tests for the pure parts of scripts/build_site.py."""

import json

import build_site

FACTS = {
    "${ROLE}": ("Software QA Manager",),
    "@{MENU}": ("About", "CV"),
    "${LINKEDIN_URL}": ("https://www.linkedin.com/in/nicu-chedea/",),
    "@{LINKS_NOT_REQUESTED}": ("${LINKEDIN_URL}",),
}


def run(run_id):
    return {
        "id": run_id,
        "started": "2026-12-23T10:02:11Z",
        "trigger": "schedule",
        "run_url": "",
        "target": "https://chedea.eu",
        "browsers": {"chromium": {"passed": 2, "failed": 0, "skipped": 0, "seconds": 7.0}},
    }


def test_resolve_fills_in_known_values_and_leaves_unknown_ones():
    assert build_site.resolve('the role is "${ROLE}"', FACTS) == 'the role is "Software QA Manager"'
    assert build_site.resolve("@{MENU}", FACTS) == "About, CV"
    assert build_site.resolve("@{LINKS_NOT_REQUESTED}", FACTS) == "https://www.linkedin.com/in/nicu-chedea/"
    assert build_site.resolve("${UNKNOWN}", FACTS) == "${UNKNOWN}"


def test_step_text_appends_the_arguments():
    assert build_site.step_text("And the sidebar menu offers", ("@{MENU}",), FACTS) == (
        "And the sidebar menu offers: About, CV"
    )
    assert build_site.step_text("When the visitor opens the CV page", (), FACTS) == "When the visitor opens the CV page"


def test_slug_matches_the_one_used_for_recordings():
    import Recordings

    name = "Every link on the home page works"
    assert build_site.slug_for(name) == Recordings.slug_for(name)


def test_when_and_duration_read_naturally():
    assert build_site.when("2026-12-03T05:23:00Z") == "3 Dec 2026, 05:23 UTC"
    assert build_site.duration(7.4) == "7 s"
    assert build_site.duration(150) == "2.5 min"


def test_update_history_keeps_the_newest_runs_and_slims_the_older_ones(tmp_path):
    for run_id in ("1", "2", "3"):
        videos = tmp_path / "runs" / run_id / "chromium" / "videos"
        videos.mkdir(parents=True)
        (videos / "scenario.webm").write_bytes(b"video")
        (videos.parent / "log.html").write_text("log")
        runs = build_site.update_history(tmp_path, run(run_id), keep=2)

    assert [entry["id"] for entry in runs] == ["3", "2"]
    assert json.loads((tmp_path / "history.json").read_text())["runs"] == runs
    assert not (tmp_path / "runs" / "1").exists()
    assert (tmp_path / "runs" / "3" / "chromium" / "videos" / "scenario.webm").exists()
    assert not (tmp_path / "runs" / "2" / "chromium" / "videos").exists()
    assert (tmp_path / "runs" / "2" / "chromium" / "log.html").exists()


def test_update_history_replaces_a_run_that_is_published_again(tmp_path):
    build_site.update_history(tmp_path, run("1"), keep=5)
    runs = build_site.update_history(tmp_path, run("1"), keep=5)
    assert [entry["id"] for entry in runs] == ["1"]
