*** Settings ***
Documentation       The site adapts to the visitor's device and colour preference.

Name                Appearance
Resource            ../resources/site.resource

Test Tags           appearance


*** Test Cases ***
A visitor who prefers dark mode gets the dark theme
    Given a visitor who prefers a dark colour scheme
    When the visitor opens the home page
    Then the page background is dark

A visitor who prefers light mode gets the light theme
    Given a visitor who prefers a light colour scheme
    When the visitor opens the home page
    Then the page background is light

Choosing a theme overrides the browser preference and is kept
    Given a visitor who prefers a light colour scheme
    When the visitor opens the home page
    And the visitor chooses the dark theme
    Then the page background is dark
    When the visitor reloads the page
    Then the page background is dark
    And the visitor chooses the browser theme
    Then the page background is light

On a desktop the sidebar stays beside the content
    Given a desktop visitor
    When the visitor opens the home page
    Then the sidebar takes a quarter of the screen width

On a phone the sidebar becomes a header
    Given a phone visitor
    When the visitor opens the home page
    Then the sidebar spans the full screen width
    And the content starts below the sidebar

On a phone each date sits under its employer
    Given a phone visitor
    When the visitor opens the CV page
    Then each date sits under its employer line
