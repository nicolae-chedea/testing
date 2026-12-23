*** Settings ***
Documentation       The site has all the parts a visitor expects to find.

Name                Site structure
Resource            ../resources/site.resource

Test Tags           structure


*** Test Cases ***
The site has all its sections
    Given a desktop visitor on the home page
    Then the sidebar shows the name "${NAME_ON_SITE}" and the role "${ROLE}"
    And the sidebar menu offers    @{MENU}
    And the sidebar has contact links for    @{CONTACT_LINKS}
    And the page is headed "About"
    When the visitor opens the CV page
    Then the page is headed "CV"
    And the CV sections are    @{CV_SECTIONS}
