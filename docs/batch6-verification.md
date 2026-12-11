# Batch 6 — Final technical integration verification

Codex, for Jesse · December 12, 2026. Read AGENTS.md and Batch 4/5/frontend
verification evidence. The official PDF's deployment/contributor/README guidance
was re-read using a temporary pypdf wheel (not installed); existing checked
syllabus/pipeline/architecture/comparison requirements remain applicable.
No payment integration or ML stage was introduced.

## 1. Starting and final Git checkpoint

Starting branch: `fix/system-finalization`. HEAD:
`a42cd677207a8d3a4effb35bb638a6f794fa8fe1`, Batch 5 committed; working tree clean.
Verified common ancestor `da601ab0ff331034b63d45bf4c09f22e19a89bd5` and both
known frontend commit / already-fetched origin/frontend-structure at
`c60658360e8a2ba68d55f0b4512431906d937db1`. No fetch was performed, so newer
unfetched remote commits are unknown. No additional commit was integrated.

Executed the authorized history-preserving merge:

```powershell
git merge --no-ff --no-commit c60658360e8a2ba68d55f0b4512431906d937db1
```

It exited 1 for four expected content conflicts; no merge commit was created.
Final HEAD remains a42cd67; MERGE_HEAD is the specified c606583. Original authors
and ancestry are preserved. Final index/status/statistics appear in section 13.

## 2. Integration and preserved visual changes

Kept Jake's logo/favicons, logo CSS/hover treatment, dark identity, layout,
responsive styles, typography, textured keyboard glTF and cherrynavy image.
Homepage uses the textured model and retains proper keyboard module loading.
Reviewed resource references are keyboard.bin and cherrynavy_uv.png; both resolve
relative to the model URL and are served by Flask. PNG files match Jake's exact
bytes; glTF matches Git content after normal Windows LF/CRLF normalization.

The existing keyboard.js would multiply the new texture by a dark color; a
specific Keycaps branch retains its white multiplier/material factors while
preserving other part styling. The incoming public text “TYPE SHI” was reconciled
to the actual TypeTrack system name alongside the latest graphic. No redesign
or generated-model-line editing occurred. Real visual rendering is still pending.

## 3. Merge conflicts and reviewed resolutions

| File | Conflict | Resolution |
|---|---|---|
| main.js | Incoming broad reformat plus start confirmation vs newer integrated consumers | Reviewed incoming identifier/string deltas; ported Jake’s confirmation into the current functional handlers, retaining pagination, formatting, PHT, pipeline, analytics and generation guards |
| typing.js | Input controls/backspace ban vs target/recovery safeguards | Resolved four hunks individually, retained input initialization/validation and early-submit helper; restored both-mode manual corrections, target cap and invalid-recovery lock |
| style.css | Appended logo styles vs appended responsive metrics/lists/diagrams | Composed both reviewed additions after the identical base stylesheet |
| base.html | Reformatted branded layout vs accessible dictionary and pipeline label | Retained Jake’s layout/logo and restored 64-letter dictionary limits, dialog label and Pipeline / Diagnostics navigation |

No overlapping file was selected wholesale without reviewing its functional
changes. main.js's new behavior was the readiness confirmation; its other bulk
changes were formatting/control braces. The confirmation creates no attempt on
cancel and accurately states that the server starts timing at creation.

## 4. Reconciled typing behavior

The backend remains authoritative: its existing replay/scoring accepts backspaces
and counts wrong keystrokes even if later corrected. An incoming unconditional
backspace ban would remove intended behavior, so manual corrections remain in
both practice and ranked modes. Browser autocorrect/spellcheck/replacement input,
paste, drop, cut, shortcut insertions and non-printable/multichar input are blocked.
No score, event validation, eligibility or benchmark rule was changed.

- Only server-issued target/timestamps initialize a session. Missing/invalid saved
  state stays disabled; invalid recovered streams cannot submit or resume editing.
- The clock does not pause for dialogs, background tabs or reload. Confirmation
  precedes POST; there is no client-controlled pause/reset or elapsed-time field.
