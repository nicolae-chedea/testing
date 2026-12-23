*** Settings ***
Documentation       What the visitor does and sees: the "When" and "Then" steps.
...
...                 Steps are written from the visitor's point of view. The selectors and the
...                 JavaScript needed to check them stay in this file, out of the scenarios.

Library             Browser    timeout=15s
Library             Collections
Library             ../libraries/Links.py
Resource            visitor.resource
Resource            facts.resource


*** Keywords ***
# ---------- The parts of the site ----------

the sidebar shows the name "${name}" and the role "${role}"
    Get Text    aside h1    ==    ${name}
    Get Text    aside div > p    ==    ${role}

the sidebar menu offers
    [Documentation]    The menu has these entries, in this order. Extra entries are allowed, so
    ...    adding a page to the site does not fail the run before this list is updated.
    [Arguments]    @{expected}
    ${entries}=    Evaluate JavaScript    ${None}
    ...    () => [...document.querySelectorAll('aside nav a')].map(link => link.textContent.trim())
    ${found}=    Evaluate    [entry for entry in $entries if entry in $expected]
    Lists Should Be Equal    ${found}    ${expected}
    ...    msg=The sidebar menu is ${entries}, expected it to offer ${expected} in that order.    values=False

the sidebar has contact links for
    [Arguments]    @{expected}
    VAR    &{icons}    LinkedIn=linkedin    GitHub=github    email=envelope
    FOR    ${name}    IN    @{expected}
        Get Element Count    aside ul.social a.sc-${icons}[${name}]    ==    1
        ...    message=The sidebar has no ${name} contact link.
    END

the page is headed "${heading}"
    Get Text    article.single h1    ==    ${heading}

the CV sections are
    [Arguments]    @{expected}
    ${sections}=    Evaluate JavaScript    ${None}
    ...    () => [...document.querySelectorAll('.cv h2')].map(heading => heading.textContent.trim())
    Lists Should Be Equal    ${sections}    ${expected}

# ---------- Links ----------

the visitor tries every link on the page
    [Documentation]    Collects every link of the page and asks each address for an answer.
    ...    Links to the site itself are fetched by the browser. Links to other websites are
    ...    requested by a Python helper, because a page may not read another site's answer.
    ${hrefs}=    Evaluate JavaScript    ${None}
    ...    () => [...document.querySelectorAll('a[href]')].map(link => link.href)
    ${links}=    Sort Links    ${BASE_URL}    ${hrefs}
    VAR    @{internal}
    FOR    ${url}    IN    @{links}[internal]
        ${response}=    Http    ${url}    HEAD
        VAR    &{answer}    url=${url}    status=${response}[status]
        Append To List    ${internal}    ${answer}
    END
    ${external}=    Check Links    ${links}[external]    ${LINKS_NOT_REQUESTED}
    Log    Internal links: ${internal}
    Log    External links: ${external}
    VAR    ${LINKS}    ${links}    scope=TEST
    VAR    ${INTERNAL_ANSWERS}    ${internal}    scope=TEST
    VAR    ${EXTERNAL_ANSWERS}    ${external}    scope=TEST

every link to the site itself opens
    Should Not Be Empty    ${INTERNAL_ANSWERS}
    FOR    ${answer}    IN    @{INTERNAL_ANSWERS}
        Should Be Equal As Integers    ${answer}[status]    200
        ...    msg=${answer}[url] answered ${answer}[status].    values=False
    END

every link to another website is answered
    Should Not Be Empty    ${EXTERNAL_ANSWERS}
    FOR    ${answer}    IN    @{EXTERNAL_ANSWERS}
        IF    not ${answer}[requested]
            Log    ${answer}[url] was not requested: it is a known address of a site that refuses automated requests.
        ELSE
            Should Be True    ${answer}[ok]    msg=${answer}[url] ${answer}[problem].
        END
    END

every email link is addressed to "${address}"
    Should Not Be Empty    ${LINKS}[email]
    FOR    ${link}    IN    @{LINKS}[email]
        Should Be Equal    ${link}    mailto:${address}
    END
