# Batch 5 — Academic compliance and functional completion

Developer/activity: Codex, for Jesse. December 12, 2026.
Start checkpoint: `fix/system-finalization`, HEAD `8d5dac4`, working tree clean.
The existing AGENTS.md and Batch 3/4 evidence were read. The official PDF was
accessible; relevant syllabus, sample-data, tests, pipeline, API, comparison,
architecture, contributors, README and rubric sections were consulted. No
payments or machine-learning stage is required for this system.

## 1. Completed implementation and evidence boundaries

- Added schema-bounded recursive Dictionary API normalization on the real lookup
  path, preserving existing response shape, ordering, deduplication and limits.
- Expressed the unchanged signed SQL INTEGER ID limit as `2 ** 31 - 1` in the
  production filter parser; no artificial scoring operation was added.
- Reproduced and fixed a stale-request authentication notification race in the
  existing frontend. No authorization rule, session policy or score was changed.
- Completed truthful static comparison content and isolated pending-baseline
  protocol; no genuine baseline generation or comparative outcome is claimed.
- Reorganized/updated the 17 README sections, complete 29-operation contracts,
  installed dependency list, nine-table ERD/counts and actual syllabus usage.
- Pinned existing Gunicorn/psycopg versions without installing dependencies.
- Preserved Jake's existing visual identity. Per Jesse's update, independent new
  UI improvements will be integrated only in Batch 6. No fetch/pull/merge/rebase
  or branch change was performed.

Implemented ≠ browser verified ≠ production verified. Focused automated results
are recorded below; manual browser screenshots and production access were deferred.
The earlier full 395-test result is retained, not replaced by focused output.

## 2. Changed files and purposes

| Files | Purpose |
|---|---|
| `services/dictionary_service.py` | Real recursive provider-schema traversal |
| `services/analytics_filters.py` | Explicit portable integer bound, unchanged behavior |
| `typetrack_ui/static/js/api.js` | Current-request guard for global authentication notifications; strict 401 requirement |
| `typetrack_ui/static/js/main.js` | Pass generation guards from statistics, roster, history, ranking and export consumers; explicit empty ranking text |
| `services/comparison_service.py` | Read static comparison disclosure JSON; never import baseline code |
| `typetrack_ui/__init__.py`, `templates/tt/compare.html` | Serve ten-row comparison and four evidence-pending slots using existing styles |
| `docs/comparison.json` | Shared factual comparison content usable for slides |
| `ai-slop/README.md`, `prompt.txt`, `provenance.json`, `scoring-cases.json` | Pending experiment protocol, exact prompt, honest provenance and shared functional expectations |
| `requirements.txt` | Pin already installed Gunicorn 27.0.1 and psycopg[binary] 3.3.10 |
| `tests/test_batch5_dictionary.py`, `test_batch5_frontend.py` | Recursion/API integration and real-module request-race regressions |
| `tests/test_comparison.py`, `test_academic_docs.py` | Shared scoring cases, Compare page and documentation/registered-route integrity |
| `README.md`, `docs/frontend-verification.md`, this report and `docs/batch5-test-results.txt` | Updated contracts, academic map, evidence and handoff |

## 3. Final leaderboard investigation

The original production message was not reproduced; its original request status,
response body, selected class/difficulty, deployed JS commit and browser network
trace remain unknown. Batch 4's owner/membership/service checks remain valid;
this batch does not repeat the same broad service-level investigation.

**New confirmed frontend defect:** `api.js::request` dispatched a global
`tt:session-expired` event for an old classroom request before
`main.js::classManagement` could apply its existing generation guard. In a
controlled real-module race, class 1's pending ranking request was superseded by
class 2's successful ranking; a late class 1 401 then produced one global sign-in
notification despite preserving class 2's table. The regression failed before
correction and passes after correction. This demonstrates a possible misleading
message path, not proof of the original hosted incident's cause.

The correction passes a `notifyAuth` current-generation predicate through the
read helpers. Only an HTTP 401 plus `authentication_required` from a current
request changes global authentication UI. Stale results/errors remain ignored;
current genuine 401s still notify. 400/403/404/409/503 retain their own errors.
No requests gain access, no server checks are bypassed, and writes are never
silently replayed. CSV download errors are likewise selection-aware.

