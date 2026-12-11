# Frontend integration verification — Batch 3

> Batch 4 update: the Node runner described in this historical Batch 3 record
> has been removed. All 13 frontend regression test methods are preserved with
> Python unittest assertions and an embedded V8 runtime (`mini-racer==0.14.1`).
> There is no Node.js test execution dependency. See
> [Batch 4 verification](batch4-verification.md) for current formatting,
> authorization, diagram and focused-test evidence. The Batch 3 full-suite log
> and its 395-test result are preserved separately.

Developer: Codex, for Jesse. December 11, 2026.

Starting checkpoint: branch `fix/system-finalization`, HEAD `02d4155`, clean tree.
This batch preserves Member 3's design and the existing scoring, authorization,
benchmark eligibility, database schema, and pipeline rules.

## Integration changes

- Results use the existing `errors` array and `expected_char`, `actual_char`,
  `error_count` fields. Pipeline diagnostics use `records_in`, `records_out`,
  `status`, `error_count`, `runtime_ms`, and the safe stage `message`.
- Benchmark list/detail serializers expose `benchmark_key` and
  `benchmark_revision`. The training library displays both without edit actions.
  Existing benchmark mutation protection remains enforced by the service.
- Roster entries contain only `student_id`, `full_name`, and `is_demo`.
  Demo labels also appear in history, results, statistics and rankings.
- Class, roster, and passage selectors/tables load every backend page through
  `api.js::listAll()` using `per_page=100`. Lists are replaced atomically and
  IDs are deduplicated. Empty intermediate pages produce a refresh message.
  Progress and classroom attempt history retain their existing paged controls.
- Request generation counters prevent stale progress, ranking, statistics,
  roster and classroom history responses from overwriting newer selections.
  Loading/error states clear earlier metrics and charts rather than claiming
  unavailable values are zero. A measured zero is still displayed as zero.
- Homepage keyboard customization loads through a real module script, handles
  an already-loaded model, and preserves reduced-motion handling and branding.
- Typing stops capturing characters at the server target length. Backspaces,
  corrections, contiguous sequence numbers and timestamps remain intact.
  Invalid recovered overflow events require cancellation rather than silently
  submitting a truncated event stream. Backend validation is unchanged.
- JSON and CSV use same-origin session cookies. Writes keep CSRF protection;
  expired tokens clear the cached token and ask for an explicit retry. No write
  is automatically replayed. Expired authentication offers a sign-in link.
- Charts have metric/unit descriptions; table headers have column scope. The
  dictionary has a dialog label and the backend's 1–64 ASCII letter input limit.
  Small-screen panels and pipeline rows receive narrowly scoped overflow fixes.

## Verification boundaries

`tests/test_frontend_integration.py` runs actual ES modules with Node's VM and a
small DOM double, orchestrated by Python unittest. It checks syntax, pagination
consumers, canonical fields, stale responses, CSRF/session/network failures,
unavailable values, accessible chart errors, keyboard initialization, target
limits, backspaces and invalid event recovery. These are not browser tests.

`tests/test_frontend_workflows.py` uses isolated in-memory SQLite data, existing
fictional sample accounts and 120 historical fixtures processed through the real
pipeline. It exercises registration, login/logout, enrollment, page responses,
practice/ranked submission, errors, six stage diagnostics, progress, three PNG
responses, roster/statistics, leaderboard, complete CSV responses, passage
creation/editing/deletion/archiving and anonymous private-resource denial.
Only deterministic server receipt times are mocked for submission. Dictionary
provider access is a clearly identified local test double.

Actual browser execution was attempted but blocked: browser inventory reported
"The browser access host is unavailable" and native Chrome selection reported
"Computer Use was not approved to use Google Chrome". No browser screenshots,
visual results, mobile rendering, browser chart loading or browser downloads are
claimed. PostgreSQL runtime and production deployment were not exercised.

The full suite is run once after the integration changes; its actual output and
exit code are saved in [test-results.txt](test-results.txt). All test databases
are disposable; no populated development or production database is used.

### Recorded automated results

All commands below used `.venv\Scripts\python.exe -B`, with process-scoped
`PYTHON_DOTENV_DISABLED=1`, `APP_ENV=development`,
`DATABASE_URL=sqlite:///:memory:`, a test-only secret, and UTF-8 output.

