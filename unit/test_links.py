"""Unit tests for libraries/Links.py, against a small web server started for the test."""

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import Links


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/ok":
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"fine")
        elif self.path == "/moved":
            self.send_response(302)
            self.send_header("Location", "/ok")
            self.end_headers()
        elif self.path == "/refuses-robots":
            self.send_response(999)
            self.end_headers()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def server():
    httpd = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_port}"
    httpd.shutdown()


def test_sort_links_groups_by_destination():
    links = Links.sort_links(
        "https://chedea.eu",
        [
            "https://chedea.eu/cv/#cv",
            "https://chedea.eu/cv/",
            "https://chedea.eu/",
            "https://github.com/nicolae-chedea",
            "mailto:nicu@chedea.eu",
            "javascript:void(0)",
        ],
    )
    assert links == {
        "internal": ["https://chedea.eu/", "https://chedea.eu/cv/"],
        "external": ["https://github.com/nicolae-chedea"],
        "email": ["mailto:nicu@chedea.eu"],
        "other": ["javascript:void(0)"],
    }


def test_sort_links_treats_a_subdomain_as_another_website():
    links = Links.sort_links("https://chedea.eu", ["https://testing.chedea.eu/"])
    assert links["external"] == ["https://testing.chedea.eu/"]
    assert links["internal"] == []


def test_check_link_reports_a_page_that_answers(server):
    answer = Links.check_link(f"{server}/ok")
    assert answer["ok"] is True
    assert answer["status"] == 200
    assert answer["problem"] == ""


def test_check_link_follows_a_redirect(server):
    answer = Links.check_link(f"{server}/moved")
    assert answer["ok"] is True
    assert answer["final_url"] == f"{server}/ok"


def test_check_link_reports_a_missing_page(server):
    answer = Links.check_link(f"{server}/nowhere")
    assert answer["ok"] is False
    assert answer["status"] == 404
    assert answer["problem"] == "answered 404"


def test_check_link_reports_a_site_that_refuses_robots(server):
    answer = Links.check_link(f"{server}/refuses-robots")
    assert answer["ok"] is False
    assert answer["status"] == 999


def test_check_link_reports_a_server_that_does_not_answer():
    answer = Links.check_link("http://127.0.0.1:9/", timeout=2, attempts=1)
    assert answer["ok"] is False
    assert answer["status"] is None
    assert answer["problem"].startswith("no answer")


def test_check_links_does_not_request_the_listed_links(server):
    known = f"{server}/refuses-robots"
    answers = Links.check_links([known, f"{server}/ok"], not_requested=[known])
    assert [answer["requested"] for answer in answers] == [False, True]
    assert all(answer["ok"] for answer in answers)
