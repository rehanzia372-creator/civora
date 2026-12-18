# Civora test plan

## 1. Approach

| Level | What it covers | Method | Files |
|---|---|---|---|
| Unit | Validation, authentication, services | Black box, equivalence partitions and boundary values; white box branch coverage | `tests/test_validation.py`, `test_auth.py`, `test_services.py` |
| Integration | Data access and schema; routes with services and PostgreSQL | Flask test client against a real PostgreSQL test database | `tests/test_data.py`, `test_routes.py` |
| System | Journeys, layout, theme and password controls | Playwright in Chromium | `tests/e2e/test_browser.py` |
| Architecture | Tier separation and design names | Static analysis of imports | `tests/test_architecture.py` |
| Acceptance | First-time use (NFR04) | Timed task with a person (manual) | Section 5 |

Entry criterion: the code runs and an empty test database exists. Exit criterion:
all automated tests pass; every functional requirement has at least one passing test.
Tests refuse to run unless the database name ends in `_test`.

## 2. Units and input partitions

| Unit | Input | Valid partitions | Invalid partitions | Boundaries | Test IDs |
|---|---|---|---|---|---|
| U1 `validate_complaint` | category | one of the six | unknown, missing | | TC-V01, TC-V02, TC-V07, TC-V08 |
| | location | 1 to 120 characters | blank, missing, over 120 | 1, 120, 121 | TC-V01 to TC-V05, TC-V08 |
| | description | 1 to 1,000 characters | blank, missing, over 1,000 | 1, 1,000, 1,001 | TC-V01 to TC-V04, TC-V06, TC-V08 |
| U1 `validate_status` | status, comment | known status; 0 to 500 | unknown; over 500 | 500, 501 | TC-V09 to TC-V12 |
| U1 `validate_priority` | priority | Low, Medium, High | other, empty | | TC-V13 to TC-V16 |
| U1 `validate_registration` | name, email, password | name 2 to 100; address form; 8 to 72 bytes with letter and digit; matching | short name; bad email; short, no digit, no letter, over 72, mismatch | 8, 72, 73 bytes | TC-V17 to TC-V25 |
| U2 `register_user` | new account | new email | duplicate (any case), invalid | | TC-A01, TC-A02 |
| U2 `authenticate_user` | credentials | correct | wrong, unknown, empty, locked | 5 failures, lock expiry, 10,000 entries | TC-A03 to TC-A08 |
| U2 sessions | session state | signed in | stale session, database down | | TC-A09, TC-A10 |
| U3 `create_complaint` | user, fields | student, valid | other role, invalid | | TC-C01, TC-C02 |
| U3 lists | user | own, assigned | other users' records | none | TC-C03 |
| U3 `search_complaints` | keyword and filters | none, each filter, combined, no match, `%`, `_`, SQL text | unknown values, long keyword, wrong role | keyword 101 | TC-C04 to TC-C16 |
| U3 `get_complaint` | user, number | owner, admin, assigned technician | others, missing | | TC-C17 |
| U4 assignment | priority, technician | valid pair | bad priority, not a technician, huge id, wrong role, missing record | | TC-W01 to TC-W06 |
| U4 `update_status` | status, actor | allowed transitions, repeated In Progress | illegal transition, no technician, wrong actor | | TC-W07 to TC-W13 |
| U4 transactions | forced failure | | failure on history insert | | TC-W14, TC-W15 |
| U5 dashboard | records | none, mixed | | zero | TC-D01, TC-D02 |
| U6 data access and tables | SQL | schema runs twice | constraint, key and connection failures, placeholder passwords | | TC-DB01 to TC-DB11 |
| U7 routes | requests | each role's journey | invalid form input | | TC-R01 to TC-R07 |
| U10 support pages | contact form, inbox, information pages | public pages; visitor and signed-in sender; 1 to 1,000 characters; admin close, reopen, filter | bad name, email, topic or message; sixth message in an hour; wrong role; unknown filter or message; script text; no token | 1,000 and 1,001 characters; 5 messages per hour | TC-SP01 to TC-SP12 |
| U11 profile | profile page, photo, completion score | student and staff profiles; full details give 100; PNG and JPEG photo; photo removal; name change | bad degree, semester, student number or phone; wrong file type; 251 KB photo; no token; photo of another user | 250 KB and 251 KB; semester 1 and 12 | TC-PF01 to TC-PF09 |
| U12 other category | Other with its own text | Other with text of 3 to 60 characters; shown in lists and detail; searchable by category | Other without text; text of 2 and 61 characters; text kept off other categories | 2, 3, 60 and 61 characters | TC-OT01 to TC-OT05 |
| U13 notifications | in-app updates and contact link | complaint received, assigned, in progress, resolved; admin told of new complaint and message; mark all read; contact link prefilled | other users' notifications; page without login; unread count | 0 and 1 unread | TC-NT01 to TC-NT09 |
| U14 account deletion | a student deletes their own account | correct password and tick; removes complaints, history, notices, messages and profile; other students unchanged | wrong password; no tick; administrator or technician; no login; no token | one student with and without complaints | TC-DL01 to TC-DL05 |
| U8 security | requests | | anonymous, wrong role or owner, no CSRF token, script text, oversized body, database down, missing secret | 64 KB | TC-S01 to TC-S20 |
| U9 pages | browser | journey, 360, 768 and 1280 px, theme, password controls, styles load, button labels | | 360 px | TC-E01 to TC-E09, TC-FV01 |
| Architecture | source code | | forbidden imports, missing names or docstrings, style clash | | TC-N01 to TC-N06 |
| Performance | main pages, 50 records | | | 3 seconds | TC-P01 |

