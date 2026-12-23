*** Settings ***
Documentation       The site keeps a visit to itself: nothing is loaded from other websites.

Name                Privacy
Resource            ../resources/site.resource

Test Tags           privacy


*** Test Cases ***
The home page contacts no other website
    Given a desktop visitor
    When the visitor opens the home page
    Then every file the page loaded came from the site itself

The CV page contacts no other website
    Given a desktop visitor
    When the visitor opens the CV page
    Then every file the page loaded came from the site itself

The fonts are served by the site
    Given a desktop visitor
    When the visitor opens the CV page
    Then the text is set in "Source Sans Pro"
    And the text font files came from the site's own fonts folder
