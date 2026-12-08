
# TypeTrack CS-27 - Member 2 Handoff

## Project Information

- Project: Typing Speed and Accuracy Trainer
- Course: ELEC 4 - Python Programming
- Instructor: Carl Gustaf Patrik B. Ferrer
- Developer: John Nicole Adolfo
- GitHub: adolfojohn29-blip
- Responsibility: Member 2 - Engine and Processing Pipeline
- Branch: feature/typing-pipeline
- Date: December 8, 2026

## 1. Accomplishment Summary

| Assigned task | Status |
|---|---|
| Typing engine | Implemented and tested |
| Character event replay | Implemented and tested |
| WPM and accuracy calculation | Implemented and tested |
| Character error analysis | Implemented and tested |
| Attempt initialization | Implemented and tested |
| Attempt submission | Implemented and tested |
| Result retrieval | Implemented and tested |
| Attempt cancellation and expiration | Implemented and tested |
| Six-stage processing pipeline | Implemented and tested |
| Pipeline diagnostics | Implemented and tested |
| Interrupted pipeline recovery | Locally verified |
| CLI and JSON processing | Implemented and tested |
| External Dictionary API | Locally verified |
| Persistent dictionary caching | Locally verified |
| Historical fixture generation | Implemented and tested |
| Historical database seeding | Locally verified |
| Seed idempotency | Locally verified |
| Python syllabus compliance | Implemented and tested |
| HTTP acceptance tests | Passed |
| Full regression suite | Passed |
| Manual REST API demonstration | Passed |

## 2. Processing Pipeline

```mermaid
flowchart LR
    A[Acquire] --> B[Validate] --> C[Clean] --> D[Process]
    B -->|invalid| X[Error log]
    D --> E[(Store)] --> F[Serve and visualize]
    F --> G[Dictionary lookup via cache / API]
```

All six stages use the shared PipelineStage interface.

The web API, CLI and historical seeder use the same
processing pipeline.

Dictionary lookup is an independent external API service,
not a seventh typing pipeline stage.

Detailed documentation:

[Processing Pipeline](pipeline.md)

[Dictionary API](dictionary.md)

## 3. Backend Endpoints for Frontend Integration

| Method | Endpoint | Purpose |
|---|---|---|
| POST | /api/attempts | Start typing attempt |
| PUT | /api/attempts/{id} | Submit typing events |
| GET | /api/attempts/{id} | Retrieve attempt result |
| DELETE | /api/attempts/{id} | Cancel attempt |
| GET | /api/pipeline/runs/latest | Retrieve pipeline diagnostics |
| GET | /api/dictionary/{word} | Retrieve word definitions |

Authentication uses the existing Member 1 session system.

State-changing requests require an X-CSRFToken header.

The frontend must not supply its own calculated scores
as authoritative results.

## 4. Start a Practice Attempt

Endpoint:

    POST /api/attempts

Example JSON request:

```json
{
    "mode": "practice",
    "duration_seconds": 30,
    "difficulty": "beginner",
    "text_id": 1
}
```

The text_id must refer to an actual available practice
passage. ID 1 was valid in the local demonstration.

Supported practice durations:

- 30 seconds
- 60 seconds
- 120 seconds

Supported difficulty levels:

- beginner
- intermediate
- advanced

Ranked mode requires a valid class membership and a
60-second duration. The active benchmark is selected
according to the ranked-mode rules.

The initialization response contains the attempt ID,
target text, difficulty, duration, start time and deadline.

## 5. Submit Typing Events

Endpoint:

    PUT /api/attempts/{id}

Example JSON:

```json
{
    "events": [
        {
            "seq": 1,
            "t_ms": 100,
            "type": "char",
            "char": "a"
        },
        {
            "seq": 2,
            "t_ms": 200,
            "type": "backspace"
        }
    ]
}
```

Frontend requirements:

- Capture characters and backspace events.
- Start sequence numbers at 1.
- Maintain contiguous sequence numbers.
- Use nondecreasing elapsed timestamps in milliseconds.
- Use printable ASCII characters.
- Do not include char in a backspace event.
- Do not exceed 10000 events.
- Do not exceed the one MiB request limit.
- Submit according to the server-issued deadline.
- Do not calculate or submit authoritative client scores.

Full-duration submissions have a five-second grace period.

An early practice submission is allowed only when the
entire target has been entered. Ranked attempts cannot
finish early.

The backend calculates and returns:

- WPM
- Accuracy
- Total keystrokes
- Correct keystrokes
- Incorrect characters
- Correct final characters
- Grouped character errors
- Ranking eligibility

## 6. Pipeline Diagnostics Integration

Endpoint:

    GET /api/pipeline/runs/latest

The response contains:

- Run ID
- Run status
- Origin
- Stage names
- Stage statuses
- Records in
- Records out
- Error counts
- Runtime in milliseconds
- Sanitized messages

The frontend should display actual returned values.

Never generate fictional runtime measurements or
fabricated successful stage results.

Handle running, done, failed and empty states.

## 7. Dictionary Integration

Endpoint:

    GET /api/dictionary/hello

Successful response fields:

- word
- phonetic
- definitions
- cached
- stale
- source

Each definition contains part_of_speech and definition.

Display provider attribution and a warning when stale
cached information is returned.

Dictionary failures must not interrupt typing attempts.

Cache expiration:

- Successful definitions: 24 hours
- Word not found: 1 hour

## 8. Historical Sample Data

Seed version:

    cs27-history-v1

Verified historical database results:

| Record | Actual count |
|---|---:|
| Completed historical attempts | 120 |
| Grouped character errors | 314 |
| Actual seed pipeline runs | 120 |
| Pipeline stage logs | 720 |
| Practice attempts | 60 |
| Ranked attempts | 60 |
| Rank eligible | 56 |
| Rank ineligible ranked attempts | 4 |
| Beginner attempts | 40 |
| Intermediate attempts | 40 |
| Advanced attempts | 40 |

Historical attempt dates:

November 12 to December 5, 2026.

All historical typing events are fictional demonstration
data. Scores and errors are derived from actual event
replay and processing pipeline execution.

### Local seeding instructions

Requirements:

- Existing database migrations applied.
- Original fictional foundation data initialized.
- Persistent local SQLite development database.
- Database backup completed.
- Application workers and other seed processes stopped.

Read-only preflight:

    python -m scripts.seed_history

Create missing historical fixtures:

    python -m scripts.seed_history --apply --offline

Read-only verification:

    python -m scripts.seed_history --verify

Verified rerun result:

    Planned: 120
    Created: 0
    Skipped: 120

Do not copy the developer's local database into GitHub.

Other members should initialize their own development
database using the documented seed commands.

The historical seed command currently supports the
local SQLite maintenance workflow.

## 9. CLI Demonstration

    python -m pipeline.run

Interactive fixture selection:

    python -m pipeline.run --interactive

Raw fixture:

    data/raw/typing_demo.json

Processed JSON evidence:

[Pipeline Run 2](../data/processed/pipeline_run_2.json)

## 10. Automated Testing

Member 2 targeted tests:

    Ran 167 tests in 150.007s
    OK

Full current-branch regression suite:

    Ran 282 tests in 273.732s
    OK

Test exit code: 0

Full suite command:

    python -m unittest discover -s tests -v

The full suite includes the existing project foundation
tests and the Member 2 backend tests.

[Actual full test output](test-results.txt)

## 11. Manual REST API Demonstration

Verified on December 8, 2026 using PowerShell as an
HTTP client and a temporary copy of the local database.

| Request | Actual HTTP status |
|---|---:|
| Authentication | 200 |
| Start attempt | 201 |
| Submit attempt | 200 |
| Retrieve result | 200 |
| Pipeline diagnostics | 200 |
| Dictionary lookup | 200 |
| Cancel attempt | 204 |

Completed demonstration attempt: 123

Duration: 30 seconds

WPM: 1.2

Accuracy: 100 percent

Pipeline origin: web

Pipeline status: done

| Stage | Status | Runtime |
|---|---|---:|
| Acquire | done | 13 ms |
| Validate | done | 1 ms |
| Clean | done | 1 ms |
| Process | done | 1 ms |
| Store | done | 9 ms |
| Serve | done | 3 ms |

Sum of measured stage runtimes: 28 ms.

All six stages reported zero processing errors.

The dictionary response reported Cached: True.

The demonstration attempt IDs belong to a temporary
database and are not permanent historical fixtures.

## 12. Screenshot Evidence

[Historical fixture tests](screenshots/m2_15_historical_fixture_tests.png)

[Historical seed tests](screenshots/m2_16_historical_seed_tests.png)

[Historical seed execution](screenshots/m2_17_historical_seed_execution.png)

[Historical seed idempotency](screenshots/m2_18_historical_seed_idempotency.png)

[Python syllabus compliance](screenshots/m2_19_syllabus_compliance_tests.png)

[API acceptance tests](screenshots/m2_20_api_acceptance_tests.png)

[Full regression tests](screenshots/m2_21_full_regression_tests.png)

[Manual REST API demonstration](screenshots/m2_22_manual_rest_api_demo.png)

Additional Member 2 development screenshots are
available in docs/screenshots.

## 13. Selected Git Development Milestones

| Commit | Implementation |
|---|---|
| a839567 | Attempt initialization |
| a243f22 | Timing validation |
| 6359f0b | Submission and processing pipeline |
| a470b31 | Authorized result retrieval |
| e948167 | Cancellation and expiration |
| ef41449 | Pipeline diagnostics |
| 3b9fbcd | CLI and JSON processing |
| 8341661 | Interrupted pipeline recovery |
| a131ad3 | Pipeline documentation |
| eec48c4 | Documentation formatting |
| b7c0715 | Dictionary API and caching |
| 585bd9c | Historical fixture generation |
| f915875 | Historical database seeding |
| b3b502f | Python syllabus compliance |
| 326182a | Final API acceptance tests |
| eb07cf9 | Full regression test evidence |

Repository:

https://github.com/JesseZero2/typetrack-cs27

## 14. Pending Group Integration

The Member 2 backend has been implemented and
successfully tested in the local development environment.

Remaining group integration requirements:

- Frontend integration with the backend endpoints.
- Live pipeline visualization.
- Dashboard and analytics integration.
- Shared README synchronization.
- PostgreSQL concurrency and persistence verification.
- Hosted historical seeding and deployment verification.
- Final integrated system acceptance testing.
- Peer review and pull request merge.
- Review of required original AI comparison evidence.

These requirements must not be reported as verified
until actual supporting evidence is available.

## 15. Implementation Limitations

- Historical seeding uses deterministic student and
  timestamp identities rather than a dedicated database
  fixture key column.
- Historical maintenance requires offline execution.
- Interrupted pipeline recovery is a manual maintenance
  operation in the local environment.
- Dictionary rate limiting is process-local.
- Hosted PostgreSQL verification remains pending.
- Local test success does not establish deployed system
  correctness.

---

Member 2 - Typing Engine and Processing Pipeline.