- Practice may submit early only after the complete target; ranked waits for the
  fixed server deadline. Server receipt time/grace and current authorization still
  control acceptance. Client controls cannot authorize an otherwise invalid result.
- Character cap applies before recording; backspace from a full buffer remains
  possible. Sequence/timing/payload limits and immutable snapshots are preserved.
- Busy/finished guards prevent duplicate clicks/auto submissions. A failed write
  response checks the stored result before any explicit retry; it is not replayed
  automatically. Session storage is cleared after confirmed completion/cancellation.
- Existing results/error fields, eligibility labels, server precision, class scope,
  all 29 operations and the Batch 5 stale-auth notification fix remain intact.

## 5. PostgreSQL review and actual verification boundary

**Confirmed configuration improvement:** the old prefix check rejected the
Render-compatible postgres:// alias and accepted malformed prefixed URLs until
later initialization. Config now normalizes postgres://, postgresql:// and
postgresql+psycopg:// to explicit psycopg 3 and validates host/database/ports.
The installed SQLAlchemy 2.1 already defaults plain postgresql:// to psycopg 3
(local dialect __init__.py line 99); an earlier assumption about psycopg2 was
corrected. No absent-driver failure for this installed version is claimed. Query
options/encoded passwords survive. Invalid/missing production targets and other
drivers fail without URL values in the error; no SQLite production fallback.

Reviewed: ORM Integer/Boolean/DateTime(timezone=True)/Numeric fields; constraints
and indexes; migration batch operations; guarded SQLite PRAGMA hook; aware/naive
UTC serializers; database-side filters/order/window ranking/count/pagination;
Decimal Welford variance; rollback paths and dialect-specific dictionary upserts.
No schema migration or scoring rewrite was necessary. PostgreSQL SQL compilation
of the complete Alembic upgrade chain succeeds offline, including timezone and
Numeric types. SQLite-only fixture/maintenance CLI guards remain unchanged.

**Runtime status: NOT VERIFIED.** No PostgreSQL executables/service or explicitly
designated disposable test URL was available. Docker CLI exists, but its service
is stopped and the daemon pipe is unavailable. It was not started. Offline DDL,
driver import and SQLite tests are not PostgreSQL runtime proof.

Prepared six separately opted-in runtime cases in tests/postgres_runtime.py.
Ordinary discovery does not run them. Guards require an exact acknowledged
`typetrack_test_` name and empty user schemas before migrations; existing DBs
are refused and never dropped/reset. The future suite exercises migrations,
repeatable seed/pipeline fixtures, auth/CSRF/registration, class membership,
passage CRUD, ranked submission, UTC/Numeric, duplicate submission, analytics,
charts, variance, CSV, dictionary upsert and constraint rollback. Only guard
validation was executed here. Exact safe commands: docs/deployment.md.

## 6. Production settings and dependency readiness

See docs/deployment.md for exact settings, private environment mapping, migration,
sample setup and rollback/persistence cautions. Recommended build:
`python -m pip install -r requirements.txt`; start:
`gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 --timeout 60 'app:create_app()'`.
The factory entry point is correct; python app.py is development-only.

APP_ENV=production requires PostgreSQL; Secure/HttpOnly/SameSite cookies and CSRF
are retained. Health SELECT 1 checks connectivity, not schema or complete workflow.
All five .env.example keys must be privately configured. Python 3.13.15 is local;
confirm a supported Render version and fresh Linux installation before deployment.
Gunicorn 27.0.1 / psycopg[binary] 3.3.10 pins remain. No dependency was installed.

MiniRacer 0.14.1 has an available manylinux_2_27 x86_64 wheel (downloaded to temp,
then discarded); a too-old 2_17-only tag probe initially failed. This resolves
wheel-availability uncertainty, not Linux execution or memory verification.
No Node backend/processing/test runner was restored.

No Render dashboard or production account was accessed. Actual branch, deployed
commit, environment/engine, persistence and live counts remain unknown. If the
reported service uses development SQLite on ephemeral storage, changes may be
lost on restart/redeploy. A persistent disk/hosted PostgreSQL is not assumed.
No local data was transferred; no hosting resources or charges were created.

