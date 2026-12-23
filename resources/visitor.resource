*** Settings ***
Documentation       Who is visiting: the "Given" steps, and what happens at the start and end
...                 of every scenario.
...
...                 Each scenario gets a fresh browser context, so nothing (cache, theme
...                 choice) carries over from one scenario to the next.

Library             Browser    timeout=15s
Library             ../libraries/Recordings.py


*** Variables ***
# All of these can be overridden on the command line: robot --variable BROWSER:firefox tests
${BASE_URL}         https://chedea.eu
${BROWSER}          chromium
${HEADLESS}         true
# Record a video and a Playwright trace of every scenario.
${RECORD}           false


*** Keywords ***
Open the browser
    [Documentation]    Suite setup: one browser for the whole run.
    New Browser    ${BROWSER}    headless=${HEADLESS}

End the visit
    [Documentation]    Test teardown: closes the visit, which is also what saves its video and trace.
    Run Keyword And Ignore Error    Close Context
    ${recording}=    Get Variable Value    ${RECORDING_DIR}    ${EMPTY}
    IF    $recording
        ${slug}=    Slug For    ${TEST NAME}
        ${video}=    Keep Video    ${recording}    ${OUTPUT DIR}/videos/${slug}.webm
        IF    $video
            Log    <video controls preload="none" width="640" src="videos/${slug}.webm"></video>    html=True
        END
    END

a ${device:desktop|phone} visitor
    [Documentation]    Starts a visit on a desktop screen or a phone screen.
    IF    $device == 'phone'
        Start a visit    width=375    height=812
    ELSE
        Start a visit    width=1280    height=800
    END

a visitor who prefers a ${scheme:dark|light} colour scheme
    [Documentation]    Starts a visit from a device set to dark or light mode.
    Start a visit    colour_scheme=${scheme}

a ${device:desktop|phone} visitor on the ${page:home|CV} page
    Run Keyword    a ${device} visitor
    Run Keyword    the visitor opens the ${page} page

the visitor opens the ${page:home|CV} page
    VAR    &{paths}    home=/    CV=/cv/
    Go To    ${BASE_URL}${paths}[${page}]

Start a visit
    [Documentation]    Opens a fresh browser context and an empty page.
    ...    Does nothing if this scenario already has a visit open, so a template
    ...    can repeat its "Given" step for every row.
    [Arguments]    ${width}=1280    ${height}=800    ${colour_scheme}=light
    ${open}=    Get Variable Value    ${VISIT_OPEN}    ${False}
    IF    ${open}    RETURN
    VAR    ${viewport}    ${{ {'width': int($width), 'height': int($height)} }}
    IF    $RECORD.lower() == 'true'
        ${slug}=    Slug For    ${TEST NAME}
        VAR    ${RECORDING_DIR}    ${OUTPUT DIR}/videos/.recording-${slug}    scope=TEST
        VAR    ${video}    ${{ {'dir': $RECORDING_DIR, 'size': $viewport} }}
        New Context
        ...    viewport=${viewport}
        ...    colorScheme=${colour_scheme}
        ...    recordVideo=${video}
        ...    tracing=${OUTPUT DIR}/traces/${slug}.zip
    ELSE
        New Context    viewport=${viewport}    colorScheme=${colour_scheme}
    END
    New Page
    VAR    ${VISIT_OPEN}    ${True}    scope=TEST
