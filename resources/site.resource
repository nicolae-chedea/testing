*** Settings ***
Documentation       What the visitor does and sees: the "When" and "Then" steps.
...
...                 Steps are written from the visitor's point of view. The selectors and the
...                 JavaScript needed to check them stay in this file, out of the scenarios.

Library             Browser    timeout=15s
Library             Collections
Library             String
Library             ../libraries/Links.py
Library             ../libraries/SiteChecks.py
Library             ../libraries/CvPdf.py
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

# ---------- More steps: CV, privacy, link previews, appearance, retired pages ----------

the visitor follows the "${label}" link in the sidebar
    Click    aside nav >> text="${label}"

the visitor asks for the address "${path}"
    ${status}=    Go To    ${BASE_URL}${path}
    VAR    ${ANSWER_STATUS}    ${status}    scope=TEST

the site answers "page not found"
    Should Be Equal As Integers    ${ANSWER_STATUS}    404

the page title is "${title}"
    Get Title    ==    ${title}

the ${network:LinkedIn|GitHub|email} contact link points to "${url}"
    VAR    &{icons}    LinkedIn=linkedin    GitHub=github    email=envelope
    Get Attribute    aside ul.social a.sc-${icons}[${network}]    href    ==    ${url}

the CV page is shown
    Get Url    matches    /cv/(#cv)?$
    Get Text    article.single h1    ==    CV

the first role is "${title}" at "${employer}"
    Get Text    .cv h3 >> nth=0    ==    ${title}
    Get Text    .cv h3:first-of-type + p.cv-meta    contains    ${employer}

the first role runs from "${start}" to "${end}"
    Get Text    .cv h3:first-of-type + p.cv-meta .cv-dates    ==    ${start} – ${end}

every role has a date range
    ${roles}=    The roles on the CV page
    Should Not Be Empty    ${roles}
    FOR    ${role}    IN    @{roles}
        Should Match Regexp    ${role}[dates]    ^.*\\d{4} – (.*\\d{4}|Present)$
        ...    msg=The role "${role}[title]" has no date range: "${role}[dates]"
    END

the visitor downloads the CV as a PDF
    ${slug}=    Slug For    ${TEST NAME}
    ${waiting}=    Promise To Wait For Download    saveAs=${OUTPUT DIR}/downloads/${slug}.pdf
    Click    .cv a.cv-download
    ${download}=    Wait For    ${waiting}
    VAR    ${DOWNLOAD}    ${download}    scope=TEST

the downloaded file is called "${name}"
    Should Be Equal    ${DOWNLOAD}[suggestedFilename]    ${name}

the downloaded file is a PDF about "${name}"
    ${pages}=    Pdf Page Count    ${DOWNLOAD}[saveAs]
    Should Be True    ${pages} >= 1
    ${text}=    Read Pdf Text    ${DOWNLOAD}[saveAs]
    Text Should Mention    ${text}    ${name}

the PDF lists every role and date range shown on the page
    ${roles}=    The roles on the CV page
    Should Not Be Empty    ${roles}
    ${text}=    Read Pdf Text    ${DOWNLOAD}[saveAs]
    FOR    ${role}    IN    @{roles}
        Text Should List Role    ${text}    ${role}[title]    ${role}[dates]
    END

The roles on the CV page
    [Documentation]    Every entry of the CV (jobs, degrees, volunteering) with its date range.
    ${roles}=    Evaluate JavaScript    ${None}
    ...    () => [...document.querySelectorAll('.cv h3')].map(heading => {
    ...        const meta = heading.nextElementSibling;
    ...        const dates = meta ? meta.querySelector('.cv-dates') : null;
    ...        return {title: heading.textContent.trim(), dates: dates ? dates.textContent.trim() : ''};
    ...    })
    RETURN    ${roles}

every file the page loaded came from the site itself
    ${urls}=    The files the page loaded
    Should Not Be Empty    ${urls}
    Every Url Should Belong To    ${BASE_URL}    ${urls}

the text is set in "${font}"
    ${family}=    Get Style    body    font-family
    Should Start With    ${family.strip('"\'')}    ${font}
    ${loaded}=    Evaluate JavaScript    ${None}
    ...    async () => {
    ...        await document.fonts.ready;
    ...        return [...document.fonts].filter(face => face.status === 'loaded').map(face => face.family.replace(/["']/g, ''));
    ...    }
    Should Contain    ${loaded}    ${font}

the text font files came from the site's own fonts folder
    ${urls}=    The files the page loaded
    ${fonts}=    Evaluate    [url for url in $urls if 'source-sans-pro' in url]
    Should Not Be Empty    ${fonts}
    FOR    ${url}    IN    @{fonts}
        Should Start With    ${url}    ${BASE_URL}/fonts/
    END

The files the page loaded
    [Documentation]    The address of every stylesheet, script, picture and font the page fetched.
    ${urls}=    Evaluate JavaScript    ${None}
    ...    async () => {
    ...        await document.fonts.ready;
    ...        return performance.getEntriesByType('resource').map(entry => entry.name);
    ...    }
    RETURN    ${urls}

the link preview title is "${title}"
    Get Attribute    meta[property="og:title"]    content    ==    ${title}

the link preview address is the page's own address
    ${address}=    Get Url
    Get Attribute    meta[property="og:url"]    content    ==    ${address}

the link preview has a description
    ${description}=    Get Attribute    meta[property="og:description"]    content
    Should Be True    len($description) >= 50    msg=The description is too short: "${description}"

the link preview picture loads
    ${picture}=    Evaluate JavaScript    ${None}
    ...    async () => {
    ...        const address = document.querySelector('meta[property="og:image"]').content;
    ...        const picture = new Image();
    ...        picture.src = address;
    ...        await picture.decode();
    ...        return {address, width: picture.naturalWidth, height: picture.naturalHeight};
    ...    }
    VAR    ${PREVIEW_PICTURE}    ${picture}    scope=TEST

the link preview picture is ${width} pixels wide and ${height} pixels high
    Should Be Equal As Integers    ${PREVIEW_PICTURE}[width]    ${width}
    Should Be Equal As Integers    ${PREVIEW_PICTURE}[height]    ${height}

the page background is ${shade:dark|light}
    ${colour}=    Get Style    body    background-color
    IF    $shade == 'dark'
        Colour Should Be Dark    ${colour}
    ELSE
        Colour Should Be Light    ${colour}
    END

the sidebar takes a quarter of the screen width
    ${screen}=    Get Viewport Size    width
    ${sidebar}=    Get BoundingBox    aside    width
    Should Be Equal As Numbers    ${sidebar}    ${screen / 4}    precision=0

the sidebar spans the full screen width
    ${screen}=    Get Viewport Size    width
    ${sidebar}=    Get BoundingBox    aside    width
    Should Be Equal As Numbers    ${sidebar}    ${screen}    precision=0

the content starts below the sidebar
    ${sidebar}=    Get BoundingBox    aside
    ${content}=    Get BoundingBox    main    y
    Should Be True    ${content} >= ${sidebar}[y] + ${sidebar}[height] - 1

each date sits under its employer line
    ${rows}=    Evaluate JavaScript    ${None}
    ...    () => [...document.querySelectorAll('.cv .cv-meta')].map(row => {
    ...        const date = row.querySelector('.cv-dates').getBoundingClientRect();
    ...        const line = row.getBoundingClientRect();
    ...        return {left: date.left - line.left, top: date.top - line.top};
    ...    })
    Should Not Be Empty    ${rows}
    FOR    ${row}    IN    @{rows}
        Should Be True    ${row}[top] > 10    msg=A date is on the same line as its employer
        Should Be True    ${row}[left] < 2    msg=A date is not aligned with its employer line
    END
