*** Settings ***
Documentation       Pages that were removed from the site stay removed.

Name                Retired pages
Resource            ../resources/site.resource

Test Tags           retired


*** Test Cases ***
The empty blog pages are gone
    [Documentation]    The site has no blog posts, so its empty archive, tag, category and
    ...    author pages and its empty feed were taken down.
    [Template]    A retired address is not found
    /archives.html
    /tags.html
    /categories.html
    /authors.html
    /feeds/all.atom.xml

The old build folder is not published
    [Template]    A retired address is not found
    /output/index.html


*** Keywords ***
A retired address is not found
    [Arguments]    ${path}
    Given a desktop visitor
    When the visitor asks for the address "${path}"
    Then the site answers "page not found"
