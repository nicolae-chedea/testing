*** Settings ***
Documentation       A link to the site looks right when it is shared on LinkedIn, Slack or WhatsApp.

Name                Link previews
Resource            ../resources/site.resource

Test Tags           previews


*** Test Cases ***
A shared link to the home page introduces Nicu
    Given a desktop visitor on the home page
    Then the link preview title is "${NAME_ON_SITE} – ${ROLE}"
    And the link preview address is the page's own address
    And the link preview has a description

A shared link to the CV says it is the CV
    Given a desktop visitor on the CV page
    Then the link preview title is "CV – ${NAME_ON_SITE}"
    And the link preview address is the page's own address
    And the link preview has a description

The preview picture has the size the networks expect
    Given a desktop visitor on the home page
    When the link preview picture loads
    Then the link preview picture is 1200 pixels wide and 630 pixels high