## 7. Sample data: local evidence versus live requirement

Read-only URI/query_only aggregate counts on preserved local SQLite:

| Table | Classification | Actual local count |
|---|---|---:|
| users | Core domain accounts | 42: 21 students + 21 instructors; 20 demo per role |
| classes | Core domain | 21 |
| class_memberships | Core association | 61 |
| practice_texts | Core domain, includes 3 benchmark passages | 30 |
| typing_attempts | Core domain results | 120 completed |
| character_errors | Core derived error-analysis records | 314 grouped pairs |
| pipeline_runs | Supporting execution evidence | 120 |
| pipeline_stage_logs | Supporting stage evidence | 720 |
| dictionary_cache | Supporting expiring provider cache | 0 |

Attempts: 60 practice, 60 ranked, 56 eligible ranked, 4 ineligible ranked.
The known 40-per-difficulty historical checkpoint remains preserved.
Main domain tables exceed 20 locally. Cache/configuration state should not be
filled with meaningless duplicates; confirm this classification with the
instructor. All required **production** role/table counts remain unverified.

Existing foundation seed is idempotent, hashes private DEMO_PASSWORD and preserves
existing passwords; conflicts refuse overwrite. Fixture/history tests use the
real pipeline. Local-only history CLI was not relaxed for production. Production
foundation setup is documented; creating 20 real demo completions through the
workflow after separate authorization can fill result/error/log tables. Automated
120-history production provisioning remains unavailable without a separately
reviewed PostgreSQL command; do not bypass local-only guards or copy DBs blindly.

## 8. Focused verification

First post-merge existing frontend/stale-response run: 18/18 passed, exit 0.
An initial 21-test merge/config run had one new asset-check failure because the
Windows checkout used CRLF while Git's text blob used LF; the assertion now
compares canonical Git text content while still requiring exact PNG bytes.
No asset was altered to make it pass. This was a test representation issue.

Stabilized command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_batch6 tests.test_security tests.test_frontend_integration tests.test_batch5_frontend tests.test_process tests.test_validate -v
```

**59 passed**, 0 skips/failures/errors, 9.220 seconds, exit **0**.
Actual output: docs/batch6-focused-test-results.txt. Includes frontend initialization,
confirmation cancel/accept, both-mode correction contract, mobile/invalid input,
one deadline submission, lost-response recovery, target cap, templates/assets,
driver normalization, offline PostgreSQL migration SQL and safety guards.

## 9. Full regression

Final requested command:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pip check
```

**454 collected / executed: 453 passed, 1 skipped, 0 failures, 0 errors.**
Unittest runtime **389.414 seconds**; wall clock **395.503 seconds**; exit **0**.
Pip check: **No broken requirements found**, exit **0**. Actual full output is
in docs/test-results.txt. This is not a claim that all 454 passed.

The exact skip reason is: “Genuine baseline output and isolated adapter pending;
no baseline result claimed.” Test:
`test_comparison.TestEngineeredScoringContract.test_baseline_comparison_requires_genuine_output`.
It remains unchanged and disclosed. Inventory is the prior 438 plus 16 Batch 6
regressions; the six separately opted-in PostgreSQL cases are excluded and were
**not executed**. Collection is distinct from actual execution; both ordinary
counts were verified. No actual browser or production result is claimed.


The initial full run executed 454 tests in 404.323 seconds: 452 passed, one
failure, one expected pending-baseline skip, zero errors, exit 1. Its output is
retained in docs/test-results-batch6-initial.txt. The failure was a Batch 5
comparison assertion forbidding every page image, including Jake’s new real
header logo. It now forbids image placeholders within the comparison main content
while preserving branding outside it; no genuine-baseline assertion was removed.

Affected command after the correction:
`.\.venv\Scripts\python.exe -B -m unittest tests.test_comparison tests.test_batch6.TestMergedAssets tests.test_academic_docs -v`.
Result: 16 executed, 15 passed, one expected baseline skip, zero failures/errors,
0.889 seconds, exit 0. A complete rerun is required and recorded above because a
test changed; it is not an unnecessary repeated minor-check run.


