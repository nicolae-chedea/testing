"""Unit tests for libraries/SiteChecks.py."""

import pytest

import SiteChecks

SITE = "https://chedea.eu"


def test_urls_outside_reports_only_other_hosts():
    urls = [
        "https://chedea.eu/theme/stylesheet/style.min.css",
        "https://fonts.googleapis.com/css2?family=Source+Sans+Pro",
        "https://testing.chedea.eu/",
        "data:image/png;base64,AAAA",
    ]
    assert SiteChecks.urls_outside(SITE, urls) == [
        "https://fonts.googleapis.com/css2?family=Source+Sans+Pro",
        "https://testing.chedea.eu/",
    ]


def test_every_url_should_belong_to_passes_for_the_site_itself():
    SiteChecks.every_url_should_belong_to(SITE, ["https://chedea.eu/fonts/a.woff2", "https://CHEDEA.eu/"])


def test_every_url_should_belong_to_names_the_requests_that_left():
    with pytest.raises(AssertionError, match="1 of 2 requests left https://chedea.eu"):
        SiteChecks.every_url_should_belong_to(SITE, ["https://chedea.eu/", "https://cdn.example.com/less.js"])


def test_relative_luminance_of_black_white_and_the_dark_theme():
    assert SiteChecks.relative_luminance("rgb(0, 0, 0)") == 0
    assert SiteChecks.relative_luminance("rgb(255, 255, 255)") == pytest.approx(1)
    assert SiteChecks.relative_luminance("rgba(51, 51, 51, 1)") == pytest.approx(0.033, abs=0.001)


def test_relative_luminance_refuses_what_is_not_an_rgb_colour():
    with pytest.raises(ValueError):
        SiteChecks.relative_luminance("transparent")


def test_colour_checks_accept_the_theme_backgrounds():
    SiteChecks.colour_should_be_dark("rgb(51, 51, 51)")
    SiteChecks.colour_should_be_light("rgb(255, 255, 255)")


def test_colour_checks_reject_the_opposite_and_a_mid_grey():
    with pytest.raises(AssertionError, match="is not dark"):
        SiteChecks.colour_should_be_dark("rgb(255, 255, 255)")
    with pytest.raises(AssertionError, match="is not light"):
        SiteChecks.colour_should_be_light("rgb(51, 51, 51)")
    with pytest.raises(AssertionError):
        SiteChecks.colour_should_be_dark("rgb(128, 128, 128)")
    with pytest.raises(AssertionError):
        SiteChecks.colour_should_be_light("rgb(128, 128, 128)")
