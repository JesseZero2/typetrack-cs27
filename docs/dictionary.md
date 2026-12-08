
# TypeTrack CS-27 - Dictionary API

## Project Information

- Course: ELEC 4 - Python Programming
- Instructor: Carl Gustaf Patrik B. Ferrer
- Developer: John Nicole Adolfo
- Responsibility: Member 2
- Branch: feature/typing-pipeline
- Date: December 8, 2026

## 1. Overview

TypeTrack integrates the Free Dictionary API to provide
English word definitions and phonetic information.

Dictionary lookup is independent of the six-stage typing
pipeline. External provider failures do not prevent typing
attempt initialization, scoring, or result retrieval.

## 2. External API

Provider: Free Dictionary API

Documentation:
https://dictionaryapi.dev/

Provider endpoint:

    https://api.dictionaryapi.dev/api/v2/entries/en/{word}

HTTP client: Python requests 2.34.2

Connection timeout: 2 seconds

Read timeout: 3 seconds

## 3. Architecture

```mermaid
flowchart TD
    A[Authenticated user] --> B[Validate and normalize word]
    B --> C{Fresh cache available?}
    C -->|Yes| D[Return cached response]
    C -->|No| E[Free Dictionary API]
    E -->|200| F[Normalize and cache result]
    E -->|404| G[Cache not-found response]
    E -->|Temporary failure| H{Stale successful cache?}
    H -->|Yes| I[Return stale result]
    H -->|No| J[Return HTTP 503]
    F --> K[Return definitions]
    G --> L[Return HTTP 404]
```

## 4. Implementation Files

| File | Responsibility |
|---|---|
| services/dictionary_service.py | Provider integration and caching |
| routes/dictionary.py | Authentication, rate limiting and REST endpoint |
| models/dictionary_cache.py | Persistent cache model |
| tests/test_external_api.py | Automated dictionary tests |
| requirements.txt | HTTP client dependencies |
| app.py | Dictionary Blueprint registration |

The existing DictionaryCache model is reused.
No additional database migration is required.

## 5. REST API Contract

Endpoint:

    GET /api/dictionary/{word}

Example:

    GET /api/dictionary/hello

Authenticated students and instructors may access
this endpoint.

Input requirements:

- ASCII letters only.
- Minimum length of one character.
- Maximum length of 64 characters.
- Word keys are normalized to lowercase.

Successful responses contain:

| Field | Description |
|---|---|
| word | Normalized English word |
| phonetic | Pronunciation, when available |
| definitions | Up to three definitions |
| cached | Indicates a cached response |
| stale | Indicates an expired successful fallback |
| source | Provider attribution and available license information |

Each definition includes part_of_speech and definition.

## 6. Database Cache

Database table: dictionary_cache

| Column | Purpose |
|---|---|
| word | Normalized primary key |
| payload_json | Normalized provider response |
| status | found or not_found |
| fetched_at | UTC retrieval timestamp |
| expires_at | UTC expiration timestamp |

Cache policies:

- Successful responses: 24 hours.
- Not-found responses: 1 hour.
- Temporary provider failures are not cached.
- Malformed provider responses are not cached.
- Expired successful responses can be used as fallback
  during temporary provider failures.

Atomic database upserts prevent duplicate cache keys.

SQLite and PostgreSQL upsert implementations are supported
by the service. PostgreSQL behavior remains subject to
integration testing.

## 7. Error Handling

| HTTP status | Description |
|---|---|
| 200 | Successful lookup or successful cache fallback |
| 400 | Invalid word |
| 401 | Unauthenticated request |
| 403 | Unauthorized role |
| 404 | Word not found |
| 429 | Local lookup rate limit exceeded |
| 503 | Dictionary service unavailable |

Provider timeouts, HTTP 429 and HTTP 5xx responses
can use an existing stale successful cache entry.

An expired not-found entry cannot be used as a successful
fallback.

## 8. Security

- Authenticated access is required.
- User input is validated before provider requests.
- The external provider URL is fixed.
- HTTP redirects are not followed.
- Raw provider errors are not exposed to users.
- Browser caching of authenticated responses is disabled.
- Provider definitions must be rendered as text by the
  frontend, not inserted as executable HTML.

Local rate-limiting policy:

- 30 requests per account per minute.
- 120 requests per IP address per minute.

These numerical limits are implementation decisions.
The limiter is process-local rather than distributed.

## 9. Provider Attribution

Dictionary content is supplied through the Free Dictionary
API. Available source URLs and license information are
preserved in the normalized response.

The frontend must display the returned source attribution.

The inspected provider response for "hello" identified
Wiktionary as its source and CC BY-SA 3.0 as its license.

## 10. Automated Testing

Dictionary-specific tests:

```powershell
python -m unittest tests.test_external_api -v
```

Verified result:

    Ran 21 tests in 15.289s
    OK

Targeted Member 2 regression suite:

```powershell
python -m unittest tests.test_process tests.test_clean tests.test_validate tests.test_attempt_api tests.test_store tests.test_serve tests.test_lifecycle tests.test_pipeline tests.test_pipeline_cli tests.test_pipeline_recovery tests.test_external_api -v
```

Verified result:

    Ran 131 tests in 82.031s
    OK

Automated provider requests are mocked to ensure
repeatable tests without requiring internet access.

Live provider verification is performed separately.

## 11. Screenshot Evidence

### Automated dictionary tests

![Dictionary API tests](screenshots/m2_12_dictionary_api_tests.png)

### Live dictionary lookup

![Live dictionary lookup](screenshots/m2_13_dictionary_live_lookup.png)

### Persistent database cache

![Dictionary cache verification](screenshots/m2_14_dictionary_cache_verification.png)

## 12. Frontend Integration

The frontend should request the authenticated dictionary
endpoint and display:

- Normalized word.
- Available phonetic information.
- Parts of speech and definitions.
- Provider attribution.
- Cache status, when useful.
- A warning when a stale definition is returned.
- Friendly messages for invalid input, unknown words,
  rate limits and temporary provider failures.

Dictionary lookup must remain independent from the
typing submission workflow.

## 13. Remaining Integration Tasks

- Live frontend integration.
- PostgreSQL cache verification.
- Hosted application verification.
- Provider terms and attribution review.
- Shared README synchronization.
- Full project acceptance testing.