Prior evidence remains: Batch 3 full output copied unchanged to
`docs/test-results-batch3.txt`; Batch 4 and Batch 5 outputs are untouched.
No PostgreSQL runtime result is mixed into SQLite regression evidence.

## 10. Changed files and purposes

| Files | Purpose |
|---|---|
| apply_keyboard_texture.py | Jake’s existing asset-generation utility, retained but not executed |
| style.css, base.html, home.html | Combined branding/layout/assets and accessible functional attributes |
| track-logo.png, cherrynavy_uv.png, keyboard-textured.gltf | Jake’s original graphic/model resources |
| main.js | Readiness confirmation combined with all finalization handlers |
| typing.js | Reviewed controls with supported corrections, target/recovery/timer safeguards |
| keyboard.js | Preserve new texture colors while styling other parts |
| config.py | psycopg 3 URL normalization and safe production validation |
| tests/test_comparison.py | Scope the no-fabricated-screenshot assertion to comparison content, allowing the real header logo |
| tests/frontend_runtime.py | Test-only practice handler/timer hook for Python/MiniRacer assertions |
| tests/test_batch6.py | 16 new default-discovery regression cases |
| tests/postgres_runtime.py | Six guarded, separately opted-in PostgreSQL runtime cases, not run here |
| README.md, docs/deployment.md | Current integration/testing state and exact safe deployment procedure |
| docs/batch6-focused-test-results.txt, docs/test-results.txt | Actual focused and final full output |
| docs/test-results-batch3.txt | Byte-for-byte preservation of earlier full-suite evidence |
| docs/batch6-verification.md | This consolidated report and handoff |

## 11. Preserved academic requirements and remaining evidence

All 17 README sections, 29 API contracts, bounded real dictionary recursion,
matching Mermaid pipeline diagrams, architecture, live pipeline/diagnostics,
Compare page/ten rows and confirmed contributor handles remain. Existing focused
and final regression includes their integrity assertions. No teammate work was
misclassified as AI Slop; no historical prompt/code/screenshot was invented.

The genuine new baseline and four matched screenshots remain **pending**. Submit
`ai-slop/prompt.txt` once in a separate generation session, save the first output
unchanged, record actual provenance/hash, and prepare a separate isolated adapter
against ai-slop/scoring-cases.json. Keep source out of static/templates and away
from real DB/network/credentials. The current supported comparison command is:

```powershell
.\.venv\Scripts\python.exe -B -m unittest tests.test_comparison -v
```

It checks the engineered scorer/page/provenance and explicitly skips baseline
execution. There is no honest completed baseline test command/result until raw
output and its adapter exist. Record the actual adapter command after generation.
Required matching images: baseline/engineered at desktop 1440×900 and phone
390×844. Collect after final UI review; no screenshots were captured this batch.
Contributor graph, member PR/review evidence and unconfirmed member AI disclosure
still need GitHub/team verification. No automatic academic-complete claim.

## 12. Database integrity and safety

Protected local DB: instance/typing_trainer.db, **2,736,128 bytes**.
SHA-256 still exactly matches the starting checkpoint. Last-write timestamp
remains **2026-12-11 11:18:02 UTC**. Prior Batch 3/4/5 evidence hashes also match:

```text
instance/typing_trainer.db: B68EFA9D3351AFAC45DDB50516D2A7E78599E613825C413529DD1157658ECACA
docs/test-results-batch3.txt: 18D251948FD6C74D95EA4C043F8DF3F05C21E4E0259BA0A80708CAC1B0834C4D
docs/batch4-test-results.txt: 7A2C5E3B3BEA34179C120122A31DAC73C71130A635FA43F4C90786B74718B26A
docs/batch5-test-results.txt: 55855B82DEC3383BF4EE20691A5240B94DFC3C10B1ED52F4F5FAE88AF14AA84D
```


