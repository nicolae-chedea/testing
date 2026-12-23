"""Unit tests for libraries/Recordings.py."""

import Recordings


def test_slug_for_makes_a_file_safe_name():
    assert Recordings.slug_for("Every link on the home page works") == "every-link-on-the-home-page-works"
    assert Recordings.slug_for('The page is headed "CV" (PDF)!') == "the-page-is-headed-cv-pdf"
    assert Recordings.slug_for("???") == "unnamed"


def test_keep_video_moves_the_recording_and_removes_its_folder(tmp_path):
    recording = tmp_path / "recording"
    recording.mkdir()
    (recording / "3f9a.webm").write_bytes(b"video")
    target = tmp_path / "videos" / "scenario.webm"

    kept = Recordings.keep_video(str(recording), str(target))

    assert kept == str(target)
    assert target.read_bytes() == b"video"
    assert not recording.exists()


def test_keep_video_returns_nothing_when_nothing_was_recorded(tmp_path):
    assert Recordings.keep_video(str(tmp_path), str(tmp_path / "scenario.webm")) == ""
