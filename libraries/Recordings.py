"""Helpers for the video that is recorded of each scenario.

These are plain functions. Robot Framework exposes each one as a keyword, so
``slug_for`` is called ``Slug For`` in a ``.robot`` file.
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path


def slug_for(name: str) -> str:
    """Turn a scenario name into a name that is safe to use for a file."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "unnamed"


def keep_video(recording_dir: str, target: str) -> str:
    """Move the one video Playwright recorded in ``recording_dir`` to ``target``.

    Playwright names videos with random ids. Giving each one the scenario's
    name lets the results page find it. Returns the new path, or an empty
    string if nothing was recorded.
    """
    videos = sorted(Path(recording_dir).glob("*.webm"))
    if not videos:
        return ""
    destination = Path(target)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(videos[0]), destination)
    shutil.rmtree(recording_dir, ignore_errors=True)
    return str(destination)
