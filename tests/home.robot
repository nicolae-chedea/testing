*** Settings ***
Documentation       A visitor meets Nicu on the home page.

Name                Home page
Resource            ../resources/site.resource

Test Tags           home


*** Test Cases ***
The sidebar leads to the CV
    Given a desktop visitor on the home page
    When the visitor follows the "CV" link in the sidebar
    Then the CV page is shown

The contact links point to the right places
    Given a desktop visitor on the home page
    Then the LinkedIn contact link points to "${LINKEDIN_URL}"
    And the GitHub contact link points to "${GITHUB_URL}"
    And the email contact link points to "mailto:${EMAIL}"
