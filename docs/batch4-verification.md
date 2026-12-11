# Batch 4 verification

Developer: Codex, for Jesse. December 11, 2026. Starting branch
`fix/system-finalization`, HEAD `ba5aabe`, clean working tree.

## Reference and scope

Read the official local instructor PDF, including Sections 1, 4, 5, 6, 7, 9, 11,
13 and 16 (PDF pages 1–7, 14, 16–18, 22–24). A temporary downloaded pypdf wheel
provided extraction, then was discarded; pypdf was not installed into the
project. No instructor sample content, fabricated production evidence or
historical screenshots were copied. This batch implements local requirements;
deployment/browser verification remains separate.

## Presentation and chart changes

`format.js` formats only the display: WPM 1 decimal, accuracy/variance 2 decimals,
counts as integers, signed WPM change and normalized negative zero. Null,
missing, nonnumeric and nonfinite values show unavailable markers rather than
invented zeros. Dashboards, results, histories, rankings, podiums and student
statistics share the helpers. Intermediate calculations, stored values, Numeric
precision, analytics responses and CSV score semantics are unchanged.

Models default timestamps to UTC. Existing `services/attempt_service.py::utc_string`
reattaches UTC to SQLite's naive UTC datetimes and converts aware values to UTC;
it does not treat them as Manila wall time. New passage/run metadata reuses that
convention. Browser `dateTime()` requires an explicit offset, validates calendar
dates and uses `Intl.DateTimeFormat` with `Asia/Manila`. Ambiguous timezone-less
values show unavailable rather than being guessed. UI dates explicitly say
PHT (UTC+08:00). Stored timestamps and UTC date-filter boundaries are unchanged.

Eligibility shows Eligible, Ineligible or Not ranked (practice). No eligibility
reason is currently stored in TypingAttempt; the formatter preserves one if a
future authorized response provides it. It does not invent a reason. Character
errors are actual printable-ASCII substitution pairs from `pipeline/clean.py`;
there are no missing/extra-character sentinels. Space is named; tabs/newlines,
controls and invisible characters have clear labels if encountered. Null means
unavailable; an empty string is not mislabeled as a missing/extra character.
Rendering continues through textContent/text nodes, never untrusted innerHTML.

Charts retain the same filtered, chronological latest-1000-attempt series and
actual incorrect-keystroke counts. Agg figures now have a dark high-contrast
palette, clear legends, 1/2/integer tick formatting, PHT date labels and a
1120×630 PNG canvas. Values are not rounded before plotting. Private caching,
render lock, figure cleanup, filters and empty/error behavior remain. All three
synthetic-data PNG previews were inspected directly for label clipping/overlap;
these are generated chart previews, not browser or historical screenshots.

Custom passage queries order the entire result set by created_at descending,
then ID descending, before database pagination. Existing created_at/updated_at
columns are exposed as additive UTC metadata and shown in the owned-passage
table. Benchmark ordering/protection remains unchanged. Lists have bounded
scroll areas and sticky headers; existing page controls/filters remain. Cards
and pipeline rows wrap instead of overflowing. Visual phone verification is
still pending.

## Instructor leaderboard investigation

The reported browser failure was **not reproduced locally**. Do not describe the
message change below as a fix for an established server/session defect.

| Trace point | Verified current code/evidence |
| --- | --- |
| Frontend | main.js::classManagement() → rank() → q(classPath(id, 'leaderboard'), {difficulty}) |
| Request | GET `/api/classes/<id>/leaderboard?difficulty=beginner`; request() uses credentials=same-origin; GET does not need a CSRF token |
| Route | routes/class_analytics.py::leaderboard, registered by app.py::create_app |
| Access | login_required → authorize_class → require_class_access → owner or enrolled student; instructor ownership still enforced |
| Same session | Disposable owner login → statistics 200 → buffered CSV 200 → leaderboard 200, with one eligible demo result (54.37 WPM, 96.12 accuracy) |
| Exclusions | Ineligible, unfinished and other-class attempts excluded from that populated response |
| Anonymous | 401 authentication_required |
| Other owner/nonmember | 404 class_not_found, preserving resource concealment |
| Empty | 200 with benchmark metadata and leaderboard=[] |
| Other errors | Existing benchmark 404/409, invalid query 400 and database 503 remain controlled JSON errors; regressions cover these conventions |