| Command arguments | Actual final result |
| --- | --- |
| `-m unittest tests.test_frontend_integration tests.test_app tests.test_auth tests.test_security -v` | 36 passed, 0 failures/errors, exit 0 |
| `-m unittest tests.test_frontend_workflows -v` | 5 passed, 0 failures/errors, exit 0 |
| `-m unittest discover -s tests -v` | 395 passed, 0 failures/errors, 311.397 seconds, exit 0; full suite executed once |
| `-m unittest tests.test_frontend_integration -v` | Final recovery-guard recheck: 13 passed, 0 failures/errors, exit 0 |

There are 18 new tests, bringing the inventory from 377 to 395. Focused final
verification covers 41 distinct tests; repeated checks are not added to that
inventory. JavaScript syntax and functional checks are included in unittest.
Two direct diagnostic commands also passed:
`node --experimental-vm-modules tests/frontend_checks.mjs recovery` and the
same command with `typing`. Node warns that VM Modules is experimental; this
test-only API is not used by the application.

Earlier focused development runs failed on an empty-page pagination edge case
and fixture assertions (asset URL, message matching, 204 responses, the `errors`
array, and demo-history ordering). Those were corrected before final checks.
The disposable server's initial fixture attempt also rejected an undersized
passage; its content was corrected without changing the database constraint.
The final event-recovery cancellation guard was checked separately while the
single full run was completing. No unresolved test failure remains.

The saved full-suite output is preserved apart from trailing spaces removed for
Git whitespace checks. Before/after development DB SHA-256:
`B68EFA9D3351AFAC45DDB50516D2A7E78599E613825C413529DD1157658ECACA`.
Size remained 2,736,128 bytes; last-write UTC remained
`2026-12-11 11:18:02`. Integrity checks here are file checks, not writes or seeds
against the development database.

## Exact manual browser procedure

1. From `C:\typetrack-cs27`, start the disposable app in a terminal:

   ```powershell
   .\.venv\Scripts\python.exe -B -m tests.browser_fixture
   ```

   This helper overrides app settings only while constructing the app, disables
   dotenv loading, asserts SQLite `:memory:` before any table/fixture operation,
   and binds only `127.0.0.1:8765`. It never opens an existing database. Its
   fictional password below applies only to this disposable fixture. It prints
   the first classroom's join code. Ctrl+C discards all fixture data. No global
   environment variable or `.env` edit is necessary.

2. Open a new private/incognito browser window at `http://127.0.0.1:8765/`.
   Confirm the original homepage/3D keyboard appears. In DevTools Network,
   verify `/typetrack-assets/js/main.js` and `keyboard.js` load as modules with
   no syntax errors. The model viewer requires its existing external CDN; note
   any network restriction separately. Test reduced-motion if available.

3. Register `Manual Fixture Student`, `manual.fixture@example.com`, password
   `BrowserFixturePassword123!`. Sign in and enroll using the printed code.
   Confirm empty history, total attempts 0, unavailable score metrics shown as
   dashes, and valid empty charts. Sign out.

4. Sign in as `seed.student01@example.com` with
   `BrowserFixturePassword123!`. Confirm historical metrics and demo labels.
   My classes must include **Browser Class 24** (beyond the old first 20).

5. Open Training arena. Select practice, beginner, **Browser Passage 24**, a
   class, and 30 seconds. This passage is beyond the old first page. Start,
   type several physical keys including a mistake and backspace, and wait for
   automatic deadline submission. Do not paste. Confirm stored results have
   numeric scores and character error cells instead of blank fields. Follow
   diagnostics and confirm all six real stages, status, counts and runtime.

6. Start a ranked beginner attempt for Typing Class 01. Confirm the duration
   is fixed at 60 seconds and no arbitrary passage can be selected. Type at
   least 20 accurate physical keys, wait for deadline submission, then inspect
   eligibility and the class leaderboard's benchmark key/revision. Scores must
   come from the stored response, not a browser estimate.

7. Open Performance. Apply mode, difficulty and UTC date filters, then quickly
   change filters twice. Confirm metrics, history and all three PNG charts
   correspond to the last selection. Check image requests return `image/png`
   with `Cache-Control: no-store`. Read alt text/descriptions via accessibility
   tools. Use an empty date range to check empty states. Inspect previous/next
   behavior when enough attempts exist; isolated tests cover page boundaries.

