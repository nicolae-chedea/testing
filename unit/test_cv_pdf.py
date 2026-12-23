"""Unit tests for the text checks of libraries/CvPdf.py."""

import pytest

import CvPdf

# How the text of a PDF comes out: broken into lines, with the dates on the line after the title.
PDF_TEXT = """Experience
Manager, Software QA
DOOR (formerly Latch) · Timișoara, Romania Dec 2024 – Present
I lead a QA team.
QA Tech Lead
Latch · Timișoara, Romania Oct 2024 – Dec 2024
"""


def test_normalise_collapses_line_breaks_and_non_breaking_spaces():
    assert CvPdf.normalise("Nicolae\u00a0CHEDEA\n  Software   QA\tManager ") == "Nicolae CHEDEA Software QA Manager"


def test_text_should_mention_ignores_how_the_pdf_breaks_lines():
    CvPdf.text_should_mention("Software QA\nManager", "Software QA Manager")
    with pytest.raises(AssertionError, match="does not mention"):
        CvPdf.text_should_mention(PDF_TEXT, "Senior DevOps Engineer")


def test_text_should_list_role_finds_a_title_followed_by_its_dates():
    CvPdf.text_should_list_role(PDF_TEXT, "Manager, Software QA", "Dec 2024 – Present")
    CvPdf.text_should_list_role(PDF_TEXT, "QA Tech Lead", "Oct 2024 – Dec 2024")


def test_text_should_list_role_fails_when_the_dates_differ():
    with pytest.raises(AssertionError, match="but not with the dates"):
        CvPdf.text_should_list_role(PDF_TEXT, "QA Tech Lead", "Oct 2024 – Jan 2025")


def test_text_should_list_role_fails_when_the_role_is_missing():
    with pytest.raises(AssertionError, match="does not list the role"):
        CvPdf.text_should_list_role(PDF_TEXT, "Software Developer", "Mar 2008 – Dec 2009")


def test_text_should_list_role_does_not_borrow_dates_from_a_distant_role():
    far_apart = "QA Tech Lead " + "x" * (CvPdf.DATES_WITHIN + 50) + " Oct 2024 – Dec 2024"
    with pytest.raises(AssertionError, match="but not with the dates"):
        CvPdf.text_should_list_role(far_apart, "QA Tech Lead", "Oct 2024 – Dec 2024")


def test_text_should_list_role_checks_every_place_the_title_appears():
    text = "QA Tech Lead is mentioned in the summary. " + "x" * 300 + " QA Tech Lead Latch Oct 2024 – Dec 2024"
    CvPdf.text_should_list_role(text, "QA Tech Lead", "Oct 2024 – Dec 2024")