`get_class_leaderboard()` still restricts class ID, completed ranked status,
rank_eligible, 60-second duration and elapsed time, accuracy floor, difficulty,
active benchmark key/revision and current scoring version. It selects one best
result per student and applies deterministic tie ordering. It does not join
unrelated classrooms or combine benchmark revisions.

Only authentication_required triggers the sign-in event. Forbidden, missing
class/benchmark, empty and server-failure results are not relabeled as expired
sessions. The former categorical "Your session expired" text is now neutral:
"Sign in to continue. Authentication is required." The global connection label
likewise says SIGN-IN REQUIRED. No role check or authorization boundary was
relaxed. CSRF and manual-only write retry behavior remain.

The actual failing browser request's status/code, deployed commit, cookie
delivery and runtime logs were unavailable. A stale deployment, browser
session, different class or server configuration is a hypothesis, not a finding.
Production was not accessed to investigate it. Follow the limited manual steps
below to collect the missing evidence without sharing cookies or tokens.

## Classroom/passage relationship

- `classes.instructor_id` identifies the class owner; class_memberships records
  enrolled students. Creating a class and enrolling a student remain separate.
- `practice_texts.created_by` identifies its author. Active passages form a
  shared authenticated catalog. Only the author can modify/delete a custom
  passage; referenced texts archive. Inactive text visibility remains protected.
- A practice attempt can choose an active passage of its difficulty and attach
  an optional class only after membership authorization. Ranked attempts require
  an enrolled class, server-selected benchmark and fixed duration. Attempts
  retain immutable text/difficulty/benchmark/scoring snapshots.
- Class reports query class-associated completed attempts. Current roster and
  historical contributors have the existing documented statistical treatment.
  Leaderboard access is owner/member; reports/statistics/history are owner-only.
- There is no classroom-passage assignment table or scheduling feature. No
  confirmed defect requires one; adding it would expand the product into an
  assignment workflow. No model, migration, scoring or authorization service
  change was made. A regression confirms shared catalog access while rejecting
  attempts attached to an unauthorized class.

## Architecture and pipeline requirement checklist

| Requirement | Implemented evidence | Remaining verification |
| --- | --- | --- |
| Live architecture route and repo HTML | /architecture serves docs/architecture.html directly; public navigation retained | Deployed version/URL access unverified |
| System name, summary, four-status/color legend | Canonical standalone HTML | Browser visual review |
| Users → hosting → frontend → Python backend → data → external layers | Actual paths, nine tables, session/CSRF/JSON/SQL/HTTPS connectors | Production runtime unverified |
| Build/deploy flow and reported URL | Local → GitHub → reported Render → typetrack-cs27.onrender.com | Access, production commit, environment and persistence unverified |
| Six-stage processing | Acquire → Validate → Clean → Process → Store → Serve; no ML stage | Deployed execution unverified |
| Runtime workflows | Three numbered flows: student, instructor, dictionary failure/cache | Browser execution pending |
| Phone and light/dark modes | Responsive CSS, prefers-color-scheme and mode button in standalone HTML | Actual viewport/theme inspection pending |
| README/docs Mermaid | Identical diagrams, tested for equality; real failure/skip/rollback paths | Mermaid renderer visual check pending |
| Pipeline / Diagnostics page | Existing /pipeline route; HTML/CSS flow plus stored last-run results | Deployed/browser rendering pending |
| Actual outcomes and permissions | Safe UTC run timestamps/errors and stage ordinal added to serializer; original scope preserved | No fabricated outcomes; no per-stage timestamps invented |

The page shows actual ID/status/origin, ordered stage status/input/output/errors,
runtime in milliseconds, run start/finish in PHT and safe error information.
Missing logs are not synthesized as done. Errors stop the runner; later stages
are stored as skipped. Invalid streams fail entirely; Store rolls back on
failure. A Serve failure may occur after Store committed. Dictionary lookup and
chart/report reads are separate consumers rather than extra scoring stages.

