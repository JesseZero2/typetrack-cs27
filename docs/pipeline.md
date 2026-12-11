
# TypeTrack CS-27 — Processing Pipeline

**Course:** ELEC 4 — Python Programming

**Project:** Typing Speed and Accuracy Trainer

**Instructor:** Carl Gustaf Patrik B. Ferrer

**Developer:** John Nicole Adolfo

**Responsibility:** Member 2 — Typing Engine and Processing Pipeline

**GitHub:** adolfojohn29-blip

**Branch:** feature/typing-pipeline

**Last updated:** December 8, 2026


---

## 1. Overview

TypeTrack uses a six-stage Python processing pipeline to
transform raw typing events into validated, scored, and
persisted typing assessment results.

The web API and command-line demonstration use the same
pipeline runner and scoring implementation.

The server calculates typing speed, accuracy, character
errors, and ranking eligibility. Client-provided scores
are not trusted.

## 2. Pipeline Architecture

```mermaid
flowchart LR
    A["1 Acquire: authorized submission"] --> B["2 Validate: types, sequence, timing"]
    B -->|valid| C["3 Clean: replay events and backspaces"]
    C --> D["4 Process: Python scores and eligibility"]
    D --> E["5 Store: atomic result and character errors"]
    E --> F["6 Serve: persisted JSON"]
    F --> G["Results, progress, PNG charts and class reports"]
    A -->|failure| X["Failed run and controlled error log"]
    B -->|invalid| X
    C -->|invalid stream| X
    D -->|failure| X
    E -->|failure and rollback| X
    F -->|failure after possible Store commit| X
    X --> Y["Stop; log later stages as skipped"]
    Q["Separate dictionary lookup"] --> K["Dictionary cache"]
    K -->|cache miss| API["Free Dictionary API over HTTPS"]
```

The dictionary lookup is a separate API branch.
It is not a seventh typing pipeline stage.

The dictionary integration is implemented as a separate backend service.
The live `/pipeline` page now shows this six-stage flow and stored last-run outcomes.
Production execution remains unverified.

## 3. Pipeline Stage Responsibilities

| Stage | Source file | Input | Output |
|---|---|---|---|
| Acquire | pipeline/acquire.py | Actor, attempt ID, request or fixture | Authorized attempt context |
| Validate | pipeline/validate.py | Attempt context and raw events | Validated events and elapsed time |
| Clean | pipeline/clean.py | Validated typing events | Replayed text, counts and grouped errors |
| Process | pipeline/process.py | Replay results and elapsed time | WPM, accuracy and ranking eligibility |
| Store | pipeline/store.py | Computed result | Persisted attempt and character errors |
| Serve | pipeline/serve.py | Persisted attempt | Safe JSON result |

## 4. Object-Oriented Design

The pipeline is implemented using a shared abstract base
class and six specialized subclasses.

Base class:

- PipelineStage

Specialized subclasses:

- AcquireStage
- ValidateStage
- CleanStage
- ProcessStage
- StoreStage
- ServeStage

Each subclass implements its own run(context) method.

PipelineRunner executes these subclasses in a fixed order
through their shared interface.

This demonstrates abstraction, inheritance, encapsulation,
method overriding, and polymorphism.

## 5. Scoring Rules

Typing speed:

    WPM = (correct_final_chars / 5) / (elapsed_ms / 60000)

Typing accuracy:

    Accuracy = (correct_keystrokes / total_keystrokes) * 100

Zero scored keystrokes produce zero accuracy.

Backspace events modify the reconstructed typing buffer
but are not counted as scored keystrokes.

An incorrect character remains part of the historical
error count even when corrected using backspace.

The server stores calculated WPM and accuracy using
four-decimal precision.

Practice mode supports 30, 60, and 120 seconds.

Ranked mode requires a full 60-second attempt, current
class membership, an eligible benchmark, and at least
90 percent accuracy.

Practice results are not eligible for ranked leaderboards.

## 6. REST API Integration

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/attempts | Initialize a typing attempt |
| PUT | /api/attempts/{id} | Submit typing events |
| GET | /api/attempts/{id} | Retrieve authorized attempt results |
| DELETE | /api/attempts/{id} | Cancel a started attempt |
| GET | /api/pipeline/runs/latest | Retrieve the latest authorized pipeline run |

All endpoints require authenticated access.

State-changing requests require CSRF protection.

Students can access their own typing attempts and runs.

Instructors can access completed results belonging to
their own classrooms. Pipeline diagnostics also permit
retrieval of their own executions.

Unauthorized records are not disclosed.

Pipeline diagnostics expose the following fields:

- Pipeline run ID
- Run status
- Execution origin
- Stage name
- Stage status
- Input envelope count
- Output envelope count
- Error count
- Measured runtime in milliseconds
- Sanitized stage message