Tests used disposable data only. Full regression adds a temporary process-only
SQLAlchemy guard permitting only in-memory SQLite connections and disables
unmocked HTTP. Its CLI command is the requested unittest discovery invocation;
no permanent environment/guard file or .env edit remains. Offline PostgreSQL SQL
compilation connects to no server. No production DB, backup or Render setting was
changed. No password/hash/URL/token values were read or published from private
configuration. Staged-path safety checks are recorded below.

## 13. Final Git/index checks and statistics

`git status --short` (final reviewed changes staged):

```text
M  README.md
A  apply_keyboard_texture.py
M  config.py
A  docs/batch6-focused-test-results.txt
A  docs/batch6-verification.md
M  docs/comparison.json
A  docs/deployment.md
A  docs/test-results-batch3.txt
A  docs/test-results-batch6-initial.txt
M  docs/test-results.txt
M  tests/frontend_runtime.py
A  tests/postgres_runtime.py
A  tests/test_batch6.py
M  tests/test_comparison.py
M  typetrack_ui/static/css/style.css
A  typetrack_ui/static/images/track-logo.png
M  typetrack_ui/static/js/keyboard.js
M  typetrack_ui/static/js/main.js
M  typetrack_ui/static/js/typing.js
A  typetrack_ui/static/models/cherrynavy_uv.png
A  typetrack_ui/static/models/keyboard-textured.gltf
M  typetrack_ui/templates/tt/base.html
M  typetrack_ui/templates/tt/home.html
```

`git diff --cached --stat`:

```text
README.md                                         |   36 +-
 apply_keyboard_texture.py                         |  118 +
 config.py                                         |   47 +-
 docs/batch6-focused-test-results.txt              |  163 +
 docs/batch6-verification.md                       |  456 ++
 docs/comparison.json                              |    2 +-
 docs/deployment.md                                |  154 +
 docs/test-results-batch3.txt                      | 1436 ++++
 docs/test-results-batch6-initial.txt              | 1568 +++++
 docs/test-results.txt                             |  877 ++-
 tests/frontend_runtime.py                         |    4 +-
 tests/postgres_runtime.py                         |  189 +
 tests/test_batch6.py                              |  231 +
 tests/test_comparison.py                          |    5 +-
 typetrack_ui/static/css/style.css                 |   32 +
 typetrack_ui/static/images/track-logo.png         |  Bin 0 -> 160827 bytes
 typetrack_ui/static/js/keyboard.js                |    8 +-
 typetrack_ui/static/js/main.js                    |    5 +-
 typetrack_ui/static/js/typing.js                  |  160 +-
 typetrack_ui/static/models/cherrynavy_uv.png      |  Bin 0 -> 20923 bytes
 typetrack_ui/static/models/keyboard-textured.gltf | 7559 +++++++++++++++++++++
 typetrack_ui/templates/tt/base.html               |  336 +-
 typetrack_ui/templates/tt/home.html               |    2 +-
 23 files changed, 12778 insertions(+), 610 deletions(-)
```

`git diff --stat` (unstaged): **empty; 0 files**.
`git ls-files -u`: **empty**, exit 0. No unmerged entries.
`git diff --check` and `git diff --cached --check`: **exit 0**, no whitespace errors.
Conflict-marker scan (`git grep --cached` with exact marker patterns): no matches
(expected grep exit 1). Staged paths contain no private .env, populated DB,
instance data or virtual environment. Existing LF/CRLF advisories do not indicate
content conflicts and line-ending settings were not changed.

All 23 changed files are staged; no unstaged or untracked work remains. Merge
HEAD is still a42cd677207a8d3a4effb35bb638a6f794fa8fe1; MERGE_HEAD remains
c60658360e8a2ba68d55f0b4512431906d937db1. No final merge commit, push, main merge,
remote PR, deployment, production data change or Render configuration change
was performed.


## 14. Finish the local merge after review

All reviewed integration files are staged; no final merge commit exists. Jesse:

```powershell
git branch --show-current
git status --short
git diff --cached --stat
git diff --cached
git diff --cached --check
git diff --check
git ls-files -u
# Only after review, with no unmerged entries or unexpected work:
git commit -m "merge: integrate Jake's frontend and harden production configuration"
git show --no-patch --format="%h %p %s" HEAD
```