8. Open Rankings and Dictionary. Change class/difficulty, check demo names,
   benchmark metadata and no-eligible-results messaging. Look up `typing`:
   this fixture intentionally returns a labeled local definition, not a live
   external-provider result. Test an invalid word and close the dialog with
   its labeled close button/Escape. Sign out.

9. Sign in as `seed.instructor01@example.com` with the same fixture password.
   Confirm dashboard student counts, attempt-weighted means and population
   variances match the `/statistics` response in DevTools. Select an empty
   Browser Class to confirm unavailable metrics are dashes, not invented zeros.

10. In Class management, create `Manual Browser Class`, section `TEST`.
    Confirm it appears with a join code. Select Typing Class 01. Its roster
    must include **Browser Demo 24 [Demo]**. Select **Browser Class 24** in the
    class selector to verify all class pages were consumed. Return to Typing
    Class 01; filter attempts by student/difficulty and check leaderboard.
    Click Export CSV. Confirm an actual `class-<id>-report.csv` browser download,
    header fields, Unicode/escaping, filtered data and rows beyond the current
    history page. Use DevTools to verify private caching and error responses.

11. In Training library, find **Browser Passage 24**, create a new valid
    20–2000 character printable-ASCII passage, edit it and delete it while
    unused. Archive Browser Passage 24 after the practice attempt in step 5;
    verify it disappears from active student selection but stored results
    remain. Confirm benchmarks show their keys/revisions and read-only status.

12. Check session expiry by deleting only this disposable site's session
    cookie through DevTools, then applying a filter or exporting CSV. Confirm
    an understandable sign-in message and private JSON/PNG/CSV denial. On
    initial protected-page navigation an expired session redirects to login.
    After signing back in, inspect a write request's `X-CSRFToken`; remove it
    once using DevTools and verify 400 plus no automatic replay. Use a normal
    fresh-token request to recover. Never do these checks on development or
    production data.

13. At 375px width and desktop width, check Menu/Escape, focus, form labels,
    chart descriptions, table scrolling and pipeline counts. Keyboard through
    controls and ensure no clipped action buttons. Attempt instructor page
    navigation as the student: the role guard should redirect; private API
    authorization must still reject direct unauthorized requests. Sign out,
    close the private window and stop the fixture server with Ctrl+C.

Record actual observations and any failing browser step before defense. These
steps remain pending until a permitted browser session executes them.


## Batch 5 — leaderboard request race and evidence page (December 12)

The original hosted instructor failure remains unreproduced. A separate confirmed
frontend defect was reproduced with actual modules: a superseded class ranking
request could dispatch a global authentication event after the new class loaded.
Current-request guards now suppress only stale global notifications; current
401 authentication_required still notifies, and other errors retain their codes.
Python MiniRacer/Flask integration verifies same-session statistics, CSV and
populated eligible rankings plus switching to an empty owned classroom. This uses
a DOM double, not a browser. No new screenshots or production access occurred.
See batch5-verification.md and batch5-test-results.txt for exact evidence.

Remaining changed-function browser checks, after Jake's design integration:

1. Start `.\.venv\Scripts\python.exe -B -m tests.browser_fixture` and open
   http://127.0.0.1:8765/ in a private window. This fixture provisions only an
   in-memory DB. Use the fictional instructor identifier and fixture-only password
   documented in tests/browser_fixture.py, never production credentials.
2. Select Typing Class 01 and beginner difficulty. Inspect the same-origin GET
   `/api/classes/<selected-id>/leaderboard?difficulty=beginner`, its 200 JSON,
   matching benchmark metadata and eligible demo rows. Compare statistics and
   CSV in the same session. Try other difficulties and a valid empty Browser
   Class; confirm a specific empty state, correct selected class and difficulty.
3. Throttle requests in DevTools, rapidly switch class/difficulty, and confirm
   late responses do not replace newer rankings or trigger stale global sign-in
   messages. Controlled 400/403/404/409/503 responses must retain their own error
   meaning; only current 401 authentication_required should request sign-in.
   Deleting this disposable site's cookie should cause that genuine 401 behavior.
4. Visit `/compare`: inspect the ten evidence rows and four pending slots at
   desktop/phone sizes, keyboard navigation and safe readable text. Do not claim
   screenshot completion or capture it during Batch 5. Baseline source must not
   be reachable under /ai-slop/ or public assets. Stop the fixture with Ctrl+C.

No Python-driven real browser package was available; these manual steps remain
pending. Preserve the prior Batch 3/4/browser observations above as dated evidence.