## 7. Persistent Pipeline Logs

Pipeline execution evidence is stored in:

- pipeline_runs
- pipeline_stage_logs

Supported execution origins:

- web
- cli
- seed

Supported run statuses:

- running
- done
- failed

Supported stage statuses:

- done
- failed
- skipped

Stage runtimes are measured during actual execution.

The records_in and records_out fields represent attempt
envelopes rather than individual typing characters.

Pipeline processing errors are distinct from typing
character errors.

Pipeline metadata is persisted separately from the typing
result transaction.

## 8. Error Handling and Recovery

A failed stage prevents subsequent stages from executing.

For handled pipeline failures, the failed stage is recorded
and subsequent stages are marked as skipped.

Result storage uses a conditional status transition to
prevent duplicate completion.

If result storage fails, the result transaction is rolled
back.

If Serve fails after Store has committed, the completed
typing result remains available through the authorized
GET endpoint.

An interrupted application may leave a pipeline run in
the running state.

The local maintenance recovery utility marks stale running
records as failed after 900 seconds.

The 900-second threshold is an implementation policy.

Existing completed attempts and recorded stage metrics
are preserved.

Unknown stage outcomes are not fabricated.

### Local recovery procedure

Stop all application workers and CLI executions before
running the maintenance command.

```powershell
python -m scripts.recover_pipeline --offline
```

The offline flag is an operator confirmation. It does not
automatically detect active application workers.

The maintenance command currently requires a persistent
local SQLite development database.

Automatic hosted recovery and PostgreSQL maintenance
verification remain pending.

### Abandoned typing attempts

An abandoned typing attempt is distinct from an interrupted
pipeline execution.

The attempt expiration maintenance utility is:

```powershell
python -m scripts.expire_attempts
```

## 9. Command-Line Pipeline Execution

The CLI demonstration requires an initialized local
development database containing fictional seeded users
and practice passages.

Raw input fixture:

    data/raw/typing_demo.json

Run the demonstration:

```powershell
python -m pipeline.run
```

Interactive fixture selection:

```powershell
python -m pipeline.run --interactive
```

Specify a fixture:

```powershell
python -m pipeline.run --fixture typing_demo.json
```

Display available options:

```powershell
python -m pipeline.run --help
```

The CLI uses fictional demo accounts, a controlled fixture
clock, and the same six-stage runner used by the web API.

Each actual CLI execution creates a new demo attempt
and pipeline run.

The processed result is exported to:

    data/processed/pipeline_run_<run_id>.json

Fixture-only clock adjustments are not available through
production HTTP requests.

## 10. Verified CLI Demonstration

The following results were observed during the local
demonstration on December 8, 2026.

| Metric | Actual result |
|---|---|
| Run ID | 2 |
| Attempt ID | 2 |
| Origin | cli |
| Mode | practice |
| Run status | done |
| Attempt status | completed |
| Duration | 30 seconds |
| WPM | 2.00 |
| Accuracy displayed | 83.33% |
| Total scored keystrokes | 6 |
| Correct keystrokes | 5 |
| Incorrect keystrokes | 1 |
| Correct final characters | 5 |
| Rank eligible | false |

Raw typing event sequence:

    L, e, x, Backspace, a, r, n

Reconstructed text:

    Learn

Recorded character error:

    Expected: a
    Actual: x
    Count: 1

Actual measured stage runtimes from Run 2:

| Stage | Status | In | Out | Errors | Runtime |
|---|---|---|---|---|---|
| Acquire | done | 1 | 1 | 0 | 18 ms |
| Validate | done | 1 | 1 | 0 | 1 ms |
| Clean | done | 1 | 1 | 0 | 1 ms |
| Process | done | 1 | 1 | 0 | 0 ms |
| Store | done | 1 | 1 | 0 | 14 ms |
| Serve | done | 1 | 1 | 0 | 3 ms |

These are historical measured results, not hardcoded
runtime values. Future executions may produce different
runtime measurements and record IDs.

Processed output evidence:

[Pipeline Run 2 JSON](../data/processed/pipeline_run_2.json)

## 11. Automated Testing

Targeted Member 2 regression tests:

```powershell
python -m unittest tests.test_process tests.test_clean tests.test_validate tests.test_attempt_api tests.test_store tests.test_serve tests.test_lifecycle tests.test_pipeline tests.test_pipeline_cli tests.test_pipeline_recovery -v
```

Verified results as of December 8, 2026:

| Test module | Passing tests |
|---|---:|
| test_process | 9 |
| test_clean | 10 |
| test_validate | 9 |
| test_attempt_api | 24 |
| test_store | 5 |
| test_serve | 10 |
| test_lifecycle | 14 |
| test_pipeline | 12 |
| test_pipeline_cli | 8 |
| test_pipeline_recovery | 9 |
| Total | 110 |