The resulting commit must have both the a42cd67 finalization parent and c606583
frontend parent. Do not squash/rebase/reset or overwrite either workstream.
No push/remote PR/main merge/deployment has been performed or authorized here.

## 15. One consolidated manual verification checklist (PENDING)

Start the disposable local fixture with
`.\.venv\Scripts\python.exe -B -m tests.browser_fixture` and open
http://127.0.0.1:8765/ in a private window. Fixture-only credentials are in that
source; do not use production accounts. Repeat on live deployment only after
separate approval for any writes and an explicitly identified database.

1. Inspect Jake’s latest logo, favicon, dark layout and textured 3D keyboard;
   verify model/texture requests and animation, console and relative asset URLs.
2. Register a new fictional student, sign in/out and exercise validation. Use
   existing fictional student/instructor accounts and verify role navigation.
3. Practice: cancel the readiness dialog (no attempt POST), accept it, type wrong
   then backspace/correct, reach the target cap, and submit. Confirm actual server
   results/error pairs, corrected WPM and keystroke accuracy; try mobile input.
4. Ranked: select the exact enrolled class/difficulty and active revision, type
   for the complete 60 seconds, then verify automatic submission, actual eligible
   result, benchmark/scoring metadata and ranking. Include an ineligible case.
5. Background/reload during an attempt: deadline must keep running. Check saved
   result recovery after response loss; no duplicate write or hidden timer pause.
6. Instructor: verify statistics, weighted means/variance, paginated history and
   a populated class/difficulty leaderboard in one session; switch to an empty
   class and back. Throttle requests to confirm stale data/auth notices stay out.
7. Check class creation/enrollment and ownership/member denials. Real missing
   sessions should sign in; 400/403/404/409/503 should retain distinct meanings.
8. Create/edit/delete a custom passage, archive a referenced passage, and confirm
   benchmark protection/metadata, newest-first ordering, dates and pagination.
9. Student progress/filters, all three actual PNG chart loads, instructor filters,
   CSV browser download including rows beyond the visible page, private caching.
10. Live Dictionary API (fixture uses a test double): valid word, attribution,
    cache, unknown word and controlled network/provider failure without scores.
11. Pipeline page: six-stage diagram plus real last authorized run/counts/errors/
    units/times, empty/failure states and privacy. Architecture: light/dark/phone
    layout, actual components and unverified production status labels.
12. Compare page: ten rows and honest pending slots; after genuine generation,
    collect all four matching desktop/phone screenshots and actual common tests.
13. Check phone overflow, touch controls, focus/keyboard labels and chart/table
    readability. These checks are manual, not proven by DOM/static assertions.
14. After separately approved deployment, verify actual branch/commit, HTTPS,
    cookie/CSRF behavior, DB engine/migrations/live role/table counts and restart
    persistence. Record sanitized results. Stop the local fixture with Ctrl+C.

No actual browser tooling was available in the existing Python environment;
Playwright/Selenium were not installed. No browser or production execution is
claimed. Prior genuine screenshot files remain unchanged.

## 16. Remaining blockers and release handoff

- PostgreSQL server/disposable DB runtime suite, clean Linux install/Gunicorn and
  actual Render configuration/commit/persistence are unverified.
- Production sample data counts/results/logs need authorized provisioning and
  verification; local records do not establish live compliance.
- Genuine baseline generation/isolated comparison tests and four screenshots
  remain missing; the skip is disclosed, not removed.
- Actual browser/manual integrated workflows and contributor/PR/review evidence
  remain to be completed by the team. No production-ready declaration is made.

After the local commit, Jesse should arrange a reviewed PR targeting main and
have another member review the combined design and functional changes. Remote
push/PR/main merge remain later, explicitly authorized actions. Jake/Jesse must
privately confirm the connected Render branch before any push because it might
trigger auto-deploy. Only then follow docs/deployment.md, run PostgreSQL and Linux
checks, obtain migration/data/deploy approval and execute the live checklist.
