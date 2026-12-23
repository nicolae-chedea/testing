*** Settings ***
Documentation       What a visitor to chedea.eu should be able to see and do, written as
...                 scenarios. One file per feature.

Name                chedea.eu
Resource            ../resources/visitor.resource

Suite Setup         Open the browser
Suite Teardown      Close Browser    ALL
Test Teardown       End the visit
Test Timeout        2 minutes
