*** Settings ***
Documentation       What the site is expected to say. When the site changes (a new title, a new
...                 menu entry), this is the one file to update.


*** Variables ***
${NAME_ON_SITE}             Nicu CHEDEA
${ROLE}                     Software QA Manager
${EMAIL}                    nicu@chedea.eu
${GITHUB_URL}               https://github.com/nicolae-chedea

# The CV as a PDF: the name the browser saves it under, and the name printed in it.
${CV_FILE_NAME}             Nicolae-Chedea-CV.pdf
${NAME_ON_CV}               Nicolae CHEDEA

# The sidebar menu and contact icons, in the order they appear.
@{MENU}                     About    CV    CV (PDF)    Testing
@{CONTACT_LINKS}            LinkedIn    GitHub    email

@{CV_SECTIONS}              Summary    Experience    Education    Certifications    Volunteering    Languages

# LinkedIn answers every automated request with its own error (HTTP 999), whatever the
# address, so requesting the profile link would prove nothing. A link listed here is not
# requested; it only passes if it is exactly this address.
${LINKEDIN_URL}             https://www.linkedin.com/in/nicu-chedea/
@{LINKS_NOT_REQUESTED}      ${LINKEDIN_URL}