## 3. Functional test cases from the first report

| Report 1 case | Requirement | Automated by |
|---|---|---|
| TC01 | FR01 | TC-A02, TC-A03, TC-R02 |
| TC02 | FR02 | TC-C01, TC-C02 |
| TC03 | FR02 | TC-V02, TC-V04 |
| TC04 | FR03 | TC-C03 |
| TC05 | FR04, FR05 | TC-C05, TC-C07 |
| TC06 | FR06 | TC-V14, TC-V15 |
| TC07 | FR07, FR08 | TC-C03, TC-C17, TC-S11 |
| TC08 | FR09, FR10 | TC-W07 (changed: a job must be In Progress before it is Resolved) |
| TC09 | FR09 | TC-W12, TC-S09 |
| TC10 | FR11 | TC-D02 |

## 4. Non-functional requirements

| Requirement | Pass criterion | Tests |
|---|---|---|
| NFR01 | Only salted hashes stored | TC-A01 |
| NFR02 | Unauthorised requests refused with no data | TC-S01 to TC-S14 |
| NFR03 | Bad input rejected or shown safely | TC-V03 to TC-V08, TC-C10, TC-S15, TC-S16 |
| NFR04 | First-time user submits within 2 minutes | Manual, Section 5 |
| NFR05 | No horizontal scrolling from 360 px | TC-E02 to TC-E04 |
| NFR06 | Pages load within 3 seconds | TC-P01 locally; repeat by hand on the live site |
| NFR07 | Neither change remains after a failure | TC-W14, TC-W15 |
| NFR08 | Tiers in separate modules | TC-N01 to TC-N03 |

## 5. Manual checks

Record the date, browser and result. Leave a row blank until the check has been done.

| ID | Check | Date | Result |
|---|---|---|---|
| M01 | A first-time user reports a projector fault, timed, without help (NFR04) | | |
| M02 | Load home, list and dashboard five times each on the live site after it wakes (NFR06) | | |
| M03 | Complete the three-role journey on the live site | | |
| M04 | Open the live site on a phone | | |

## 6. Running the tests

```bash
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/civora_test
pip install -r requirements-dev.txt
python -m playwright install chromium
python -m pytest --cov --cov-report=term-missing
```