Latest observed targeted regression result:

    Ran 110 tests in 63.700s

    OK

These results cover the targeted Member 2 implementation.
They do not represent full project acceptance testing.

## 12. Screenshot Evidence

### Pipeline submission and processing

![Pipeline submission tests](screenshots/m2_05_attempt_submission_tests.png)

### Attempt lifecycle

![Attempt lifecycle tests](screenshots/m2_07_attempt_lifecycle_tests.png)

### Authorized pipeline diagnostics

![Pipeline diagnostics tests](screenshots/m2_08_pipeline_diagnostics_tests.png)

### CLI automated tests

![CLI tests](screenshots/m2_09_pipeline_cli_tests.png)

### Actual CLI execution

![CLI execution](screenshots/m2_10_pipeline_cli_execution.png)

### Interrupted recovery and OOP tests

![Recovery tests](screenshots/m2_11_pipeline_recovery_tests.png)

## 13. Development Milestones

| Commit | Implementation |
|---|---|
| 6359f0b | Typing submission and six-stage pipeline |
| a470b31 | Authorized result retrieval |
| e948167 | Cancellation and attempt expiration |
| ef41449 | Authorized pipeline diagnostics |
| 3b9fbcd | CLI and JSON fixture processing |
| 8341661 | Stale pipeline recovery and OOP tests |

## 14. Frontend Integration Notes

The live Pipeline page should request:

    GET /api/pipeline/runs/latest

The frontend must display the actual returned stage
statuses, counts, errors, runtime measurements, and origin.

It must not generate random runtime values or fabricated
successful executions.

Handle empty, running, failed, and completed states.

A recovered interrupted run may contain incomplete or
empty stage logs because unknown outcomes are not invented.

Use the same Mermaid diagram in this document, the main
README, and the live Pipeline page.

## 15. Python Course Concepts

| Concept | Implementation |
|---|---|
| Functions and modules | Scoring, attempt services and pipeline |
| Lists and dictionaries | Events and execution context |
| Sets | Duplicate sequence detection |
| Tuples | Grouped character error keys |
| Loops | Typing replay and stage execution |
| Conditional statements | Validation and scoring |
| Exceptions | Controlled validation and storage failures |
| File handling | Raw and processed JSON |
| User input | Interactive fixture selection |
| Classes | PipelineRunner and stage classes |
| Inheritance | PipelineStage subclasses |
| Polymorphism | Overridden run methods |
| Encapsulation | Pipeline stage configuration |
| Database persistence | SQLAlchemy transactions and models |
| REST API | Flask routes and JSON responses |

## 16. Current Limitations and Pending Integration

- Dictionary API and cache integration.
- Historical seed attempt generation and verification.
- Automatic hosted recovery policy.
- PostgreSQL concurrency and persistence verification.
- Full project acceptance testing.
- Live frontend integration.
- README synchronization and final pull request.

## 17. Design Reference

CS27 System Design Blueprint v1.0, December 4, 2026.

Relevant pages:

- Page 12: Pipeline logging and recovery policies.
- Page 14: Typing scoring and event validation.
- Page 16: Processing pipeline execution contract.
- Page 19: Pipeline diagnostics API.
- Page 21: Python syllabus coverage.
- Page 22: Repository structure and local setup.
- Page 23: Automated acceptance tests.
- Page 26: README, GitHub workflow and presentation.


## Batch 4 visualization and timestamp contract

Developer: Codex, for Jesse. The `/pipeline` route is preserved and navigation now
reads **Pipeline / Diagnostics**. `typetrack_ui/static/js/pipeline.js` retrieves
`GET /api/pipeline/runs/latest` with the existing same-origin authenticated request
helper. Existing authorization is unchanged: students see their own runs;
instructors see their own runs or completed attempts belonging to their classes.

The safe serializer adds `started_at`, nullable `finished_at`, `error_code`,
`error_message`, and stage `ordinal` from existing columns. All original response
fields remain. UTC strings normalize naive SQLite UTC values using the existing
`utc_string()` convention; the browser displays explicit PHT (UTC+08:00).
No per-stage timestamps are invented: the model has measured `runtime_ms` only.
Stages render in their stored ordinal order with status, `records_in`,
`records_out`, `error_count`, runtime in milliseconds and controlled message.
No missing stage is represented as successfully completed. Empty, rejected,
failed and skipped states use actual stored data. Chart/report APIs query stored
attempts after submission; they are consumers, not extra processing stages.

The HTML/CSS diagram uses the same six stages and failure path as the Mermaid
flowchart above and README. Invalid event streams fail as a whole rather than
silently dropping bad records. Store failures roll back result transactions;
Serve can fail after a successful Store commit. Existing recovery semantics are
unchanged. Processing errors are not character-error frequency counts.