Render/PostgreSQL status is intentionally cautious. The supplied URL is reported
by the team. Member 3 reports configuring only SECRET_KEY and DEMO_PASSWORD.
config.py defaults to development/SQLite without APP_ENV/DATABASE_URL, so a
development-mode SQLite deployment is plausible but unverified. No dashboard,
deployment setting or production database was accessed/modified. No PostgreSQL
runtime compatibility or durable production data is claimed.

## Test runner compliance and results

The former tests/frontend_checks.mjs invoked Node's VM/assert modules from
Python subprocess wrappers and was an actual Node test dependency, contrary to
the PDF. It is removed. All 13 existing frontend test methods are preserved,
with Python unittest assertions. tests/frontend_runtime.py loads actual browser
module bodies through a narrow named-import adapter and embedded V8;
tests/frontend_dom.js supplies only DOM/fetch/timer doubles, not a test runner
or assertions. Module parsing, pagination, auth/CSRF/no write replay, field
contracts, stale responses, all-page consumers, chart errors, keyboard loading,
target limits/backspaces and invalid recovery coverage remain. No Node command
was run for Batch 4 tests. No Node migration is deferred to Batch 5.

One essential test-only package was installed and pinned in requirements.txt:
`mini-racer==0.14.1`. It lets Python unittest evaluate the real frontend logic,
including Intl, rather than silently dropping coverage. It is not imported by
the application and does not replace Python backend processing. Package details:
[official MiniRacer documentation](https://bpcreech.com/PyMiniRacer/).
`python -m pip check` passed. The temporary PDF extractor was not installed.

All unittest commands used `.venv\Scripts\python.exe -B`, process-scoped
PYTHON_DOTENV_DISABLED=1, APP_ENV=development, DATABASE_URL=sqlite:///:memory:,
a test-only secret and UTF-8 output. No .env was read or changed.

| Exact command arguments after the Python prefix | Result |
| --- | --- |
| `-m unittest tests.test_frontend_integration -v` | 13 passed, exit 0, 1.366s after runner migration |
| `-m unittest tests.test_batch4 tests.test_frontend_integration tests.test_frontend_workflows tests.test_charts tests.test_class_analytics tests.test_practice_text tests.test_pipeline tests.test_app -v` | 118 passed, no failures/errors/skips, exit 0, 75.851s |
| `-m unittest tests.test_charts.TestStudentCharts.test_dark_presentation_keeps_unrounded_data_and_pht_ticks tests.test_batch4.TestBatch4Contracts.test_documentation_pipeline_flowcharts_match -v` | 2 additional tests passed, no failures/errors, exit 0, 1.303s |
| `-m unittest tests.test_batch4.TestPresentation tests.test_frontend_integration.TestFrontendJavaScript -v` | Final Unicode/presentation/module recheck: 19 passed, no failures/errors, exit 0, 0.650s |
| `-m unittest tests.test_charts.TestStudentCharts.test_dark_presentation_keeps_unrounded_data_and_pht_ticks -v` | Explicit Asia/Manila ZoneInfo chart recheck: 1 passed, no failures/errors, exit 0 |

That is **120 distinct focused tests**: the migrated 13 and final 19 overlap the
118-module run. There are 17 new tests. A collection-only command confirmed the
full inventory is 412 without running them:
`.venv\Scripts\python.exe -B -c "import unittest; print('Collected test inventory:', unittest.TestLoader().discover('tests').countTestCases())"`
(exit 0).
The entire suite was not run. The prior Batch 3 result remains 395 passed and
docs/test-results.txt is unchanged. Actual focused output is stored separately
in docs/batch4-test-results.txt; the two final tests are recorded above.

## Files changed and purpose

| File | Purpose |
| --- | --- |
| README.md | Current architecture overview, identical pipeline diagram, reported deployment boundaries and focused-test links |
| docs/architecture.html (new) | Canonical standalone architecture page, served at /architecture |
| docs/pipeline.md | Actual six-stage flow, failure handling and safe metadata contract |
| docs/frontend-verification.md | Preserve Batch 3 record while identifying the completed Node migration |
| docs/batch4-verification.md (new) | Consolidated implementation, findings, evidence and manual checks |
| docs/batch4-test-results.txt (new) | Actual focused output, separate from the prior full regression artifact |
| requirements.txt | Pin the essential Python test-only mini-racer dependency |
| services/chart_service.py | Dark chart styling, readable PHT ticks/legend and display precision; unchanged series |
| services/pipeline_service.py | Add existing safe run timestamps/errors and stage ordinal to JSON |
| services/text_service.py | Add existing UTC passage dates and globally deterministic newest-first sorting |
| typetrack_ui/__init__.py | Serve one architecture source rather than maintaining two live copies |
| typetrack_ui/static/js/format.js (new) | Shared numeric/date/eligibility/character display helpers |
| typetrack_ui/static/js/pipeline.js (new) | Render actual authorized stored runs, ordered stages and error/empty states |
| typetrack_ui/static/js/dom.js | Apply formatters to shared cards/tables; neutral authentication-required message |
| typetrack_ui/static/js/main.js | Connect formatters/pipeline module, passage dates and sign-in-required status |
| typetrack_ui/static/css/style.css | Targeted card/list/pipeline responsiveness and scrolling |
| typetrack_ui/templates/tt/base.html | Accessible Pipeline / Diagnostics navigation label |
| typetrack_ui/templates/tt/pipeline.html | Six-stage HTML/CSS flow, explanations and stored-run metadata targets |
| tests/frontend_checks.mjs (removed) | Remove the prohibited Node VM/assert runner after equivalent migration |
| tests/frontend_runtime.py (new) | Python embedded-V8 loader for actual frontend modules |
| tests/frontend_dom.js (new) | Browser-surface doubles only; no assertions or Node runner |
| tests/test_frontend_integration.py | Preserve all 13 cases, moving their assertions/orchestration to Python |
| tests/test_batch4.py (new) | Formatting, dates, safe characters, leaderboard, sorting, relationship and diagram regressions |
| tests/test_charts.py | Expected PNG dimensions and unrounded-data/theme/timezone regression |
| tests/test_pipeline.py | Retain exact safe-field/privacy assertions with additive metadata |

No model, migration, scoring/ranking, pipeline execution, reporting, populated
database or deployment configuration file is changed. The previous architecture
template is retained as original member work; /architecture now serves the
canonical repository HTML directly.

Development failures were corrected: the first V8 harness version collided with
the runtime's existing timer binding, and the initial standalone-file assertion
needed CRLF normalization on Windows. They were harness/assertion problems;
final focused checks have no unresolved failures. Existing chart size assertions
were updated to the intentionally larger PNG dimensions.

## Integrity, evidence and remaining manual checks

Before/after development database SHA-256:
`B68EFA9D3351AFAC45DDB50516D2A7E78599E613825C413529DD1157658ECACA`.
Size remains 2,736,128 bytes. Database operations in tests use disposable
in-memory databases only. No existing DB was seeded/reset/migrated. The prior
full-regression artifact is unchanged. No commit, push, branch change, deployment
or production request was performed; no screenshot is fabricated.

Use `.\.venv\Scripts\python.exe -B -m tests.browser_fixture` and a private browser
at `http://127.0.0.1:8765/` for the following changed-functionality checks only.
Fixture credentials and general workflow setup remain in
[frontend-verification.md](frontend-verification.md); they are fictional and
apply only to this disposable app.

1. Student dashboard/results/progress/rankings and instructor statistics: check
   1-decimal WPM, 2-decimal accuracy/variance, integer counts, signed change,
   zero versus unavailable, PHT dates, eligibility labels, visible spaces and
   safe literal character strings. Check cards at desktop and 375px width.
2. Confirm the three charts have readable labels, PHT ticks, contrast and no
   clipping; filters/data/empty states should still agree with attempt history.
3. Training library: create two custom passages; newest should appear first
   across pages, with creation/update dates. Edit, then verify the updated
   timestamp changes without reordering by update time. Verify benchmarks are
   read-only and referenced passage deletion still archives.
4. In one instructor session, load statistics, CSV and class leaderboard.
   If sign-in appears unexpectedly, capture only request method/path/query,
   HTTP status and safe JSON code/message in DevTools Network. Do not copy
   Cookie/Set-Cookie/CSRF values or real user rows. Compare against the local
   successful same-session regression and the actual deployed commit before
   attributing it to expiration. Try an empty class/difficulty and cross-class
   access separately; do not conflate 200 empty, 401, 404 and server failure.
5. /pipeline: check static six-stage flow, stored last-run ID/status/times,
   stage order/counts/runtime, failed/skipped or empty state, and narrow layout.
   No test data should be presented as a real production run.
6. /architecture and the independently opened docs/architecture.html: check
   links, keyboard focus, both color modes, all layers/workflows, phone reflow
   and explicit unverified production labels. Preview the identical Mermaid
   diagrams in a supported renderer. Browser/deployed rendering remains pending.

Production access/commit/database/persistence/sample counts, real browser/mobile
behavior, live provider verification and genuine AI Slop provenance/comparison
remain unresolved verification/academic items. No data/schema/security defect
was confirmed that warrants a migration or relaxed permissions in this batch.

## Final Git evidence (unstaged)

`git diff --stat` (tracked files only; new files are listed below):

```text
 README.md                               |  98 ++++++++++++++------
 docs/frontend-verification.md           |   8 ++
 docs/pipeline.md                        |  50 +++++++++--
 requirements.txt                        |   1 +
 services/chart_service.py               |  46 +++++++---
 services/pipeline_service.py            |   7 ++
 services/text_service.py                |  10 ++-
 tests/frontend_checks.mjs               | 102 ---------------------
 tests/test_charts.py                    |  31 ++++++-
 tests/test_frontend_integration.py      | 152 +++++++++++++++++++++++++-------
 tests/test_pipeline.py                  |   5 +-
 typetrack_ui/__init__.py                |   5 +-
 typetrack_ui/static/css/style.css       |  20 +++++
 typetrack_ui/static/js/dom.js           |  11 +--
 typetrack_ui/static/js/main.js          |  18 ++--
 typetrack_ui/templates/tt/base.html     |   2 +-
 typetrack_ui/templates/tt/pipeline.html |  18 +++-
 17 files changed, 384 insertions(+), 200 deletions(-)
```

`git status --short`:

```text
 M README.md
 M docs/frontend-verification.md
 M docs/pipeline.md
 M requirements.txt
 M services/chart_service.py
 M services/pipeline_service.py
 M services/text_service.py
 D tests/frontend_checks.mjs
 M tests/test_charts.py
 M tests/test_frontend_integration.py
 M tests/test_pipeline.py
 M typetrack_ui/__init__.py
 M typetrack_ui/static/css/style.css
 M typetrack_ui/static/js/dom.js
 M typetrack_ui/static/js/main.js
 M typetrack_ui/templates/tt/base.html
 M typetrack_ui/templates/tt/pipeline.html
?? docs/architecture.html
?? docs/batch4-test-results.txt
?? docs/batch4-verification.md
?? tests/frontend_dom.js
?? tests/frontend_runtime.py
?? tests/test_batch4.py
?? typetrack_ui/static/js/format.js
?? typetrack_ui/static/js/pipeline.js
```

`git diff --check` exit code: 0. No whitespace errors.
Git may print existing LF-to-CRLF advisory warnings; line-ending settings were not changed.
Focused output is whitespace-normalized only; no test outcome was edited.

Final formatting review also re-ran the same 19 presentation/module tests with decimal-boundary assertions (1.15 WPM and 1.005 percent): all passed, exit 0. Cached Intl.NumberFormat is used for display rounding; backend values are unchanged. These repeats do not increase the 120 distinct-test count.
