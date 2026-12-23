*** Settings ***
Documentation       Every link on the home page takes the visitor somewhere that works.

Name                Links
Resource            ../resources/site.resource

Test Tags           links


*** Test Cases ***
Every link on the home page works
    Given a desktop visitor on the home page
    When the visitor tries every link on the page
    Then every link to the site itself opens
    And every link to another website is answered
    And every email link is addressed to "${EMAIL}"
