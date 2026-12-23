"""Small checks and helpers used by the scenarios.

These are plain functions. Robot Framework exposes each one as a keyword, so
``urls_outside`` is called ``Urls Outside`` in a ``.robot`` file. Keeping them free of
any browser code means they can be unit-tested on their own (see ``unit/``).
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

# A colour this dark or darker counts as a dark background, this light or
# lighter as a light one. Mid-greys count as neither, on purpose.
DARK_BELOW = 0.2
LIGHT_ABOVE = 0.8


def urls_outside(site_url: str, urls: list[str]) -> list[str]:
    """Return the URLs that are served by another host than ``site_url``.

    URLs without a host of their own (``data:`` and ``blob:`` URLs) belong to
    the page itself and are never reported.
    """
    site_host = urlsplit(site_url).netloc.lower()
    outside = []
    for url in urls:
        host = urlsplit(url).netloc.lower()
        if host and host != site_host:
            outside.append(url)
    return outside


def every_url_should_belong_to(site_url: str, urls: list[str]) -> None:
    """Fail if any of ``urls`` is served by another host than ``site_url``."""
    outside = urls_outside(site_url, urls)
    if outside:
        listed = "\n".join(f"  {url}" for url in sorted(set(outside)))
        raise AssertionError(
            f"{len(outside)} of {len(urls)} requests left {site_url}:\n{listed}"
        )


def relative_luminance(css_colour: str) -> float:
    """Return how light a CSS ``rgb()``/``rgba()`` colour is, from 0 to 1.

    Uses the WCAG definition of relative luminance, so 0 is black and 1 is
    white.
    """
    match = re.fullmatch(r"rgba?\(([^)]+)\)", css_colour.strip())
    if not match:
        raise ValueError(f"Not an rgb() colour: {css_colour!r}")
    channels = [part for part in re.split(r"[,\s/]+", match.group(1)) if part][:3]
    if len(channels) != 3:
        raise ValueError(f"Not an rgb() colour: {css_colour!r}")

    def linear(channel: str) -> float:
        value = float(channel) / 255
        return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def colour_should_be_dark(css_colour: str) -> None:
    """Fail unless ``css_colour`` is a dark colour."""
    luminance = relative_luminance(css_colour)
    if luminance >= DARK_BELOW:
        raise AssertionError(
            f"{css_colour} is not dark (luminance {luminance:.2f}, expected below {DARK_BELOW})"
        )


def colour_should_be_light(css_colour: str) -> None:
    """Fail unless ``css_colour`` is a light colour."""
    luminance = relative_luminance(css_colour)
    if luminance <= LIGHT_ABOVE:
        raise AssertionError(
            f"{css_colour} is not light (luminance {luminance:.2f}, expected above {LIGHT_ABOVE})"
        )