A Python unittest bridge runs the actual frontend ES modules with MiniRacer and
a DOM double; its fetch callback invokes a real Flask test client in one
isolated authenticated session. It verifies statistics, CSV, populated eligible
beginner rankings (52.3 WPM / 97.12% / Demo), selected difficulty/class preservation
and switching to an owned empty class. It uses stored disposable eligible
records, not populated local or production data. Separate asynchronous tests
control stale request completion order and authentication/error events.

**Browser limitation:** Python Playwright and Selenium are unavailable in the
existing environment; no browser dependency was installed and no actual browser
or production account was used. This module/Flask bridge is not browser evidence.
Manual steps for changed functionality are in docs/frontend-verification.md.

## 4. Complete syllabus map

README section 7 is the canonical complete topic/function/purpose table.

Evidence is working application or maintenance functionality, not tests or dead
standalone demonstrations. Original implementations are retained where sufficient.

| Required topic | Actual source and function/class | Real purpose |
|---|---|---|
| Variables, data types and comments | [services/scoring.py](../services/scoring.py) — `calculate_scores` | Named integer counts and Decimal scores; explanatory validation comments. |
| Input handling | [routes/auth.py](../routes/auth.py); [pipeline/cli.py](../pipeline/cli.py) — `require_json; select_fixture` | Validated browser JSON and interactive CLI input converted to a fixture selection. |
| Arithmetic + and - | [services/class_analytics_service.py](../services/class_analytics_service.py) — `PopulationStatistics.add` | Increment count and compute Welford deltas without rounding intermediate values. |
| Arithmetic * and / | [services/scoring.py](../services/scoring.py) — `calculate_scores` | Convert milliseconds to minutes and compute corrected WPM/accuracy. |
| Arithmetic // and % | [services/time_format.py](../services/time_format.py); [pipeline/cli.py](../pipeline/cli.py) — `format_duration; display_execution` | Whole minutes and remaining seconds for actual CLI output; validation also floors elapsed milliseconds. |
| Arithmetic ** | [services/analytics_filters.py](../services/analytics_filters.py) — `MAX_RECORD_ID; parse_record_id` | 2 ** 31 - 1 expresses the portable signed SQL INTEGER ID bound; same accepted range as before. |
| Strings, numbers and string methods | [services/dictionary_service.py](../services/dictionary_service.py); [services/auth_service.py](../services/auth_service.py) — `normalize_word; clean_text; normalize_email` | Validate, lowercase, strip and bound real lookup/account input. |
| Selection: if, if-else, if-elif-else | [services/scoring.py](../services/scoring.py); [scripts/seed_history.py](../scripts/seed_history.py) — `calculate_scores; main` | Empty/nonempty scoring branch; explicit if/elif/else selects apply, verify or read-only preflight. |
| Loops: while, for, break and continue | [pipeline/clean.py](../pipeline/clean.py) — `replay_events` | Replay event order, stop at elapsed boundary and process valid corrections/backspaces. |
| Lists, tuples and dictionaries | [pipeline/clean.py](../pipeline/clean.py); [pipeline/run.py](../pipeline/run.py) — `replay_events; PipelineRunner.execute` | Event lists, expected/actual error-pair tuple keys, result/context dictionaries. |
| Functions and modules | [routes/attempts.py](../routes/attempts.py); [services/scoring.py](../services/scoring.py) — `put_attempt; calculate_scores` | Route delegates through pipeline modules to the shared scoring function. |
| Sets | [services/text_service.py](../services/text_service.py); [pipeline/clean.py](../pipeline/clean.py) — `validate_text; replay_events` | Reject unsupported fields and track seen event sequences. |
| Exceptions and custom exception classes | [exceptions.py](../exceptions.py); [pipeline/validate.py](../pipeline/validate.py) — `ApiError; ValidationError; AttemptConflict` | Controlled REST errors and distinct invalid/conflicting submission outcomes. |
| File input/output | [pipeline/cli.py](../pipeline/cli.py); [services/comparison_service.py](../services/comparison_service.py) — `read_fixture; write_result; get_comparison_evidence` | Read bounded fixture JSON, write processed JSON and read the live comparison evidence document. |
| try/except/else/finally | [scripts/seed.py](../scripts/seed.py) — `main` | Real maintenance command reports failure or successful counts and always releases the DB session; not run this batch. |
| Recursion | [services/dictionary_service.py](../services/dictionary_service.py) — `iter_definition_records` | Runtime provider normalization traverses entry → meanings → definitions, bounded to the actual two-key schema. |
| Classes and objects | [pipeline/run.py](../pipeline/run.py); [models/user.py](../models/user.py) — `PipelineRunner; User` | Runner/stage objects process submissions; persisted User objects authenticate sessions. |
| Instance variables and methods | [pipeline/run.py](../pipeline/run.py) — `PipelineRunner.__init__; execute` | Each runner owns stage objects and dispatches its execution method. |
| Constructors | [pipeline/base.py](../pipeline/base.py); [pipeline/process.py](../pipeline/process.py) — `PipelineStage.__init__; ProcessStage.__init__` | Construct stage identity and scoring configuration used in real submissions. |
| Protected and private attributes | [pipeline/base.py](../pipeline/base.py) — `PipelineStage._name; PipelineStage.__config; config` | Protected name convention and name-mangled configuration; property returns a copy. |
| Inheritance | [pipeline/base.py](../pipeline/base.py); [pipeline/process.py](../pipeline/process.py) — `PipelineStage; ProcessStage` | All six processing classes implement the abstract stage interface. |
| Polymorphism | [pipeline/run.py](../pipeline/run.py) — `PipelineRunner.execute` | Calls stage.run(context) on Acquire/Validate/Clean/Process/Store/Serve objects through one interface. |
| Git and GitHub | `git log` and [GitHub repository](https://github.com/JesseZero2/typetrack-cs27) — `Original member commits and integration commits` | Existing authorship preserved; contribution graph and reviewed PR evidence require separate GitHub verification. |

Recursion runs on an uncached `GET /api/dictionary/{word}` through
`lookup_word → fetch_provider → normalize_provider_payload → iter_definition_records`.
Each recursive step consumes one allowed path key; `path == ()` is the leaf/base
case. Invalid branches yield nothing. Only the two schema keys and their suffixes
are allowed (at most three stack frames); caller-supplied deeper paths fail.
Cycles cannot extend this depth. Empty/malformed payloads retain existing
controlled failure behavior. The cache policy, definition order/deduplication,
three-definition limit and 1,000-character limit are preserved.

 It maps
variables/types/comments, input, all seven arithmetic operators, strings/numbers,
selection, while/for/break/continue, list/tuple/dict/set, functions/modules,
exceptions, real file I/O, try/except/else/finally, recursion, classes/objects,
instance members, constructors, protected/private attributes, inheritance,
polymorphism and Git/GitHub to actual application or operational command code.
No separate demonstration file, tests alone or unused function is counted.

Notable verified paths: `pipeline/clean.py::replay_events` for stream loops and
sets; `services/scoring.py::calculate_scores` for arithmetic; CLI
`display_execution → format_duration` for `//` and `%`;
`services/analytics_filters.py::parse_record_id` uses `MAX_RECORD_ID` (`**`);
`scripts/seed_history.py::main` has if/elif/else; `scripts/seed.py::main` has the
complete try/except/else/finally structure for the real maintenance workflow.
`pipeline/base.py::PipelineStage` already supplies `_name`, `__config`,
constructors and copied configuration; `PipelineRunner.execute` invokes six
polymorphic `run` implementations. Those original implementations were preserved.
Maintenance commands were inspected, not run on existing data.

## 5. Recursion design and tests

File/function: `services/dictionary_service.py::iter_definition_records`.
Runtime: dictionary route → `lookup_word` → `fetch_provider` →
`normalize_provider_payload` → recursive helper. The function traverses the real
entry/meanings/definitions hierarchy, preserving context for part of speech.
Base case: exhausted path emits one valid definition. Recursive step consumes
one key and visits child dictionaries. Empty/malformed branches emit nothing;
unsupported paths raise ValueError. The fixed two-key schema permits at most
three stack frames, even for deeply nested malformed objects or cycles.

Tests cover normal branching/order, leaf/base case, empty/malformed structures,
depth/cycle protection, rejecting wrongly nested definitions, deduplication,
limits, and real route → mocked provider → normalized cache → cached response.
Existing external-API timeout, stale-cache, attribution/URL and error tests remain
part of focused verification. Scoring/pipeline semantics and schemas are untouched.

## 6. AI comparison provenance and actual results

Jesse explicitly confirmed no verified baseline. Narrow relevant history/files
contained no verifiable one-shot prompt/raw output. Existing teammate work is
not classified as AI Slop. The prepared experiment is dated December 12 and has
`generated_on`, generator, source hash, raw output and comparison results **null**.
The single prompt and common cases are in `ai-slop/`; baseline source is absent
and that directory is not served by Flask. No independent generation is claimed.

`/compare` displays all ten required rows: structure, readability, validation,
error handling, security, accessibility, responsiveness, performance, tests and
documentation. Unmeasured comparisons are labeled pending. It uses existing
panels/table styles; no broad design changes. Jinja escapes evidence text.

The engineered scorer is tested on five valid and nine invalid common inputs.
Its actual focused outcomes are in the test log. The baseline test deliberately
**skips** until genuine generation and an isolated adapter exist; zero baseline
passes/failures are claimed. A skip is not academic completion. Keep unreviewed
output unchanged, map interfaces in a separate adapter, and execute only in a
separate environment without access to credentials, network or application DBs.

## 7. README completeness checklist

All 17 required sections are present in order: title/live URL; problem/objectives/
users; features/screenshots; stack/modules; architecture; pipeline; course topics;
API; external APIs; installation; environment; database/sample data; testing;
deployment; comparison; AI disclosure; contributors. Automated checks cover order,
all 29 registered operations, module/environment consistency, existing local
Markdown targets, contributor handle and identical pipeline Mermaid diagrams.

Content completeness does not mean all evidence is complete: preserved genuine
foundation screenshots remain; new visual evidence and unverified deployment are
clearly labeled. John's confirmed GitHub handle is `adolfojohn29-blip`. Jesse and
John's original roles and Jake's design/deployment contribution are preserved.
GitHub graph, member PR/review evidence and unconfirmed AI tool disclosures remain
pending; no new attribution was invented.

## 8. Pending screenshots

No screenshots were captured this batch. Required matching comparison images:
- Baseline and engineered desktop: 1440 × 900.
- Baseline and engineered phone: 390 × 844.

Generate the genuine baseline first; capture after Jake's UI is integrated.
Use fictional data and same scenario/zoom. Current Compare page shows four
explicitly pending slots, not fabricated images or broken screenshot links.

## 9. Focused verification

Process-scoped environment: PYTHON_DOTENV_DISABLED=1, APP_ENV=development,
DATABASE_URL=sqlite:///:memory:, SECRET_KEY=test-only-secret and UTF-8 output.
No persistent environment or .env changes.

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_batch5_dictionary tests.test_batch5_frontend tests.test_comparison tests.test_academic_docs tests.test_external_api tests.test_frontend_integration tests.test_progress tests.test_batch4.TestPresentation -v
.\.venv\Scripts\python.exe -m pip check
```

Final focused run: **104 run, 103 passed, 1 skipped, 0 failures, 0 errors**,
29.120 seconds, exit **0**. The single skip is the genuine-baseline evidence gap.
All five valid and nine invalid scoring subcases passed against the engineered
implementation; there are no baseline results. Pip check: **No broken
requirements found**, exit **0**. Full raw focused output and stdout are preserved
in `docs/batch5-test-results.txt`.

Development commands also executed:

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_batch5_frontend -v
.\.venv\Scripts\python.exe -B -m unittest tests.test_batch5_frontend tests.test_batch5_dictionary tests.test_external_api -v
.\.venv\Scripts\python.exe -B -m unittest tests.test_comparison tests.test_academic_docs -v
```

The first pre-correction run had 4 tests, 2 passes and 2 failures (one race assertion and one
harness AssertionError), 0 errors (exit 1). The second passed 33/33 (exit 0). The documentation run
had 13 methods: 11 passed, one skipped and one failed method containing two
broken-link subtest failures (exit 1); both links were corrected before the final
104-test run. These are development runs, not additional distinct coverage.


The pre-fix targeted race regression failed as expected (one unwanted auth event).
An initial integration-test harness attempt used MiniRacer's callback on the
wrong asyncio loop; initializing the runtime on the active loop corrected the
harness. Neither development failure is concealed as a passing run. Subsequently,
33 frontend/dictionary/existing-provider tests passed, exit 0, before the final
expanded focused verification. An initial documentation check also found two
placeholder links in the syllabus Git row; they were replaced with the actual
repository link before the final run. These repeats do not increase distinct inventory.
Full regression is deferred to Batch 6 and was not executed here.

After the final short-circuit/documentation review, the directly affected modules
were rechecked (not a full-suite repeat):

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_batch5_dictionary tests.test_external_api tests.test_academic_docs -v
```

**35/35 passed**, zero skips/failures/errors, 16.653 seconds, exit **0**.
This recheck covers the final source version. Its actual output is appended to
the separate Batch 5 log. These repeats do not add distinct tests to the 104
focused total or the 438 collected inventory.


## 10. Academic readiness checklist and specific blockers

| Requirement/rubric area | Implemented / local evidence | Remaining evidence or work |
|---|---|---|
| Working Flask system | Existing routes/services/UI and isolated workflow tests | Actual browser checks after UI integration; production runtime |
| Python syllabus / recursion | Complete source map and bounded working helper | Team explanation/review |
| Unit tests | Python unittest + MiniRacer; affected tests focused | Expanded full suite once in Batch 6 |
| Six-stage pipeline | Existing real processing/logs and identical diagrams retained | Current final UI screenshot/evidence review |
| REST API | 29 operations verified against registered routes | Hosted contracts/session checks |
| External API | requests integration, timeouts/cache and mocked tests | Real provider availability/attribution check when appropriate |
| Architecture | Canonical docs/architecture.html served at /architecture retained | Final integrated UI/manual review; no PostgreSQL production claim |
| AI Slop comparison | Static ten-row page, protocol and common tests | Genuine generation, isolated baseline tests, four screenshots |
| GitHub contributions | Original history retained; confirmed John handle | Contributor graph, member-owned PR/review evidence |
| All 17 README sections | Complete ordered content and integrity checks | Screenshot and production evidence cannot yet be marked complete |
| Deployment | Existing config; Gunicorn/psycopg exact pins | Render access/settings/branch/commit, Linux install, PostgreSQL and persistence |
| Sample data | Read-only local counts documented | dictionary_cache is 0; classify main-table requirement; verify all live counts |

This checklist follows the consulted official Sections 2–7, 9, 11–13 and 16;
it does not invent rubric weights, screenshots or a passing academic grade.

## 11. Git scope

Recorded `git diff --stat` (tracked changes only; new files listed separately):

```text
README.md                              | 604 ++++++++++++++++++++++-----------
 docs/frontend-verification.md          |  37 ++
 requirements.txt                       |   4 +-
 services/analytics_filters.py          |   5 +-
 services/dictionary_service.py         |  78 ++---
 typetrack_ui/__init__.py               |   2 +
 typetrack_ui/static/js/api.js          |  13 +-
 typetrack_ui/static/js/main.js         |  14 +-
 typetrack_ui/templates/tt/compare.html |  41 +--
 9 files changed, 519 insertions(+), 279 deletions(-)
```

`git status --short`:

```text
M README.md
 M docs/frontend-verification.md
 M requirements.txt
 M services/analytics_filters.py
 M services/dictionary_service.py
 M typetrack_ui/__init__.py
 M typetrack_ui/static/js/api.js
 M typetrack_ui/static/js/main.js
 M typetrack_ui/templates/tt/compare.html
?? ai-slop/
?? docs/batch5-test-results.txt
?? docs/batch5-verification.md
?? docs/comparison.json
?? services/comparison_service.py
?? tests/test_academic_docs.py
?? tests/test_batch5_dictionary.py
?? tests/test_batch5_frontend.py
?? tests/test_comparison.py
```

Expanded new-file inventory:

```text
ai-slop/README.md
ai-slop/prompt.txt
ai-slop/provenance.json
ai-slop/scoring-cases.json
docs/batch5-test-results.txt
docs/batch5-verification.md
docs/comparison.json
services/comparison_service.py
tests/test_academic_docs.py
tests/test_batch5_dictionary.py
tests/test_batch5_frontend.py
tests/test_comparison.py
```

Branch remains `fix/system-finalization`, HEAD `8d5dac4`. `git diff --check`
exited **0** with no whitespace errors. Git may emit existing LF→CRLF advisory
warnings; line-ending settings were not changed. No commit, push, merge, fetch,
rebase, deployment or Render configuration change was performed.

Suggested later commits, after review:
- `fix: isolate stale classroom authentication notifications`
- `feat: add bounded dictionary recursion and academic evidence contracts`
- `docs: complete README and prepare honest comparison provenance`


## 12. Database integrity and safety

Protected DB: `instance/typing_trainer.db`, 2,736,128 bytes.
Initial SHA-256: `B68EFA9D3351AFAC45DDB50516D2A7E78599E613825C413529DD1157658ECACA`.
Only aggregate counts were read via SQLite URI `mode=ro` with query_only enabled:
42 users (21 per role; 20 demo per role), 21 classes, 61 memberships, 30 texts,
120 attempts, 314 grouped errors, 120 runs, 720 logs and 0 cache records.
These are local counts, not production evidence. No populated DB or backup was
reset, seeded, migrated or changed. Test writes use isolated databases.
Private .env values, real passwords, connection URLs and tokens were not read or
printed. Prior regression logs are preserved; final hash checks are below.

Final SHA-256 values match their initial values exactly:

```text
instance\typing_trainer.db: B68EFA9D3351AFAC45DDB50516D2A7E78599E613825C413529DD1157658ECACA
docs\test-results.txt: 18D251948FD6C74D95EA4C043F8DF3F05C21E4E0259BA0A80708CAC1B0834C4D
docs\batch4-test-results.txt: 7A2C5E3B3BEA34179C120122A31DAC73C71130A635FA43F4C90786B74718B26A
```

Database size and last-write timestamp remain unchanged (2,736,128 bytes;
2026-12-11 11:18:02 UTC). No production or backup database was accessed.

## 13. Updated inventory

Collection-only command (not suite execution):
`unittest.defaultTestLoader.discover("tests").countTestCases()`.
**438 collected tests**: the prior 412 plus 26 new methods (8 dictionary/filter,
5 frontend, 7 comparison, 6 documentation). One explicit baseline comparison skip
is currently expected. Collection does not prove that all 438 pass. The final
full regression remains deferred to Batch 6 after Jake's UI integration.

## 14. Batch 6 handoff

1. Preserve this reviewed functional diff. Integrate Jake's independent design
   deliberately, retaining API notifyAuth generation guards, existing formatting,
   safe DOM rendering, typing target limits, pagination and backend contracts.
   Do not blindly overwrite main.js/api.js or functional template corrections.
2. Generate a genuine one-shot baseline with saved unchanged output/provenance;
   execute common scoring tests through an isolated adapter; record real results.
3. Perform actual browser checks for changed rankings/selection/auth handling and
   Compare page, then collect matching desktop/phone images and remaining final
   application screenshots. Do not label static tests as browser evidence.
4. Run the expanded full unittest suite ONCE using disposable configuration;
   keep all prior logs and record inventory, skips, failures/errors and exit code.
5. Check fresh Linux/Python dependency installation, Gunicorn and real PostgreSQL
   runtime. Review Render settings privately: actual APP_ENV/engine, connected
   branch, deployed commit, URL, HTTPS/session/CSRF and restart persistence.
6. Back up/verify existing data before any separately authorized migration or
   seed operation. Verify production sample counts; resolve dictionary-cache
   evidence/main-table classification without manufacturing provider data.
7. Verify GitHub contributor graph/PR/reviews and each member's AI disclosure.
   No commit, push, merge, deployment or configuration change is authorized by
   this Batch 5 verification alone.
