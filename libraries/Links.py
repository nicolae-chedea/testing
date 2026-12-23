"""Keywords for checking the links found on a page.

The browser collects the links. Links to the site itself are then fetched by
the browser too. Links to other websites are requested from here instead,
because a page is not allowed to read another website's answer (the browser's
same-origin rule).
"""

from __future__ import annotations

import time
import urllib.error
import urllib.request
from urllib.parse import urldefrag, urlsplit

# Says who is asking, so the owner of a linked site can tell what this is.
USER_AGENT = "chedea.eu-site-tests (+https://chedea.eu/testing/)"


def sort_links(site_url: str, hrefs: list[str]) -> dict[str, list[str]]:
    """Group the links of a page by where they lead.

    Returns a dictionary with four lists, each without duplicates and sorted:

    - ``internal``: pages and files of the site itself, without ``#fragment``
    - ``external``: other websites
    - ``email``: ``mailto:`` links
    - ``other``: everything else, such as ``javascript:`` links
    """
    site_host = urlsplit(site_url).netloc.lower()
    groups: dict[str, set[str]] = {"internal": set(), "external": set(), "email": set(), "other": set()}
    for href in hrefs:
        parts = urlsplit(href)
        scheme = parts.scheme.lower()
        if scheme == "mailto":
            groups["email"].add(href)
        elif scheme in ("http", "https"):
            if parts.netloc.lower() == site_host:
                groups["internal"].add(urldefrag(href).url)
            else:
                groups["external"].add(href)
        else:
            groups["other"].add(href)
    return {name: sorted(links) for name, links in groups.items()}


def check_link(url: str, timeout: float = 15.0, attempts: int = 2) -> dict:
    """Request ``url`` and report how the website answered.

    Redirects are followed. A failed attempt is repeated once, so a single
    network hiccup does not fail the run. Returns a dictionary with the keys
    ``url``, ``requested``, ``ok``, ``status``, ``final_url`` and ``problem``.
    """
    answer = {"url": url, "requested": True, "ok": False, "status": None, "final_url": "", "problem": ""}
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                answer.update(ok=True, status=response.status, final_url=response.geturl(), problem="")
                return answer
        except urllib.error.HTTPError as error:
            answer.update(status=error.code, final_url=error.geturl() or "", problem=f"answered {error.code}")
            if not 500 <= error.code < 600:  # only a server error is worth a second try
                return answer
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            answer.update(status=None, problem=f"no answer: {error}")
        if attempt < attempts:
            time.sleep(2)
    return answer


def check_links(urls: list[str], not_requested: list[str] | None = None) -> list[dict]:
    """Check every link in ``urls`` and return one answer per link.

    Links listed in ``not_requested`` are reported without being requested.
    That is for websites that refuse every automated request, whatever the
    address: a request would say nothing about the link.
    """
    skipped = set(not_requested or [])
    answers = []
    for url in urls:
        if url in skipped:
            answers.append(
                {"url": url, "requested": False, "ok": True, "status": None, "final_url": "", "problem": ""}
            )
        else:
            answers.append(check_link(url))
    return answers
